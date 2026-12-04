import os
import concurrent.futures
import requests
import streamlit as st

st.set_page_config(page_title="AI Control Center", page_icon="🤖", layout="wide")

def secret(name, default=""):
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:
        return os.getenv(name, default)

def openai_call(api_key, model, prompt, timeout):
    r = requests.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "input": prompt},
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    if data.get("output_text"):
        return data["output_text"]
    chunks = []
    for item in data.get("output", []):
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                chunks.append(part.get("text", ""))
    return "\n".join(chunks).strip() or str(data)

def gemini_call(api_key, model, prompt, timeout):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = requests.post(
        url,
        params={"key": api_key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    return "\n".join(
        p.get("text", "") for c in data.get("candidates", [])
        for p in c.get("content", {}).get("parts", [])
    ).strip() or str(data)

def claude_call(api_key, model, prompt, timeout):
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]},
        timeout=timeout,
    )
    r.raise_for_status()
    data = r.json()
    return "\n".join(x.get("text", "") for x in data.get("content", []) if x.get("type") == "text").strip()

st.title("🤖 AI Control Center")
st.caption("One task → Gemini research + Claude review + ChatGPT final synthesis")

with st.sidebar:
    st.header("Provider connections")
    st.caption("Enter API keys here for this session, or configure Streamlit Secrets for deployment.")
    openai_key = st.text_input("OpenAI API key", value=secret("OPENAI_API_KEY"), type="password")
    openai_model = st.text_input("OpenAI model ID", value=secret("OPENAI_MODEL", ""))
    gemini_key = st.text_input("Gemini API key", value=secret("GEMINI_API_KEY"), type="password")
    gemini_model = st.text_input("Gemini model ID", value=secret("GEMINI_MODEL", ""))
    claude_key = st.text_input("Claude API key", value=secret("ANTHROPIC_API_KEY"), type="password")
    claude_model = st.text_input("Claude model ID", value=secret("ANTHROPIC_MODEL", ""))
    timeout = st.slider("Request timeout (seconds)", 30, 180, 90)

st.info("Keys are used only by this running app session unless you deliberately save them in your hosting provider's Secrets settings. Never paste API keys into chat.")
task = st.text_area("Your task", height=160, placeholder="Example: Research the causes of the French Revolution and prepare a clear Hindi documentary outline.")
extra = st.text_area("Additional instructions (optional)", height=80)

ready = all([openai_key, openai_model, gemini_key, gemini_model, claude_key, claude_model])
if not ready:
    st.warning("To run all three together, enter all three API keys and the model IDs enabled for your provider accounts. Model availability and free quotas vary by account and region.")

if st.button("🚀 Run all three AIs", type="primary", disabled=not (ready and task.strip()), use_container_width=True):
    base = f"Task:\n{task.strip()}\n\nAdditional instructions:\n{extra.strip() or 'None'}"
    prompts = {
        "Gemini": "Act as a careful research assistant. Find the key facts, explain uncertainty, and flag anything that needs verification.\n\n" + base,
        "Claude": "Act as an expert writer and editor. Produce a well-structured, clear draft. Note assumptions and possible weaknesses.\n\n" + base,
    }
    results = {}
    errors = {}
    with st.spinner("Gemini and Claude are working in parallel..."):
        jobs = {
            "Gemini": lambda: gemini_call(gemini_key, gemini_model, prompts["Gemini"], timeout),
            "Claude": lambda: claude_call(claude_key, claude_model, prompts["Claude"], timeout),
        }
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(fn): name for name, fn in jobs.items()}
            for future in concurrent.futures.as_completed(futures):
                name = futures[future]
                try:
                    results[name] = future.result()
                except Exception as e:
                    errors[name] = str(e)

    if errors:
        st.error("At least one parallel provider call failed. Check the provider, model ID, API access, quota, and key.")
        for name, err in errors.items():
            with st.expander(f"{name} error"):
                st.code(err)
    if results:
        st.subheader("AI responses")
        cols = st.columns(2)
        for col, name in zip(cols, ["Gemini", "Claude"]):
            with col:
                st.markdown(f"### {name}")
                st.markdown(results.get(name, "_No response returned._"))
        if len(results) == 2:
            synthesis = (
                "You are the lead AI coordinator. Combine the following research and editorial draft into one accurate, useful final answer. "
                "Resolve contradictions explicitly, do not invent facts, and list remaining uncertainties. Respond in the language of the user's task.\n\n"
                f"USER TASK:\n{base}\n\nGEMINI RESEARCH:\n{results['Gemini']}\n\nCLAUDE DRAFT:\n{results['Claude']}"
            )
            with st.spinner("ChatGPT is combining both results..."):
                try:
                    final = openai_call(openai_key, openai_model, synthesis, timeout)
                    st.subheader("🏁 Final answer — ChatGPT")
                    st.markdown(final)
                    st.download_button("Download final answer (.txt)", final, file_name="ai-control-center-result.txt")
                except Exception as e:
                    st.error("ChatGPT final synthesis failed. The Gemini and Claude results are still available above.")
                    st.code(str(e))

st.divider()
st.caption("This is a starter application, not a hosted service. API calls require provider API access and may incur charges. A free hosting tier does not make paid API usage free.")
