from datetime import datetime

from pydantic import BaseModel

from app.models.job import JobStatus


class JobCreateIn(BaseModel):
    bot_slug: str
    params: dict = {}


class JobOut(BaseModel):
    id: int
    bot_slug: str
    status: JobStatus
    params: dict
    result: dict | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None

    class Config:
        from_attributes = True


class InvoiceOut(BaseModel):
    id: int
    supplier_name: str | None
    invoice_number: str | None
    total: float | None
    currency: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
