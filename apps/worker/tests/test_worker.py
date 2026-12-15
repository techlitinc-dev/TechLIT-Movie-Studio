from pathlib import Path

from techlit_common.file_queue import FileQueue, QueueMessage

from techlit_worker.main import process_once


def test_file_queue_round_trip(tmp_path: Path):
    queue = FileQueue(tmp_path / "queue")
    queue.enqueue(QueueMessage(kind="image", payload={"job_id": "job-1"}))
    processed_log = tmp_path / "processed.jsonl"
    assert process_once(queue, processed_log) == 1
    assert '"job_id": "job-1"' in processed_log.read_text(encoding="utf-8")
    assert process_once(queue, processed_log) == 0
