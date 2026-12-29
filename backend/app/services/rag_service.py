import json
import math
import os
from sqlalchemy import select
import httpx
from backend.app.models import Document, DocumentChunk, DocumentPage

OLLAMA_URL=os.getenv('OLLAMA_URL','http://127.0.0.1:11434')
EMBEDDING_MODEL=os.getenv('EMBEDDING_MODEL','nomic-embed-text')


def chunk_text(text:str,size:int=900,overlap:int=150):
    text=' '.join(text.split())
    if not text:
        return []
    chunks=[]
    start=0
    while start<len(text):
        chunks.append(text[start:start+size])
        start+=size-overlap
    return chunks


def embed(text:str)->list[float]:
    with httpx.Client(timeout=180) as client:
        try:
            response=client.post(f'{OLLAMA_URL}/api/embed',json={
                'model':EMBEDDING_MODEL,
                'input':text,
            })
            if response.status_code==404:
                response=client.post(f'{OLLAMA_URL}/api/embeddings',json={
                    'model':EMBEDDING_MODEL,
                    'prompt':text,
                })
            response.raise_for_status()
            data=response.json()
            embeddings=data.get('embeddings')
            if embeddings:
                return embeddings[0]
            if data.get('embedding'):
                return data['embedding']
        except httpx.RequestError as e:
            raise RuntimeError(f'Cannot reach Ollama at {OLLAMA_URL}: {e}') from e
    raise RuntimeError('Ollama did not return an embedding')


def index_document(db,document_id:str,pages:list[dict]):
    existing=db.scalar(select(DocumentChunk).where(DocumentChunk.document_id==document_id).limit(1))
    if existing:
        return
    for page in pages:
        text=page.get('text','').strip()
        for chunk_index,chunk in enumerate(chunk_text(text)):
            db.add(DocumentChunk(
                document_id=document_id,
                page_number=page['page_number'],
                chunk_index=chunk_index,
                text=chunk,
                embedding=json.dumps(embed(chunk)),
            ))
    db.commit()


def cosine(a:list[float],b:list[float]):
    if not a or len(a)!=len(b):
        return -1.0
    dot=sum(x*y for x,y in zip(a,b))
    norm_a=math.sqrt(sum(x*x for x in a))
    norm_b=math.sqrt(sum(y*y for y in b))
    if norm_a==0 or norm_b==0:
        return -1.0
    return dot/(norm_a*norm_b)


def retrieve(db,query:str,limit:int=6):
    query_embedding=embed(query)
    rows=db.execute(
        select(DocumentChunk,Document.filename)
        .join(Document,Document.id==DocumentChunk.document_id)
    ).all()
    scored=[]
    for chunk,filename in rows:
        try:
            embedding=json.loads(chunk.embedding)
        except (json.JSONDecodeError,TypeError):
            continue
        score=cosine(query_embedding,embedding)
        scored.append((score,chunk,filename))
    scored.sort(key=lambda item:item[0],reverse=True)
    return [
        {
            'document_id':chunk.document_id,
            'filename':filename,
            'page_number':chunk.page_number,
            'snippet':chunk.text[:1800],
            'score':round(score,4),
        }
        for score,chunk,filename in scored[:limit]
    ]
