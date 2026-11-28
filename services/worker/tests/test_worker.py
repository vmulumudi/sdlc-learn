import pytest

from app.handler import InvalidMessage, NoteEvent, parse
from app.main import settle


class FakeMessage:
    def __init__(self, body: str):
        self.body = body

    def __str__(self) -> str:
        return self.body


class FakeReceiver:
    def __init__(self):
        self.calls: list[str] = []

    async def complete_message(self, msg):
        self.calls.append("complete")

    async def abandon_message(self, msg):
        self.calls.append("abandon")

    async def dead_letter_message(self, msg, reason=None, error_description=None):
        self.calls.append(f"dead_letter:{reason}")


def test_parse_valid():
    assert parse('{"note_id": 7}') == NoteEvent(note_id=7)


@pytest.mark.parametrize("raw", ["not json", "{}", '{"note_id": "abc"}', ""])
def test_parse_invalid_raises(raw):
    with pytest.raises(InvalidMessage):
        parse(raw)


async def test_good_message_is_completed():
    seen = []

    async def handler(event):
        seen.append(event.note_id)

    receiver = FakeReceiver()
    assert await settle(receiver, FakeMessage('{"note_id": 3}'), handler) == "completed"
    assert seen == [3]
    assert receiver.calls == ["complete"]


async def test_invalid_message_is_dead_lettered_without_calling_handler():
    async def handler(event):
        raise AssertionError("must not run")

    receiver = FakeReceiver()
    assert await settle(receiver, FakeMessage("garbage"), handler) == "dead-lettered"
    assert receiver.calls == ["dead_letter:invalid-message"]


async def test_handler_error_is_abandoned_for_retry():
    async def handler(event):
        raise RuntimeError("database down")

    receiver = FakeReceiver()
    assert await settle(receiver, FakeMessage('{"note_id": 1}'), handler) == "abandoned"
    assert receiver.calls == ["abandon"]
