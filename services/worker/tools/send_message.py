"""Send a test message to the queue (dev tool, not shipped in the image).

uv run python tools/send_message.py --note-id 1          # a good message
uv run python tools/send_message.py --raw "not json"     # a poison message
uv run python tools/send_message.py --note-id 1 --count 20
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from azure.identity.aio import DefaultAzureCredential  # noqa: E402
from azure.servicebus import ServiceBusMessage  # noqa: E402
from azure.servicebus.aio import ServiceBusClient  # noqa: E402

from app.config import settings  # noqa: E402


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--note-id", type=int, default=1)
    parser.add_argument("--raw", help="send this exact string instead of a valid event")
    parser.add_argument("--count", type=int, default=1)
    args = parser.parse_args()

    body = args.raw if args.raw is not None else f'{{"note_id": {args.note_id}}}'
    async with DefaultAzureCredential() as credential:
        async with ServiceBusClient(settings.fully_qualified_namespace, credential) as client:
            async with client.get_queue_sender(settings.queue_name) as sender:
                await sender.send_messages([ServiceBusMessage(body) for _ in range(args.count)])
    print(f"sent {args.count} message(s): {body}")


if __name__ == "__main__":
    asyncio.run(main())
