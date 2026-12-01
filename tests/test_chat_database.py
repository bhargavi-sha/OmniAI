"""Round-trip coverage for persistent chatbot conversations."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app import create_app
from backend.app.ai_services.lm_studio_client import LMStudioClient
from backend.app.errors import LMStudioUnavailable


class StubLocalModel:
    def complete(self, messages, temperature=0.7, max_tokens=1024):
        return {"text": "A locally generated answer.", "model": "test-local-model"}


class UnavailableLocalModel:
    def __init__(self, message):
        self.message = message

    def complete(self, messages, temperature=0.7, max_tokens=1024):
        raise LMStudioUnavailable(self.message)


class ChatDatabaseTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "chat-test.sqlite3"
        self.app = create_app({
            "TESTING": True,
            "DATABASE_PATH": str(self.database_path),
        })
        self.app.extensions["lm_studio_client"] = StubLocalModel()
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_chat_turn_persists_and_can_be_reopened_and_deleted(self):
        response = self.client.post("/api/chat", json={
            "messages": [{"role": "user", "content": "What is 2 + 2?"}],
        })
        self.assertEqual(response.status_code, 200)
        conversation_id = response.json["conversation_id"]
        self.assertTrue(self.database_path.exists())

        long_text = "Explain this detailed subject. " + ("context " * 1000)
        long_response = self.client.post("/api/chat", json={
            "messages": [{"role": "user", "content": long_text}],
        })
        self.assertEqual(long_response.status_code, 200)
        second_id = long_response.json["conversation_id"]
        self.assertNotEqual(second_id, conversation_id)

        # Recreate the Flask app against the same SQLite file to model a restart.
        restarted_app = create_app({
            "TESTING": True,
            "DATABASE_PATH": str(self.database_path),
        })
        restarted_app.extensions["lm_studio_client"] = StubLocalModel()
        restarted_client = restarted_app.test_client()

        listed = restarted_client.get("/api/chat/conversations")
        summaries = {item["id"]: item for item in listed.json["conversations"]}
        self.assertEqual(set(summaries), {conversation_id, second_id})
        self.assertEqual(summaries[conversation_id]["message_count"], 2)

        reopened = restarted_client.get(f"/api/chat/conversations/{conversation_id}")
        self.assertEqual(reopened.status_code, 200)
        self.assertEqual([m["role"] for m in reopened.json["messages"]], ["user", "assistant"])
        self.assertEqual(reopened.json["messages"][0]["content"], "What is 2 + 2?")
        self.assertEqual(reopened.json["messages"][1]["content"], "A locally generated answer.")
        self.assertTrue(reopened.json["messages"][0]["created_at"])

        deleted = restarted_client.delete(f"/api/chat/conversations/{conversation_id}")
        self.assertEqual(deleted.status_code, 200)
        remaining = restarted_client.get("/api/chat/conversations").json["conversations"]
        self.assertEqual([item["id"] for item in remaining], [second_id])

    def test_empty_and_oversized_messages_are_rejected_without_saving(self):
        empty = self.client.post("/api/chat", json={
            "messages": [{"role": "user", "content": "  "}],
        })
        self.assertEqual(empty.status_code, 400)
        too_large = self.client.post("/api/chat", json={
            "messages": [{"role": "user", "content": "x" * 12001}],
        })
        self.assertEqual(too_large.status_code, 400)
        self.assertIn("12000-character limit", too_large.json["error"])
        self.assertEqual(self.client.get("/api/chat/conversations").json["conversations"], [])

    def test_no_loaded_model_returns_useful_unavailable_error(self):
        client = LMStudioClient("http://localhost:1234/v1")
        with patch.object(client, "_json_request", return_value={"data": []}):
            with self.assertRaisesRegex(LMStudioUnavailable, "Load a local model"):
                client.complete([{"role": "user", "content": "hello"}])

        for error_message in (
            "LM Studio has no available model. Load a local model first.",
            "Cannot reach LM Studio. Start its local server.",
        ):
            self.app.extensions["lm_studio_client"] = UnavailableLocalModel(error_message)
            response = self.client.post("/api/chat", json={
                "messages": [{"role": "user", "content": "hello"}],
            })
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json["code"], "lm_studio_unavailable")
            self.assertIn(error_message, response.json["error"])
        self.assertEqual(self.client.get("/api/chat/conversations").json["conversations"], [])


if __name__ == "__main__":
    unittest.main()
