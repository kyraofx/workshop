"""Run with: python3 -m streamlit run app.py --server.address 127.0.0.1"""

import streamlit as st

from chatbot import ChatBot, ChatError, MAX_MESSAGE_CHARS, MODELS, load_api_key


st.set_page_config(page_title="Mini Chatbot", page_icon="💬", layout="centered")

if "bot" not in st.session_state:
    try:
        st.session_state.bot = ChatBot(load_api_key())
    except (RuntimeError, OSError):
        st.error("Add OPENROUTER_API_KEY to workshop/.env, then reload this page.")
        st.stop()
    st.session_state.messages = []
    st.session_state.summary = None

bot = st.session_state.bot

with st.sidebar:
    st.title("Mini Chatbot")
    st.caption("Your workshop AI assistant")
    choice = st.selectbox(
        "Choose a model",
        list(MODELS),
        format_func=lambda key: MODELS[key][0].split("/")[1],
        key="model_choice",
    )
    model, description, input_rate, output_rate = MODELS[choice]
    bot.model = model
    st.write(description)
    st.caption(f"Approx. USD per million tokens: ${input_rate:.2f} input · ${output_rate:.2f} output")
    st.divider()
    summarize = st.button("Summarize conversation", disabled=not bot.transcript, use_container_width=True)
    st.caption("One or two sentences. Uses an additional API request.")
    if st.button("Clear conversation", disabled=not st.session_state.messages, use_container_width=True):
        bot.reset()
        st.session_state.messages = []
        st.session_state.summary = None
        st.rerun()
    st.divider()
    st.caption("Messages are sent to OpenRouter and the selected model provider. Chat memory lasts for this browser session.")
    st.caption("Replies use the last 8 exchanges. Summaries use the full conversation. Cost estimates use list prices; actual charges can differ.")

st.title("Let's talk.")
st.caption("Ask a question, explore an idea, or work through a problem.")

if summarize:
    previous_usage = bot.last_usage
    try:
        with st.spinner("Summarizing your conversation…"):
            text = bot.summarize()
        st.session_state.summary = {"text": text, "usage": bot.usage_text()}
    except ChatError as error:
        st.error(str(error))
        if bot.last_usage is not previous_usage:
            st.caption(bot.usage_text())

if st.session_state.summary:
    with st.container(border=True):
        st.subheader("Conversation summary")
        st.write(st.session_state.summary["text"])
        st.caption(st.session_state.summary["usage"])

if not st.session_state.messages:
    st.info("Start with something like: “Explain APIs with a simple example.”")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "usage" in message:
            st.caption(message["model"] + " · " + message["usage"])

prompt = st.chat_input("Type your message…", max_chars=MAX_MESSAGE_CHARS)
if prompt and prompt.strip():
    with st.chat_message("user"):
        st.markdown(prompt)
    try:
        with st.spinner("Thinking…"):
            answer = bot.reply(prompt)
        st.session_state.messages.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer, "model": bot.model, "usage": bot.usage_text()},
        ])
        st.session_state.summary = None
        st.rerun()
    except ChatError as error:
        st.error(str(error))
        st.caption("Your message wasn't added to the conversation. You can edit it below and send again.")
        st.code(prompt, language=None)
