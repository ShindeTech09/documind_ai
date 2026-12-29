import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from backend.app.services.jobs import jobs, subscribe, unsubscribe

router=APIRouter(prefix='/jobs',tags=['Jobs'])

@router.get('/{job_id}')
def get_job(job_id:str):
    job=jobs.get(job_id)
    if not job:
        raise HTTPException(404,'Job not found')
    return {
        'id':job.id,'status':job.status,'stage':job.stage,'message':job.message,
        'progress':job.progress,'document_id':job.document_id,'error':job.error,
    }

@router.get('/{job_id}/events')
async def job_events(job_id:str):
    try:
        job,queue=subscribe(job_id)
    except KeyError:
        raise HTTPException(404,'Job not found')

    async def stream():
        try:
            for event in job.events:
                yield f"data: {json.dumps(event)}\n\n"
            while True:
                try:
                    event=await asyncio.wait_for(queue.get(),timeout=15)
                    yield f"data: {json.dumps(event)}\n\n"
                    if event['stage']=='complete' or event['stage']=='error':
                        break
                except asyncio.TimeoutError:
                    yield ': keep-alive\n\n'
        finally:
            unsubscribe(job_id,queue)

    return StreamingResponse(stream(),media_type='text/event-stream',headers={
        'Cache-Control':'no-cache','X-Accel-Buffering':'no',
    })
