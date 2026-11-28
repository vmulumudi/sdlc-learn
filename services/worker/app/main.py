import asyncio
import logging
import signal

from azure.identity.aio import DefaultAzureCredential
from azure.servicebus.aio import ServiceBusClient

from app.config import settings
from app.handler import InvalidMessage, parse, process

log = logging.getLogger("worker")


async def settle(receiver, msg, handler=process) -> str:
    """Run the handler, then tell Service Bus what happened to the message.

    completed     -> removed from the queue
    abandoned     -> lock released, redelivered (delivery count +1); after the queue's
                     MaxDeliveryCount the broker dead-letters it automatically
    dead-lettered -> moved to the dead-letter queue now (permanent failure)
    """
    try:
        event = parse(str(msg))
        await handler(event)
    except InvalidMessage as exc:
        log.warning("dead-lettering invalid message: %s", exc)
        await receiver.dead_letter_message(
            msg, reason="invalid-message", error_description=str(exc)[:1000]
        )
        return "dead-lettered"
    except Exception:
        log.exception("handler failed, abandoning for retry")
        await receiver.abandon_message(msg)
        return "abandoned"
    await receiver.complete_message(msg)
    return "completed"


async def run(stop: asyncio.Event) -> None:
    namespace = settings.fully_qualified_namespace
    log.info("starting: namespace=%s queue=%s", namespace, settings.queue_name)
    async with DefaultAzureCredential() as credential:
        async with ServiceBusClient(namespace, credential) as client:
            async with client.get_queue_receiver(settings.queue_name) as receiver:
                while not stop.is_set():
                    messages = await receiver.receive_messages(
                        max_message_count=10, max_wait_time=settings.poll_seconds
                    )
                    for msg in messages:
                        outcome = await settle(receiver, msg)
                        log.info("message %s: %s", msg.message_id, outcome)
    log.info("stopped cleanly")


async def main() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    # Container Apps sends SIGTERM when it scales a replica in: finish the current batch, exit.
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:  # Windows: no loop signal handlers; Ctrl+C still works
            pass
    await run(stop)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("azure").setLevel(logging.WARNING)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
