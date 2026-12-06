import io
import json
import socket
import ssl
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from chatbot import ChatBot, ChatError, MAX_TURNS, MODELS, choose_model, load_api_key


def response(text="Hello!"):
    return io.BytesIO(json.dumps({
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 3},
    }).encode())


class ChatBotTests(unittest.TestCase):
    @patch("chatbot.time.perf_counter", side_effect=[10.0, 11.25])
    @patch("chatbot.urllib.request.urlopen")
    def test_response_time_and_reset(self, call, clock):
        call.return_value = response()
        bot = ChatBot("test-key")
        bot.reply("Hello")
        self.assertEqual(bot.last_latency, 1.25)
        self.assertIn("Response time: 1.25s", bot.usage_text())
        bot.reset()
        self.assertIsNone(bot.last_latency)
        self.assertNotIn("Response time", bot.usage_text())

    @patch("chatbot.urllib.request.urlopen")
    def test_summary_uses_full_transcript_without_changing_chat(self, call):
        call.side_effect = lambda *a, **k: response()
        bot = ChatBot("test-key")
        for i in range(MAX_TURNS + 1):
            bot.reply(str(i))
        previous = bot.history.copy()
        call.side_effect = None
        call.return_value = response('{"sentences": ["We exchanged greetings.", "We tested memory."]}')
        self.assertEqual(bot.summarize(), "We exchanged greetings. We tested memory.")
        payload = json.loads(call.call_args.args[0].data)
        transcript = json.loads(payload["messages"][1]["content"])
        self.assertEqual(transcript[0]["content"], "0")
        self.assertEqual(bot.history, previous)
        bot.reset()
        with self.assertRaises(ChatError):
            bot.summarize()

    @patch("chatbot.urllib.request.urlopen")
    def test_summary_rejects_three_sentences_and_records_usage(self, call):
        bot = ChatBot("test-key")
        bot.transcript = [{"role": "user", "content": "Hello"}]
        call.return_value = response('{"sentences": ["One. Two. Three."]}')
        with self.assertRaises(ChatError):
            bot.summarize()
        self.assertIn("input=10", bot.usage_text())

    @patch("chatbot.urllib.request.urlopen")
    def test_cost_uses_request_model_after_switch(self, call):
        bot = ChatBot("test-key")
        self.assertIn("unavailable", bot.usage_text())
        call.return_value = response()
        bot.reply("Hello")
        bot.model = MODELS["3"][0]
        self.assertIn("$0.00000032", bot.usage_text())
        call.return_value = response()
        bot.reply("Again")
        self.assertIn("$0.00000880", bot.usage_text())

    @patch("builtins.print")
    @patch("builtins.input", side_effect=["invalid", "2"])
    def test_model_menu(self, read, write):
        self.assertEqual(choose_model(MODELS["1"][0]), MODELS["2"][0])
        for entry in MODELS.values():
            self.assertTrue(any(entry[1] in str(c) for c in write.call_args_list))

    @patch("chatbot.urllib.request.urlopen")
    def test_history_sent_and_reset(self, call):
        call.side_effect = [response(), response("Alex")]
        bot = ChatBot("test-key")
        bot.reply("My name is Alex")
        self.assertEqual(bot.reply("What's my name?"), "Alex")
        request = call.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual([m["role"] for m in payload["messages"]],
                         ["system", "user", "assistant", "user"])
        self.assertNotIn("test-key", request.data.decode())
        self.assertEqual(payload["max_tokens"], 400)
        context = call.call_args.kwargs["context"]
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertGreater(context.cert_store_stats()["x509_ca"], 0)
        self.assertEqual(bot.last_usage["prompt_tokens"], 10)
        bot.reset()
        self.assertEqual(bot.history, [])
        self.assertEqual(bot.last_usage, {})

    @patch("chatbot.urllib.request.urlopen")
    def test_failure_preserves_history_and_hides_credentials(self, call):
        call.side_effect = [response(), HTTPError("url", 401, "secret", {}, None)]
        bot = ChatBot("test-key")
        bot.reply("hello")
        previous = bot.history.copy()
        with self.assertRaisesRegex(ChatError, "API key rejected"):
            bot.reply("second message")
        self.assertEqual(bot.history, previous)

    @patch("chatbot.urllib.request.urlopen")
    def test_history_limit(self, call):
        call.side_effect = lambda *args, **kwargs: response()
        bot = ChatBot("test-key")
        for i in range(MAX_TURNS + 2):
            bot.reply(str(i))
        self.assertEqual(len(bot.history), MAX_TURNS * 2)
        self.assertEqual(bot.history[0]["content"], "2")

    @patch("chatbot.urllib.request.urlopen")
    def test_invalid_input_and_response(self, call):
        bot = ChatBot("test-key")
        for message in ["", "x" * 3001]:
            with self.assertRaises(ChatError):
                bot.reply(message)
        call.assert_not_called()
        for body in [b"not json", b'{}', b'{"choices": []}']:
            call.return_value = io.BytesIO(body)
            with self.assertRaises(ChatError):
                bot.reply("hello")
        self.assertEqual(bot.history, [])

    @patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-env-key"})
    def test_environment_key_takes_priority(self):
        self.assertEqual(load_api_key(), "test-env-key")

    @patch("chatbot.urllib.request.urlopen")
    def test_connection_diagnostics(self, call):
        for reason, expected in [(socket.gaierror(), "DNS lookup failed"),
                                 (ssl.SSLCertVerificationError(), "certificate"),
                                 (TimeoutError(), "timed out")]:
            call.side_effect = URLError(reason)
            with self.assertRaisesRegex(ChatError, expected):
                ChatBot("test-key").reply("hello")


if __name__ == "__main__":
    unittest.main()
