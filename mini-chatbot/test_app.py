import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class InterfaceTests(unittest.TestCase):
    @patch("chatbot.load_api_key", return_value="test-key")
    @patch("chatbot.urllib.request.urlopen")
    def test_chat_model_summary_and_clear(self, request, key):
        request.side_effect = lambda *a, **k: io.BytesIO(json.dumps({
            "choices": [{"message": {"content": "Hello, Alex!"}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 5},
        }).encode())
        app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.button[0].disabled)
        app.chat_input[0].set_value("My name is Alex").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.chat_message), 2)
        self.assertTrue(any("Estimated cost" in c.value for c in app.caption))
        app.selectbox[0].select("2").run()
        self.assertEqual(app.session_state["bot"].model, "google/gemini-2.5-flash-lite")
        self.assertEqual(len(app.chat_message), 2)
        request.side_effect = lambda *a, **k: io.BytesIO(json.dumps({
            "choices": [{"message": {"content": '{"sentences": ["Alex introduced themselves."]}'}}],
            "usage": {"prompt_tokens": 30, "completion_tokens": 7},
        }).encode())
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["summary"]["text"], "Alex introduced themselves.")
        app.button[1].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.chat_message), 0)
        self.assertIsNone(app.session_state["summary"])


if __name__ == "__main__":
    unittest.main()
