import os
import concurrent.futures
from urllib.parse import quote

import requests
import streamlit as st

st.set_page_config(page_title="Trinity AI Control Center", page_icon="🤖", layout="wide")

DEFAULTS = {
    "OPENAI_MODEL": "gpt-5.4-mini",
    "GEMINI_MODEL": "gemini-3.8-flash",
    "ANTHROPIC_MODEL": "claude-haiku-5-5",
}

class ProviderError(Exception):
    pass


def secret(name, default=""):
    try:
        value = st.secrets.get(name, None)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(name, default)


def api_error(response, provider, api_key):
    """Return a short provider error without exposing request headers or keys."""
    try:
        data = response.json()
        err = data.get("error", {})
        message = err.get("message") or err.get("type") or data.get("message")
        if not message:
            message = "Provider returned an error without a readable message."
    except Exception:
        message = "Provider returned a non-JSON error response."
    message = str(message).replace(api_key, "[REDACTED]")
    return ProviderError(f"{provider} returned HTTP {response.status_code}: {message[:700]}")


def post_json(url, *, headers, payload, timeout, provider, api_key):
    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout,
        )
    except requests.Timeout:
        raise ProviderError(f"{provider}: request timed out after {timeout} seconds.")
    except requests.RequestException:
        raise ProviderError(f"{provider}: network/request error. Check internet and try again.")
    if not response.ok:
        raise api_error(response, provider, api_key)
    try:
        return response.json()
    except ValueError:
        raise ProviderError(f"{provider}: received an unreadable response.")


def openai_call(api_key, model, prompt, timeout):
    data = post_json(
        "https://api.openai.com/v1/responses",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        payload={
            "model": model,
            "input": prompt,
            "max_output_tokens": 4000,
        },
        timeout=timeout,
        provider="OpenAI",
        api_key=api_key,
    )
    if data.get("output_text"):
        return data["output_text"]
    chunks = []
    for item in data.get("output", []):
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                chunks.append(part.get("text", ""))
    result = "\n".join(chunks).strip()
    if not result:
        raise ProviderError("OpenAI: response contained no text output.")
    return result


def gemini_call(api_key, model, prompt, timeout):
    # Send the key in a header, not in the URL/query string.
    model_path = quote(model.strip().removeprefix("models/"), safe="-._")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_path}:generateContent"
    data = post_json(
        url,
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        },
        payload={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 4000},
        },
        timeout=timeout,
        provider="Gemini",
        api_key=api_key,
    )
    parts = []
    for candidate in data.get("candidates", []):
        content = candidate.get("content", {})
        for part in content.get("parts", []):
            if part.get("text"):
                parts.append(part["text"])
    result = "\n".join(parts).strip()
    if not result:
        block = data.get("promptFeedback", {}).get("blockReason")
        if block:
            raise ProviderError(f"Gemini: request was blocked ({block}).")
        raise ProviderError("Gemini: response contained no text. Check model access and API quota.")
    return result


