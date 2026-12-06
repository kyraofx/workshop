# Mini Chatbot

A conversational AI app with a Streamlit interface, three selectable models, short summaries, and per-request token, cost, and response-time details.

*Part of [Workshop](https://github.com/kyraofx/workshop) — a collection of hands-on technical learning projects.*

**Category:** AI Application Development  
**Learning Focus:** LLM API integration, conversation state, and Streamlit  
**Created:** December, 2026  
**Status:** Completed  
**Availability:** Local Only

## Overview

Mini Chatbot explores how to build a conversational app around an LLM API. It sends messages to OpenRouter, keeps conversation context in memory, and offers both a browser interface and a terminal interface. The project grew from a simple rules-based bot into an API-connected chatbot.

## Features

- Streamlit chat interface with a sidebar model picker and model descriptions.
- Three models: Llama 3.1 8B Instruct, Gemini 2.5 Flash Lite, and GPT-4.1 Mini. Switching models preserves history.
- Conversation summaries in one or two sentences, requested with a button or `/summary`.
- Input, output, and total tokens plus approximate USD cost after each reply and summary.
- Response time for the complete API request, including connection setup and receiving the answer.
- Session memory, clear/reset controls, and readable connection and API errors.
- API key loaded on the Python side; HTTPS certificate verification uses Python defaults plus certifi.

## Technologies

- Python 3.10+
- Streamlit
- OpenRouter Chat Completions API
- certifi for trusted certificate authorities
- Python standard library: urllib, JSON, SSL, unittest, and time

## How It Works

The interface sends each message to `ChatBot.reply()`. It combines a system prompt, the last eight successful exchanges, and the new message into a JSON request to OpenRouter. A successful reply is added to session history and displayed with token usage, estimated cost, and elapsed request time. Failed requests leave conversation history intact.

A separate full transcript remains in memory for summaries. Summarizing makes an additional paid API request, validates a one- or two-sentence response, and leaves the chat history unchanged. A new successful exchange clears the displayed summary. Very long summary requests may exceed a model's context limit.

Each browser session has its own conversation. Nothing is saved to disk; reloading or closing a tab can lose the session. Clear/reset removes local history, not requests already sent to providers.

Replies are capped at 400 tokens, and messages at 3,000 characters. Resent history counts toward input tokens. Cost estimates use these list prices, checked December 6, 2026:

| Model | Focus | Input / million tokens | Output / million tokens |
| --- | --- | --- | --- |
| [Llama 3.1 8B Instruct](https://openrouter.ai/meta-llama/llama-3.1-8b-instruct/) | Lowest cost here; simple chat | $0.02 | $0.04 |
| [Gemini 2.5 Flash Lite](https://openrouter.ai/google/gemini-2.5-flash-lite/pricing) | Fast, lightweight general tasks | $0.10 | $0.40 |
| [GPT-4.1 Mini](https://openrouter.ai/openai/gpt-4.1-mini) | Instruction following and coding | $0.40 | $1.60 |

Estimated cost = `(input tokens × input rate + output tokens × output rate) / 1,000,000`. Provider-specific pricing, caching, and fees can change the actual charge. Missing usage is reported as unavailable. The app requests routing sorted by price.

## Project Structure

- `app.py` — Streamlit chat interface and browser session state.
- `chatbot.py` — API client, conversation memory, model menu, summaries, usage estimates, latency, and terminal interface.
- `requirements.txt` — Python dependencies.
- `test_chatbot.py` — Backend tests using mocked API responses.
- `test_app.py` — Automated Streamlit interaction test.
- `.gitignore` — Excludes local keys and Python caches.

## How to Run

Install dependencies from the project folder:

```bash
cd /Users/kyraofx/Desktop/workshop/mini-chatbot
python3 -m pip install -r requirements.txt
```

The app reads `OPENROUTER_API_KEY` from the parent `workshop/.env` file. An environment variable with the same name takes priority. The existing workshop key works from this location; no copying is needed. Keep keys out of source control.

Start the browser interface:

```bash
python3 -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open the URL printed by Streamlit, normally http://127.0.0.1:8501. Keep the terminal running and use Ctrl+C to stop. Choose a model in the sidebar, type a message, or use the summary and clear buttons. Messages go to OpenRouter and the selected model provider.

For the terminal interface:

```bash
python3 chatbot.py
```

Select a model at startup. Commands are `/help`, `/model`, `/summary`, `/usage`, `/reset`, and `/quit`. The terminal also accepts `OPENROUTER_MODEL` as a startup model override. Hosting would require separate secret configuration rather than uploading the workshop `.env`.

## Testing & Results

Run the automated tests:

```bash
python3 -B -m unittest -v
```

All 12 tests passed during development. They cover history and reset, full-transcript summaries, sentence-count validation, model selection, per-model cost arithmetic, response timing, request limits, API failures, connection diagnostics, and certificate verification. The Streamlit test sends a message, switches models, summarizes, and clears the conversation.

Tests use mocked API responses and require no key, credits, or network. The user confirmed live API chat worked during development. Live behavior for every model and summary output has not been verified here. This environment denied local server socket binding, so browser appearance was not visually verified.

OpenRouter API reference: https://openrouter.ai/docs/api/reference/overview

---

### About Workshop

Workshop is my personal collection of small technical projects created to explore technologies through hands-on learning and experimentation.

Projects are intentionally limited in scope. They may be deployed, run locally, remain experimental, or be unfinished. They are not intended for production use or active maintenance.
