"""Shared helpers: RabbitMQ connection, the fanout exchange, and subscribe() for the subscribers."""
import json
import sys

import pika

EXCHANGE = "dang-ky"  # input channel: registration publishes here, fanout copies to every bound queue

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


def connect():
    return pika.BlockingConnection(pika.ConnectionParameters("localhost"))


def declare_exchange(ch):
    ch.exchange_declare(EXCHANGE, "fanout", durable=True)


def subscribe(default_queue, handle):
    """Consume notifications and call handle(tb, naive) for each one.

    CLI flags:
      --queue NAME  use queue NAME instead of the subscriber's own queue (Q2: several programs share one queue)
      --naive       temporary queue (exclusive, deleted when the program stops) + auto-ack: the broken version for Q3, Q5
    """
    args = sys.argv[1:]
    naive = "--naive" in args
    queue = args[args.index("--queue") + 1] if "--queue" in args else default_queue

    ch = connect().channel()
    declare_exchange(ch)
    if naive:
        queue = ch.queue_declare("", exclusive=True).method.queue  # random name, deleted on disconnect
    else:
        ch.queue_declare(queue, durable=True)  # survives subscriber downtime and broker restarts
    ch.queue_bind(queue, EXCHANGE)
    ch.basic_qos(prefetch_count=1)

    def on_message(ch, method, props, body):
        handle(json.loads(body), naive)
        if not naive:
            ch.basic_ack(method.delivery_tag)  # ack only after processing: if we die midway, the broker redelivers

    ch.basic_consume(queue, on_message, auto_ack=naive)
    print(f"[{default_queue}] đang nghe queue '{queue}'{' (naive)' if naive else ''}...")
    try:
        ch.start_consuming()
    except KeyboardInterrupt:
        pass
