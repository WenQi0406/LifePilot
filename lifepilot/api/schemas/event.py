from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from lifepilot.domain.event import Event
from lifepilot.domain.life_object import LifeObjectStatus


class EventCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    title: str


class EventView(BaseModel):
    id: UUID
    type: Literal["event"]
    title: str
    description: str | None
    status: LifeObjectStatus


def to_event_view(event: Event) -> EventView:
    return EventView(
        id=event.id,
        type="event",
        title=event.title,
        description=event.description,
        status=event.status,
    )
