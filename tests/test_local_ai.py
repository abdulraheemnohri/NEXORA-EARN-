import json
import unittest
from unittest.mock import patch
from modules import local_ai

class LocalAITests(unittest.TestCase):
    def test_status_reports_models(self):
        with patch.object(local_ai, "_request", return_value={"models":[{"name":"qwen2.5:3b","size":123}]}):
            result=local_ai.status()
        self.assertTrue(result["available"])
        self.assertEqual(result["models"][0]["name"],"qwen2.5:3b")

    def test_status_handles_missing_ollama(self):
        with patch.object(local_ai, "_request", side_effect=ConnectionError("offline")):
            self.assertFalse(local_ai.status()["available"])

    def test_generate_uses_local_endpoint_and_returns_draft(self):
        response={"response":"A concise product description."}
        with patch.object(local_ai, "_request", return_value=response) as request:
            result=local_ai.generate("product_description","qwen2.5:3b","A small offline calculator.")
        self.assertEqual(result["text"],response["response"])
        self.assertFalse(result["saved"])
        self.assertEqual(request.call_args.args[0],"/api/generate")
        self.assertEqual(request.call_args.kwargs["timeout"],120)

    def test_rejects_unknown_task_and_large_context(self):
        with self.assertRaises(ValueError):
            local_ai.generate("shell","model","anything")
        with self.assertRaises(ValueError):
            local_ai.generate("readme","model","x"*(local_ai.MAX_PROMPT+1))

    def test_rejects_non_loopback_host(self):
        with patch.dict("os.environ",{"NEXORA_OLLAMA_HOST":"https://example.com"}):
            with self.assertRaises(ValueError):
                local_ai.status()

if __name__ == "__main__":
    unittest.main()
