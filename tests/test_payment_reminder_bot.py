from datetime import date, timedelta
from types import SimpleNamespace

from app.bots.payment_reminder import PaymentReminderBot, _tone_for


class FakeScalarResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class FakeDB:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self, _query):
        return FakeScalarResult(self._rows)


def _fake_invoice(days_overdue: int, **overrides):
    return SimpleNamespace(
        id=overrides.get("id", 1),
        organization_id=1,
        supplier_name=overrides.get("supplier_name", "ACME"),
        invoice_number=overrides.get("invoice_number", "INV-001"),
        total=overrides.get("total", 1000),
        currency="EUR",
        due_date=date.today() - timedelta(days=days_overdue),
        status="extracted",
    )


def test_tone_escalates_with_lateness():
    assert "polite" in _tone_for(0)
    assert "firm" in _tone_for(35)
    assert "final" in _tone_for(70)


def test_payment_reminder_drafts_one_per_overdue():
    invoices = [_fake_invoice(5, id=1), _fake_invoice(45, id=2)]
    ctx = SimpleNamespace(
        db=FakeDB(invoices),
        organization_id=1,
        job_id=1,
        params={"dry_run": True},
    )
    out = PaymentReminderBot().run(ctx)
    assert out["ok"] is True
    assert out["count"] == 2
    assert {d["days_overdue"] for d in out["drafts"]} == {5, 45}
