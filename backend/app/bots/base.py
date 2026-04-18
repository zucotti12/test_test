from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session


@dataclass(slots=True)
class BotContext:
    """Runtime context handed to a bot execution.

    Carries the DB session, the organization scope, and the job-specific params.
    Bots must not leak data across organizations.
    """

    db: Session
    organization_id: int
    job_id: int
    params: dict[str, Any]


class Bot(ABC):
    """Base class for every RPA bot shipped by AutoFlow.

    Subclasses register themselves automatically in BOT_REGISTRY via __init_subclass__.
    """

    slug: str = ""
    name: str = ""
    description: str = ""

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if cls.slug:
            from app.bots.registry import BOT_REGISTRY

            BOT_REGISTRY[cls.slug] = cls

    @abstractmethod
    def run(self, ctx: BotContext) -> dict[str, Any]:
        """Execute the bot and return a JSON-serialisable result payload."""
