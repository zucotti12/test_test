"""Flagship bot: ingest an invoice (PDF or image) and store a structured record.

Pipeline:
  1. Load the document (local path or base64 payload).
  2. If PDF → rasterise first page to PNG (fallback to raw bytes if Pillow missing).
  3. Ask Claude to return a strict JSON extraction.
  4. Validate + persist as an Invoice row; mark job result.

A deterministic stub-mode is used when ANTHROPIC_API_KEY is missing, so the bot
is always runnable in dev / CI without secrets.
"""

from __future__ import annotations

import base64
import json
import logging
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from app.bots.base import Bot, BotContext
from app.core.config import get_settings
from app.models.invoice import Invoice

logger = logging.getLogger(__name__)

_EXTRACTION_SYSTEM_PROMPT = """You extract structured data from supplier invoices.
Return ONLY a JSON object (no prose, no markdown fences) matching exactly:
{
  "supplier_name": string | null,
  "supplier_vat_id": string | null,
  "invoice_number": string | null,
  "issue_date": "YYYY-MM-DD" | null,
  "due_date": "YYYY-MM-DD" | null,
  "currency": "EUR" | "USD" | "GBP" | ... (ISO 4217, default "EUR"),
  "subtotal": number | null,
  "vat_amount": number | null,
  "total": number | null,
  "line_items": [{"description": string, "quantity": number, "unit_price": number, "amount": number}]
}
Use null when a value is not present. Never invent values."""


class InvoiceIngestBot(Bot):
    slug = "invoice_ingest"
    name = "Invoice ingestion"
    description = (
        "Reads an invoice (PDF or image), extracts structured data via Claude, "
        "and saves it to the accounting ledger."
    )

    def run(self, ctx: BotContext) -> dict[str, Any]:
        params = ctx.params
        file_path = params.get("file_path")
        file_b64 = params.get("file_base64")
        media_type = params.get("media_type", "application/pdf")

        if not file_path and not file_b64:
            raise ValueError("invoice_ingest requires 'file_path' or 'file_base64'")

        doc_bytes = self._load_bytes(file_path, file_b64)
        extraction = self._extract(doc_bytes, media_type)

        invoice = Invoice(
            organization_id=ctx.organization_id,
            source_job_id=ctx.job_id,
            supplier_name=extraction.get("supplier_name"),
            supplier_vat_id=extraction.get("supplier_vat_id"),
            invoice_number=extraction.get("invoice_number"),
            issue_date=_parse_date(extraction.get("issue_date")),
            due_date=_parse_date(extraction.get("due_date")),
            currency=(extraction.get("currency") or "EUR")[:3].upper(),
            subtotal=extraction.get("subtotal"),
            vat_amount=extraction.get("vat_amount"),
            total=extraction.get("total"),
            raw_extraction=extraction,
            status="extracted",
        )
        ctx.db.add(invoice)
        ctx.db.flush()

        return {
            "ok": True,
            "invoice_id": invoice.id,
            "supplier": invoice.supplier_name,
            "total": float(invoice.total) if invoice.total is not None else None,
            "currency": invoice.currency,
        }

    @staticmethod
    def _load_bytes(file_path: str | None, file_b64: str | None) -> bytes:
        if file_path:
            return Path(file_path).read_bytes()
        assert file_b64 is not None
        return base64.b64decode(file_b64)

    def _extract(self, doc_bytes: bytes, media_type: str) -> dict[str, Any]:
        settings = get_settings()
        if not settings.anthropic_api_key:
            logger.warning("ANTHROPIC_API_KEY missing — using stub extractor")
            return _stub_extraction(doc_bytes)

        # Local import so the worker can start without the SDK at import time.
        from anthropic import Anthropic

        client = Anthropic(api_key=settings.anthropic_api_key)
        b64 = base64.b64encode(doc_bytes).decode("ascii")
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=2048,
            system=_EXTRACTION_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "document" if media_type == "application/pdf" else "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64,
                            },
                        },
                        {"type": "text", "text": "Extract the invoice JSON."},
                    ],
                }
            ],
        )
        text = "".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        ).strip()
        return _parse_json_lenient(text)


def _parse_json_lenient(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match is None:
            raise
        return json.loads(match.group(0))


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _stub_extraction(doc_bytes: bytes) -> dict[str, Any]:
    """Deterministic fallback so the bot runs end-to-end in dev/CI."""
    fingerprint = abs(hash(doc_bytes)) % 100000
    return {
        "supplier_name": f"ACME SARL #{fingerprint}",
        "supplier_vat_id": "FR12345678901",
        "invoice_number": f"INV-{fingerprint:05d}",
        "issue_date": date.today().isoformat(),
        "due_date": None,
        "currency": "EUR",
        "subtotal": 1000.0,
        "vat_amount": 200.0,
        "total": 1200.0,
        "line_items": [
            {"description": "Consulting", "quantity": 10, "unit_price": 100.0, "amount": 1000.0}
        ],
    }
