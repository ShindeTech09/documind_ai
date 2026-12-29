from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models import Document, DocumentPage
from backend.app.services.ollama_service import chat, chat_stream
from backend.app.services.rag_service import retrieve as rag_retrieve
router=APIRouter(tags=['Search and chat'])
def retrieve(db,query,limit=8):
    try:
        return rag_retrieve(db,query,limit)
    except Exception as e:
        raise HTTPException(503,f'Embedding service unavailable: {e}') from e
@router.get('/search')
def search(q:str=Query(min_length=2),db:Session=Depends(get_db)):
    return {'results':retrieve(db,q)}
class ChatRequest(BaseModel): question:str

def build_rag_prompt(context:str,question:str)->str:
    return (
        "Answer in a clear, natural conversational style using ONLY the retrieved context. "
        "Do not use numbered lists, bullet lists, headings, bracketed citations, or source numbers in the answer. "
        "Do not repeat every detail; give a concise explanation. "
        "Do not mention that sources are unavailable unless the context is insufficient.\n\n"
        f"Retrieved context:\n{context}\n\nQuestion: {question}"
    )

@router.post('/chat')
def ask(req:ChatRequest,db:Session=Depends(get_db)):
    sources=retrieve(db,req.question)
    if not sources: return {'answer':'I could not find supporting content in the indexed documents.','sources':[]}
    context='\n'.join(f"[{i+1}] {s['filename']} page {s['page_number']}: {s['snippet']}" for i,s in enumerate(sources))
    try:
        answer=chat(build_rag_prompt(context,req.question))
    except Exception as e: raise HTTPException(503,f'Ollama unavailable: {e}') from e
    return {'answer':answer,'sources':sources}

@router.post('/chat/stream')
async def ask_stream(req:ChatRequest,db:Session=Depends(get_db)):
    sources=retrieve(db,req.question)
    if not sources:
        async def empty():
            import json
            yield f"data: {json.dumps({'type':'answer','content':'I could not find supporting content in the indexed documents.','sources':[]})}\n\n"
        return StreamingResponse(empty(),media_type='text/event-stream')

    context='\n'.join(f"[{i+1}] {s['filename']} page {s['page_number']}: {s['snippet']}" for i,s in enumerate(sources))
    prompt=build_rag_prompt(context,req.question)

    async def stream():
        import json
        yield f"data: {json.dumps({'type':'sources','sources':sources})}\n\n"
        try:
            async for content in chat_stream(prompt):
                yield f"data: {json.dumps({'type':'token','content':content})}\n\n"
            yield "data: {\"type\":\"done\"}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type':'error','content':str(e)})}\n\n"

    return StreamingResponse(stream(),media_type='text/event-stream',headers={
        'Cache-Control':'no-cache','X-Accel-Buffering':'no',
    })
