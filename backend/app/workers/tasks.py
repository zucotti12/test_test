from __future__ import annotations

import logging
from datetime import datetime

from app.bots import BOT_REGISTRY  # side-effect: registers all bots
from app.bots.base import BotContext
from app.db.session import SessionLocal
from app.models.job import BotJob, JobStatus
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="autoflow.run_bot_job", bind=True, max_retries=2)
def run_bot_job(self, job_id: int) -> dict:
    """Execute a queued bot job against its organization scope."""
    db = SessionLocal()
    try:
        job = db.get(BotJob, job_id)
        if job is None:
            return {"ok": False, "error": "job not found"}

        bot_cls = BOT_REGISTRY.get(job.bot_slug)
        if bot_cls is None:
            job.status = JobStatus.failed
            job.error = f"unknown bot slug: {job.bot_slug}"
            job.finished_at = datetime.utcnow()
            db.commit()
            return {"ok": False, "error": job.error}

        job.status = JobStatus.running
        job.started_at = datetime.utcnow()
        db.commit()

        ctx = BotContext(
            db=db,
            organization_id=job.organization_id,
            job_id=job.id,
            params=job.params or {},
        )
        try:
            result = bot_cls().run(ctx)
            job.result = result
            job.status = JobStatus.succeeded
        except Exception as exc:  # surface error to dashboard
            logger.exception("bot %s failed for job %s", job.bot_slug, job.id)
            job.status = JobStatus.failed
            job.error = f"{type(exc).__name__}: {exc}"
            result = {"ok": False, "error": job.error}
        finally:
            job.finished_at = datetime.utcnow()
            db.commit()

        return result
    finally:
        db.close()