def claude_call(api_key, model, prompt, timeout):
    data = post_json(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        payload={
            "model": model,
            "max_tokens": 4000,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=timeout,
        provider="Claude",
        api_key=api_key,
    )
    result = "\n".join(
        item.get("text", "")
        for item in data.get("content", [])
        if item.get("type") == "text"
    ).strip()
    if not result:
        raise ProviderError("Claude: response contained no text output.")
    return result


st.title("🤖 Trinity AI Control Center")
st.caption("Gemini researches → Claude reviews → ChatGPT synthesizes")

with st.sidebar:
    st.header("Provider connections")
    st.caption("Keys entered here stay in this app session. For persistent deployment, use Streamlit Secrets.")
    openai_key = st.text_input("OpenAI API key", value=secret("OPENAI_API_KEY"), type="password")
    openai_model = st.text_input("OpenAI model ID", value=secret("OPENAI_MODEL", DEFAULTS["OPENAI_MODEL"]))
    gemini_key = st.text_input("Gemini API key", value=secret("GEMINI_API_KEY"), type="password")
    gemini_model = st.text_input("Gemini model ID", value=secret("GEMINI_MODEL", DEFAULTS["GEMINI_MODEL"]))
    claude_key = st.text_input("Claude API key", value=secret("ANTHROPIC_API_KEY"), type="password")
    claude_model = st.text_input("Claude model ID", value=secret("ANTHROPIC_MODEL", DEFAULTS["ANTHROPIC_MODEL"]))
    timeout = st.slider("Request timeout (seconds)", 30, 180, 90)

st.info(
    "API keys are never displayed in results or error messages. "
    "Keys entered here are session-only unless saved in Streamlit Secrets."
)
st.warning(
    "API calls may incur charges. A free hosting tier does not make provider API usage free. "
    "Check account billing and obtain a parent/guardian's approval before using any paid API."
)

task = st.text_area(
    "Your task",
    height=150,
    placeholder="Example: भारत के इतिहास पर 5 महत्वपूर्ण तथ्यों की स्रोत-सहित रिपोर्ट बनाओ।",
)
extra = st.text_area("Additional instructions (optional)", height=80)

ready = all([
    openai_key.strip(), openai_model.strip(),
    gemini_key.strip(), gemini_model.strip(),
    claude_key.strip(), claude_model.strip(),
])

if not ready:
    st.warning("तीनों API keys और उनके model IDs भरने के बाद Run दबाएँ।")

if st.button(
    "🚀 Run all three AIs",
    type="primary",
    disabled=not (ready and task.strip()),
    use_container_width=True,
):
    base = (
        f"USER TASK:\n{task.strip()}\n\n"
        f"ADDITIONAL INSTRUCTIONS:\n{extra.strip() or 'None'}"
    )
    results = {}
    errors = {}

    # Step 1: Gemini research
    gemini_prompt = (
        "You are the research agent. Research the user's task carefully. "
        "Separate well-established facts from uncertainty. Include source names or URLs "
        "when you know them; never invent citations.\n\n" + base
    )
    with st.status("Step 1/3: Gemini is researching…", expanded=True) as status:
        try:
            results["Gemini"] = gemini_call(
                gemini_key.strip(), gemini_model.strip(), gemini_prompt, timeout
            )
            status.update(label="Step 1/3: Gemini research complete", state="complete")
        except Exception as exc:
            errors["Gemini"] = str(exc)
            status.update(label="Step 1/3: Gemini failed", state="error")

    # Step 2: Claude reviews Gemini's research. If Gemini failed, Claude creates
    # an independent draft so the workflow can still return a useful partial result.
    if "Gemini" in results:
        claude_prompt = (
            "You are the independent fact-checker and editor. Review the Gemini research below. "
            "Identify unsupported claims, correct inaccuracies, point out missing context, "
            "and produce a revised concise draft. Do not claim to have verified sources you did not access.\n\n"
            f"USER TASK:\n{base}\n\nGEMINI RESEARCH:\n{results['Gemini']}"
        )
    else:
        claude_prompt = (
            "Gemini research was unavailable. Create an independent careful draft for the task. "
            "Clearly flag claims that need source verification and do not invent citations.\n\n" + base
        )

    with st.status("Step 2/3: Claude is reviewing…", expanded=True) as status:
        try:
            results["Claude"] = claude_call(
                claude_key.strip(), claude_model.strip(), claude_prompt, timeout
            )
            status.update(label="Step 2/3: Claude review complete", state="complete")
        except Exception as exc:
            errors["Claude"] = str(exc)
            status.update(label="Step 2/3: Claude failed", state="error")

    # Step 3: OpenAI synthesizes whichever valid results are available.
    gemini_text = results.get("Gemini", "Gemini did not return a result.")
    claude_text = results.get("Claude", "Claude did not return a result.")
    synthesis_prompt = (
        "You are the lead AI coordinator. Produce the final answer to the user's task. "
        "Use the available agent outputs, resolve contradictions carefully, do not invent facts "
        "or sources, and explicitly flag remaining uncertainty. If an agent failed, do not pretend "
        "it contributed. Respond in the language of the user's task.\n\n"
        f"USER TASK:\n{base}\n\nGEMINI RESEARCH:\n{gemini_text}\n\nCLAUDE REVIEW:\n{claude_text}"
    )

    with st.status("Step 3/3: ChatGPT is preparing the final answer…", expanded=True) as status:
        try:
            final = openai_call(
                openai_key.strip(), openai_model.strip(), synthesis_prompt, timeout
            )
            results["ChatGPT"] = final
            status.update(label="Step 3/3: ChatGPT synthesis complete", state="complete")
        except Exception as exc:
            errors["OpenAI"] = str(exc)
            status.update(label="Step 3/3: ChatGPT synthesis failed", state="error")

    st.subheader("AI responses")
    cols = st.columns(2)
    for col, name in zip(cols, ["Gemini", "Claude"]):
        with col:
            st.markdown(f"### {name}")
            if name in results:
                st.markdown(results[name])
            else:
                st.warning("No response returned.")

    st.markdown("### 🏁 Final answer — ChatGPT")
    if "ChatGPT" in results:
        st.markdown(results["ChatGPT"])
        st.download_button(
            "Download final answer (.txt)",
            results["ChatGPT"],
            file_name="trinity-ai-result.txt",
        )
    else:
        st.warning("ChatGPT could not produce the final synthesis.")

    if errors:
        st.subheader("Provider diagnostics")
        for name, message in errors.items():
            with st.expander(f"{name} error details"):
                st.error(message)

st.divider()
st.caption(
    "Trinity AI Control Center is a starter application. Provider availability, quotas, "
    "model access and billing depend on each provider account."
)
