import argparse
import json
import logging
import time
from pathlib import Path

from techlit_common.file_queue import FileQueue

logger = logging.getLogger("techlit-worker")


def process_once(queue: FileQueue, processed_log: Path) -> int:
    processed = 0
    processed_log.parent.mkdir(parents=True, exist_ok=True)
    with processed_log.open("a", encoding="utf-8") as stream:
        for message in queue.consume():
            stream.write(json.dumps({"kind": message.kind, "payload": message.payload}) + "\n")
            processed += 1
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="TechLIT foundation job worker")
    parser.add_argument("--queue-path", default=".runtime/queue")
    parser.add_argument("--processed-log", default=".runtime/worker/processed.jsonl")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--poll-seconds", type=float, default=2.0)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    queue = FileQueue(args.queue_path)
    logger.info("worker ready queue=%s", args.queue_path)

    while True:
        processed = process_once(queue, Path(args.processed_log))
        if processed:
            logger.info("processed %s job(s)", processed)
        if args.once:
            return
        time.sleep(args.poll_seconds)


if __name__ == "__main__":
    main()
