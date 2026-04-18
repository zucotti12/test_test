from types import SimpleNamespace

from app.bots.invoice_ingest import InvoiceIngestBot, _parse_date, _parse_json_lenient


def test_invoice_bot_stub_extraction(tmp_path):
    pdf = tmp_path / "demo.pdf"
    pdf.write_bytes(b"%PDF-1.4 demo")

    bot = InvoiceIngestBot()
    captured = {}

    class FakeDB:
        def add(self, obj):
            captured["obj"] = obj

        def flush(self):
            captured["obj"].id = 42

    ctx = SimpleNamespace(
        db=FakeDB(),
        organization_id=1,
        job_id=7,
        params={"file_path": str(pdf), "media_type": "application/pdf"},
    )
    result = bot.run(ctx)

    assert result["ok"] is True
    assert result["invoice_id"] == 42
    assert result["currency"] == "EUR"
    assert captured["obj"].total == 1200.0


def test_parse_json_lenient_handles_prose_wrapping():
    text = 'Here is the JSON:\n{"supplier_name": "ACME", "total": 10.5}\nDone.'
    assert _parse_json_lenient(text) == {"supplier_name": "ACME", "total": 10.5}


def test_parse_date_roundtrip():
    assert _parse_date("2025-01-15").isoformat() == "2025-01-15"
    assert _parse_date("not a date") is None
    assert _parse_date(None) is None
