import asyncio
from dataclasses import dataclass, field
from typing import Callable
from uuid import uuid4


@dataclass
class Job:
    id: str
    status: str = "queued"
    stage: str = "queued"
    message: str = "Waiting to start"
    progress: int = 0
    document_id: str | None = None
    error: str | None = None
    events: list[dict] = field(default_factory=list)
    subscribers: list[asyncio.Queue] = field(default_factory=list)


jobs: dict[str, Job] = {}


def create_job() -> Job:
    job = Job(id=str(uuid4()))
    jobs[job.id] = job
    publish(job.id, "queued", "Job created", 0)
    return job


def publish(job_id: str, stage: str, message: str, progress: int) -> dict:
    job = jobs[job_id]
    if stage == "error":
        job.status = "error"
        job.error = message
    elif stage == "complete":
        job.status = "complete"
    else:
        job.status = "running"

    job.stage = stage
    job.message = message
    job.progress = max(job.progress, min(progress, 100))
    event = {
        "job_id": job_id,
        "status": job.status,
        "stage": stage,
        "message": message,
        "progress": job.progress,
    }
    job.events.append(event)

    for queue in list(job.subscribers):
        queue.put_nowait(event)
    return event


def subscribe(job_id: str) -> tuple[Job, asyncio.Queue]:
    if job_id not in jobs:
        raise KeyError(job_id)
    job = jobs[job_id]
    queue: asyncio.Queue = asyncio.Queue()
    job.subscribers.append(queue)
    return job, queue


def unsubscribe(job_id: str, queue: asyncio.Queue) -> None:
    job = jobs.get(job_id)
    if job and queue in job.subscribers:
        job.subscribers.remove(queue)
