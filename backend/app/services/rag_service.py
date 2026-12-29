import json
import math
import os
from sqlalchemy import select
import httpx
import sqlite3
import sqlite_vec
from sqlalchemy import text
from backend.app.models import Document, DocumentChunk, DocumentPage

OLLAMA_URL=os.getenv('OLLAMA_URL','http://127.0.0.1:11434')
EMBEDDING_MODEL=os.getenv('EMBEDDING_MODEL','nomic-embed-text')
EMBEDDING_DIMENSION=768


def ensure_vector_table(db) -> None:
    db.execute(text(
        "CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks "
        "USING vec0(chunk_id integer primary key, embedding float[768])"
    ))
    db.commit()


def _raw_connection(db):
    return db.connection().connection.driver_connection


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
    ensure_vector_table(db)
    existing=db.scalar(select(DocumentChunk).where(DocumentChunk.document_id==document_id).limit(1))
    if existing:
        synchronize_existing_chunks(db)
        return
    for page in pages:
        text=page.get('text','').strip()
        for chunk_index,chunk in enumerate(chunk_text(text)):
            chunk_row=DocumentChunk(
                document_id=document_id,
                page_number=page['page_number'],
                chunk_index=chunk_index,
                text=chunk,
                embedding=json.dumps(embed(chunk)),
            )
            db.add(chunk_row)
            db.flush()
            _raw_connection(db).execute(
                "INSERT INTO vec_chunks(chunk_id, embedding) VALUES (?, ?)",
                (chunk_row.id, sqlite_vec.serialize_float32(json.loads(chunk_row.embedding))),
            )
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
    ensure_vector_table(db)
    query_embedding=embed(query)
    matches=_raw_connection(db).execute(
        "SELECT chunk_id, distance FROM vec_chunks "
        "WHERE embedding MATCH ? AND k = ? "
        "ORDER BY distance",
        (sqlite_vec.serialize_float32(query_embedding), limit),
    ).fetchall()
    if not matches:
        return []

    chunk_ids=[row[0] for row in matches]
    chunks={
        chunk.id:(chunk,filename)
        for chunk,filename in db.execute(
            select(DocumentChunk,Document.filename)
            .join(Document,Document.id==DocumentChunk.document_id)
            .where(DocumentChunk.id.in_(chunk_ids))
        ).all()
    }
    distances={chunk_id:distance for chunk_id,distance in matches}
    return [
        {
            'document_id':chunk.document_id,
            'filename':filename,
            'page_number':chunk.page_number,
            'snippet':chunk.text[:1800],
            'score':round(1.0/(1.0+distances[chunk.id]),4),
        }
        for chunk_id in chunk_ids
        for chunk,filename in [chunks.get(chunk_id,(None,None))]
        if chunk is not None
    ]


def synchronize_existing_chunks(db) -> None:
    ensure_vector_table(db)
    indexed={row[0] for row in _raw_connection(db).execute(
        "SELECT chunk_id FROM vec_chunks"
    ).fetchall()}
    chunks=db.scalars(select(DocumentChunk)).all()
    changed=False
    for chunk in chunks:
        if chunk.id in indexed:
            continue
        try:
            embedding=json.loads(chunk.embedding)
        except (json.JSONDecodeError,TypeError):
            continue
        _raw_connection(db).execute(
            "INSERT INTO vec_chunks(chunk_id, embedding) VALUES (?, ?)",
            (chunk.id, sqlite_vec.serialize_float32(embedding)),
        )
        changed=True
    if changed:
        db.commit()
