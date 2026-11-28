import asyncio
import logging

from pydantic import BaseModel, ValidationError

log = logging.getLogger("worker.handler")


class InvalidMessage(Exception):
    """The message can never succeed (bad JSON, missing field). Retrying is pointless."""


class NoteEvent(BaseModel):
    note_id: int


def parse(raw: str) -> NoteEvent:
    try:
        return NoteEvent.model_validate_json(raw)
    except ValidationError as exc:
        raise InvalidMessage(str(exc)) from exc


async def process(event: NoteEvent) -> None:
    """The actual business work. Today it only logs; later it would call the API or DB.

    Raise any ordinary exception here for a *temporary* failure (the message is retried).
    Raise InvalidMessage for a *permanent* one (the message goes straight to the DLQ).
    """
    log.info("processing note_id=%s", event.note_id)
    await asyncio.sleep(0.1)  # stand-in for real work
