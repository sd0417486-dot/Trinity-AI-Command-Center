
import os
import requests
import streamlit as st

st.set_page_config(
    page_title="Trinity AI Control Center",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Trinity AI Control Center")
st.caption("Gemini • ChatGPT • Claude")

def get_secret(name):
    try:
        return st.secrets.get(name, os.getenv(name, ""))
    except Exception:
        return os.getenv(name, "")

with st.sidebar:
    st.header("AI Connections")
    gemini_key = st.text_input("Gemini API Key", value=get_secret("GEMINI_API_KEY"), type="password")
    openai_key = st.text_input("OpenAI API Key", value=get_secret("OPENAI_API_KEY"), type="password")
    claude_key = st.text_input("Claude API Key", value=get_secret("ANTHROPIC_API_KEY"), type="password")

    gemini_model = st.text_input("Gemini Model", "gemini-3.5-flash-lite")
    openai_model = st.text_input("OpenAI Model", "gpt-5.4-mini")
    claude_model = st.text_input("Claude Model", "claude-haiku-4-5-20251001")
    timeout = st.slider("Timeout (seconds)", 30, 180, 90)

task = st.text_area(
    "अपना सवाल या काम लिखें",
    height=180,
    placeholder="यहाँ अपना सवाल लिखें..."
)

def call_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model.strip()}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": gemini_key.strip()},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=timeout
    )
    r.raise_for_status()
    data = r.json()
    return "\n".join(
        p.get("text", "")
        for c in data.get("candidates", [])
        for p in c.get("content", {}).get("parts", [])
    )

def call_openai(prompt):
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {openai_key.strip()}"},
        json={
            "model": openai_model.strip(),
            "messages": [{"role": "user", "content": prompt}]
        },
        timeout=timeout
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def call_claude(prompt):
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": claude_key.strip(),
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        },
        json={
            "model": claude_model.strip(),
            "max_tokens": 3000,
            "messages": [{"role": "user", "content": prompt}]
        },
        timeout=timeout
    )
    r.raise_for_status()
    return "\n".join(
        item.get("text", "")
        for item in r.json().get("content", [])
        if item.get("type") == "text"
    )

if task.strip():
    st.subheader("Run AI")
    col1, col2, col3 = st.columns(3)

    if col1.button("🚀 Run Gemini", use_container_width=True):
        if not gemini_key.strip():
            st.error("Gemini API Key missing")
        else:
            try:
                with st.spinner("Gemini working..."):
                    st.markdown(call_gemini(task))
            except requests.RequestException as e:
                st.error(f"Gemini error: {e}")

    if col2.button("🚀 Run ChatGPT", use_container_width=True):
        if not openai_key.strip():
            st.error("OpenAI API Key missing")
        else:
            try:
                with st.spinner("ChatGPT working..."):
                    st.markdown(call_openai(task))
            except requests.RequestException as e:
                st.error(f"OpenAI error: {e}")

    if col3.button("🚀 Run Claude", use_container_width=True):
        if not claude_key.strip():
            st.error("Claude API Key missing")
        else:
            try:
                with st.spinner("Claude working..."):
                    st.markdown(call_claude(task))
            except requests.RequestException as e:
                st.error(f"Claude error: {e}")
else:
    st.info("पहले अपना सवाल लिखें।")

st.divider()
st.caption("Trinity AI Control Center")
