from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import current_user, db_dep
from app.bots.registry import BOT_REGISTRY
from app.models.invoice import Invoice
from app.models.job import BotJob
from app.models.user import User
from app.schemas.jobs import InvoiceOut, JobCreateIn, JobOut
from app.workers.tasks import run_bot_job

router = APIRouter(prefix="/bots", tags=["bots"])


@router.get("")
def list_bots() -> list[dict]:
    return [
        {"slug": slug, "name": cls.name, "description": cls.description}
        for slug, cls in BOT_REGISTRY.items()
    ]


@router.post("/jobs", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateIn,
    user: User = Depends(current_user),
    db: Session = Depends(db_dep),
) -> JobOut:
    if payload.bot_slug not in BOT_REGISTRY:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown bot: {payload.bot_slug}")

    job = BotJob(
        organization_id=user.organization_id,
        bot_slug=payload.bot_slug,
        params=payload.params,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    async_result = run_bot_job.delay(job.id)
    job.celery_task_id = async_result.id
    db.commit()
    db.refresh(job)
    return JobOut.model_validate(job)


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    user: User = Depends(current_user),
    db: Session = Depends(db_dep),
    limit: int = 50,
) -> list[JobOut]:
    rows = db.scalars(
        select(BotJob)
        .where(BotJob.organization_id == user.organization_id)
        .order_by(desc(BotJob.created_at))
        .limit(limit)
    ).all()
    return [JobOut.model_validate(r) for r in rows]


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(
    job_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(db_dep),
) -> JobOut:
    job = db.get(BotJob, job_id)
    if job is None or job.organization_id != user.organization_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "job not found")
    return JobOut.model_validate(job)


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(
    user: User = Depends(current_user),
    db: Session = Depends(db_dep),
    limit: int = 50,
) -> list[InvoiceOut]:
    rows = db.scalars(
        select(Invoice)
        .where(Invoice.organization_id == user.organization_id)
        .order_by(desc(Invoice.created_at))
        .limit(limit)
    ).all()
    return [InvoiceOut.model_validate(r) for r in rows]
