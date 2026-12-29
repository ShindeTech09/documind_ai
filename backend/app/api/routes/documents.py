from pathlib import Path
from uuid import uuid4, UUID
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload
from backend.app.core.database import get_db, UPLOADS, SessionLocal
from backend.app.models import Document, DocumentPage
from backend.app.services.ingestion import process, fetch_web, make_page
from backend.app.services.jobs import create_job, publish, subscribe, unsubscribe
from backend.app.services.rag_service import index_document
import asyncio
from fastapi.responses import StreamingResponse
router=APIRouter(prefix='/documents',tags=['Documents'])
class WebInput(BaseModel): url: str

def persist(db, filename, source, kind, size, pages, raw=None):
    ident=str(uuid4()); path=UPLOADS/f'{ident}{kind}' if raw is not None else None
    try:
        if path: path.write_bytes(raw)
        obj=Document(id=ident,filename=filename,source=source,kind=kind,size=size,status='completed')
        obj.pages=[DocumentPage(**p,document_id=ident) for p in pages]
        db.add(obj); db.commit()
        return {'id':ident,'filename':filename,'page_count':len(pages),'status':'completed','ocr_pages_processed':sum(p['ocr_performed'] for p in pages),'total_characters':sum(len(p['text']) for p in pages)}
    except Exception:
        db.rollback()
        if path: path.unlink(missing_ok=True)
        raise
@router.post('/upload',status_code=201)
async def upload(file:UploadFile=File(...),visual:bool=True,db:Session=Depends(get_db)):
    filename=Path(file.filename or 'upload').name
    data=await file.read(20_000_001)
    await file.close()
    if not data or len(data)>20_000_000: raise HTTPException(413,'File must be 1 byte to 20 MB')
    job=create_job()
    loop=asyncio.get_running_loop()

    def progress(stage,message,progress_value):
        loop.call_soon_threadsafe(publish,job.id,stage,message,progress_value)

    async def run():
        try:
            progress('upload','Reading and staging the uploaded file',5)
            pages=await asyncio.to_thread(process,data,filename,visual,progress)
            progress('database','Writing document pages into SQLite',82)
            def persist_job():
                with SessionLocal() as job_db:
                    document=persist(job_db,filename,'upload',Path(filename).suffix.lower(),len(data),pages,data)
                    job.document_id=document['id']
                    progress('rag','Creating semantic document chunks',88)
                    index_document(job_db,document['id'],pages)
                    progress('database','Knowledge index is ready',96)
                    loop.call_soon_threadsafe(publish,job.id,'complete','Document understood and stored successfully',100)
                    return document
            await asyncio.to_thread(persist_job)
        except Exception as e:
            loop.call_soon_threadsafe(publish,job.id,'error',str(e),job.progress)

    asyncio.create_task(run())
    return {'job_id':job.id,'filename':filename,'status':'queued'}

def _old_upload_placeholder():
    # Kept separate so the synchronous implementation remains easy to compare.
    return None
@router.post('/web',status_code=201)
def add_web(item:WebInput,db:Session=Depends(get_db)):
    url=item.url.strip()
    if url and '://' not in url:
        url=f'https://{url}'
    if not url.lower().startswith('https://'):
        raise HTTPException(422,'Only public HTTPS webpages are supported')
    try:
        text=fetch_web(url)
        pages=[make_page(text)]
        document=persist(db,url,url,'.web',len(text.encode()),pages)
        index_document(db,document['id'],pages)
        return {'message':'Webpage indexed','document':document}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(422,f'Unable to ingest URL: {e}') from e
    except RuntimeError as e:
        raise HTTPException(503,f'Unable to create webpage embeddings: {e}') from e
    except Exception as e:
        raise HTTPException(502,f'Unable to fetch webpage: {e}') from e
@router.get('')
def list_documents(limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0),db:Session=Depends(get_db)):
    total=db.scalar(select(func.count()).select_from(Document))
    docs=db.scalars(select(Document).order_by(Document.created_at.desc()).offset(offset).limit(limit)).all()
    return {'total':total,'documents':[{'id':d.id,'filename':d.filename,'kind':d.kind,'status':d.status} for d in docs]}
@router.get('/{document_id}')
def get_document(document_id:UUID,db:Session=Depends(get_db)):
    doc=db.get(Document,str(document_id))
    if not doc: raise HTTPException(404,'Document not found')
    return {'id':doc.id,'filename':doc.filename,'source':doc.source,'kind':doc.kind,'status':doc.status}
@router.get('/{document_id}/pages')
def get_pages(document_id:UUID,limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0),db:Session=Depends(get_db)):
    if not db.get(Document,str(document_id)): raise HTTPException(404,'Document not found')
    pages=db.scalars(select(DocumentPage).where(DocumentPage.document_id==str(document_id)).order_by(DocumentPage.page_number).offset(offset).limit(limit)).all()
    return {'pages':[{'page_number':p.page_number,'native_text':p.native_text,'ocr_text':p.ocr_text,'visual_text':p.visual_text,'text':p.text} for p in pages]}
@router.delete('/{document_id}')
def delete_document(document_id:UUID,db:Session=Depends(get_db)):
    doc=db.scalar(select(Document).options(selectinload(Document.pages)).where(Document.id==str(document_id)))
    if not doc: raise HTTPException(404,'Document not found')
    path=UPLOADS/f'{doc.id}{doc.kind}'
    db.delete(doc);db.commit()
    try: path.unlink(missing_ok=True)
    except OSError: pass
    return {'deleted':str(document_id)}
