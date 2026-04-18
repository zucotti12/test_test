"""Bot: dunning / payment reminder sequence for overdue invoices.

Finds invoices past due date (or past job-provided threshold), drafts a
personalised reminder via Claude (polite first, firmer after N days), and
either sends via SMTP or returns the draft for review (dry_run default).
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select

from app.bots.base import Bot, BotContext
from app.core.config import get_settings
from app.models.invoice import Invoice

logger = logging.getLogger(__name__)

_TONE_BY_LATENESS = [
    (0, "polite, friendly, assume oversight"),
    (15, "neutral, factual, mention due date"),
    (30, "firm, mention late fees per T&C"),
    (60, "final notice, mention collections"),
]


class PaymentReminderBot(Bot):
    slug = "payment_reminder"
    name = "Payment reminder"
    description = (
        "Scans overdue invoices and drafts a tone-appropriate dunning email per invoice."
    )

    def run(self, ctx: BotContext) -> dict[str, Any]:
        today = date.today()
        grace_days = int(ctx.params.get("grace_days", 0))
        dry_run = bool(ctx.params.get("dry_run", True))

        threshold = today - timedelta(days=grace_days)
        invoices = ctx.db.scalars(
            select(Invoice)
            .where(Invoice.organization_id == ctx.organization_id)
            .where(Invoice.due_date.is_not(None))
            .where(Invoice.due_date < threshold)
            .where(Invoice.status != "paid")
        ).all()

        drafts: list[dict[str, Any]] = []
        for inv in invoices:
            lateness = (today - inv.due_date).days if inv.due_date else 0
            tone = _tone_for(lateness)
            draft = _draft_email(inv, lateness, tone)
            drafts.append(
                {
                    "invoice_id": inv.id,
                    "supplier": inv.supplier_name,
                    "total": float(inv.total) if inv.total is not None else None,
                    "days_overdue": lateness,
                    "tone": tone,
                    "subject": draft["subject"],
                    "body": draft["body"],
                }
            )

        return {"ok": True, "count": len(drafts), "dry_run": dry_run, "drafts": drafts}


def _tone_for(days_overdue: int) -> str:
    tone = _TONE_BY_LATENESS[0][1]
    for threshold, label in _TONE_BY_LATENESS:
        if days_overdue >= threshold:
            tone = label
    return tone


def _draft_email(invoice: Invoice, lateness: int, tone: str) -> dict[str, str]:
    """Draft a reminder; uses Claude if configured, otherwise a deterministic template."""
    settings = get_settings()
    base_subject = f"Reminder: invoice {invoice.invoice_number or invoice.id} overdue"

    if not settings.anthropic_api_key:
        body = (
            f"Hello,\n\nOur records show invoice {invoice.invoice_number or invoice.id} "
            f"for {invoice.total} {invoice.currency} is {lateness} day(s) past due. "
            f"Could you confirm when we can expect payment?\n\nBest regards,\nAutoFlow"
        )
        return {"subject": base_subject, "body": body}

    from anthropic import Anthropic

    client = Anthropic(api_key=settings.anthropic_api_key)
    prompt = (
        f"Write a short dunning email. Tone: {tone}. "
        f"Supplier: {invoice.supplier_name}. Invoice #{invoice.invoice_number}. "
        f"Amount: {invoice.total} {invoice.currency}. Days overdue: {lateness}. "
        "Return JSON {\"subject\": ..., \"body\": ...}."
    )
    resp = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    import json
    import re

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", text)
        return json.loads(m.group(0)) if m else {"subject": base_subject, "body": text.strip()}
