from app.bots import BOT_REGISTRY


def test_registry_has_flagship_bots():
    assert "invoice_ingest" in BOT_REGISTRY
    assert "payment_reminder" in BOT_REGISTRY
    for slug, cls in BOT_REGISTRY.items():
        assert cls.slug == slug
        assert cls.name
        assert cls.description
