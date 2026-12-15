import json
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class QueueMessage:
    kind: str
    payload: dict[str, Any]


class FileQueue:
    """Small durable local queue used until the Redis queue is enabled."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.inbox = self.path / "inbox.jsonl"
        self.inbox.touch(exist_ok=True)

    def enqueue(self, message: QueueMessage) -> None:
        record = {"kind": message.kind, "payload": message.payload}
        with self.inbox.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")

    def consume(self) -> Iterator[QueueMessage]:
        remaining: list[str] = []
        with self.inbox.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    yield QueueMessage(kind=record["kind"], payload=record["payload"])
                except (KeyError, TypeError, json.JSONDecodeError) as exc:
                    remaining.append(line)
                    os.environ["TECHLIT_QUEUE_WARNING"] = (
                        f"Skipped malformed queue line {line_number}: {exc}"
                    )
        self.inbox.write_text("".join(remaining), encoding="utf-8")
