"""Real local SQLite transaction and replay; simulated Kafka transport."""
import json
import os
from pathlib import Path
import runpy
import sqlite3
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
EVENT = {"schema_version": 1, "event_id": "recovery-1",
         "order_id": 101, "order_status": "COMPLETED",
         "event_type": "order.completed", "event_time": "2026-01-01T12:00:00Z"}

class Recovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.cwd = Path.cwd()
        os.chdir(self.temp.name)
        self.commits = 0

    def tearDown(self):
        os.chdir(self.cwd)
        self.temp.cleanup()

    def invoke(self, event, interrupted=False):
        owner = self
        class Message:
            def value(self):
                return json.dumps(event).encode()
            def error(self):
                return None
        class Consumer:
            def __init__(self, config):
                assert config["enable.auto.commit"] is False
            def subscribe(self, topics):
                assert topics == ["emap.events.orders.v1"]
            def poll(self, timeout):
                return Message()
            def commit(self, **kwargs):
                owner.commits += 1
                if interrupted:
                    raise RuntimeError("simulated offset commit failure")
                return [types.SimpleNamespace(error=None)]
            def close(self):
                pass
        fake = types.SimpleNamespace(Consumer=Consumer, KafkaException=RuntimeError)
        with patch.dict(sys.modules, {"confluent_kafka": fake}):
            runpy.run_path(str(ROOT / "streaming/order_consumer.py"))

    def rows(self):
        with sqlite3.connect("state/order_events.sqlite") as db:
            return db.execute("SELECT event_id,payload FROM events").fetchall()

    def test_replay_after_commit_failure(self):
        with self.assertRaisesRegex(RuntimeError, "simulated offset"):
            self.invoke(EVENT, interrupted=True)
        self.assertEqual(len(self.rows()), 1)
        self.invoke(EVENT)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.commits, 2)

    def test_conflicting_payload_rejected(self):
        self.invoke(EVENT)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.invoke({**EVENT, "order_id": 102})
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.commits, 1)

    def test_invalid_schema_never_commits(self):
        with self.assertRaisesRegex(ValueError, "Invalid order event"):
            self.invoke({**EVENT, "schema_version": 2})
        self.assertEqual(self.commits, 0)
        self.assertFalse(Path("state/order_events.sqlite").exists())

    def test_inconsistent_status_never_commits(self):
        with self.assertRaisesRegex(ValueError, "Invalid order event"):
            self.invoke({**EVENT, "order_status": "CANCELLED"})
        self.assertEqual(self.commits, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
