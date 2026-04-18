from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.bots.base import Bot

BOT_REGISTRY: dict[str, type["Bot"]] = {}
