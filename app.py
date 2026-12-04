
import os
import requests
import streamlit as st

st.set_page_config(
    page_title="Trinity AI Control Center",
    page_icon="🤖",
    layout="wide"
)

def get_secret(name):
    try:
        return st.secrets.get(name, os.getenv(name, ""))
    except Exception:
        return os.getenv(name, "")

st.title("🤖 Trinity AI Control Center")
st.caption("Gemini Research Assistant")

st.sidebar.header("Gemini Connection")

api_key = st.sidebar.text_input(
    "Gemini API Key",
    value=get_secret("GEMINI_API_KEY"),
    type="password"
)

model = st.sidebar.text_input(
    "Gemini Model ID",
    value="gemini-3.8-flash"
)

timeout = st.sidebar.slider(
    "Timeout (seconds)", 30, 180, 90
)

st.success("Gemini Only Mode")

task = st.text_area(
    "अपना सवाल या काम लिखें",
    height=180,
    placeholder="भारत के इतिहास पर रिपोर्ट तैयार करो..."
)

if st.button("🚀 Run Gemini", type="primary"):
    if not api_key.strip():
        st.error("Gemini API Key डालें।")
    elif not task.strip():
        st.warning("पहले अपना सवाल लिखें।")
    else:
        url = (
            "https://generativelanguage.googleapis.com/"
            "v1beta/models/"
            + model.strip()
            + ":generateContent"
        )

        headers = {
            "x-goog-api-key": api_key.strip(),
            "Content-Type": "application/json"
        }

        payload = {
            "contents": [{
                "parts": [{"text": task.strip()}]
            }],
            "generationConfig": {
                "maxOutputTokens": 4000
            }
        }

        with st.spinner("Gemini जवाब तैयार कर रहा है..."):
            try:
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=timeout
                )

                if not response.ok:
                    try:
                        error = response.json().get(
                            "error", {}
                        ).get("message", "Unknown API error")
                    except Exception:
                        error = "API returned an unreadable error."

                    st.error(
                        f"Gemini HTTP {response.status_code}: {error}"
                    )

                else:
                    data = response.json()
                    parts = []

                    for candidate in data.get("candidates", []):
                        for part in candidate.get(
                            "content", {}
                        ).get("parts", []):
                            if part.get("text"):
                                parts.append(part["text"])

                    answer = "\n".join(parts).strip()

                    if answer:
                        st.subheader("Gemini का जवाब")
                        st.markdown(answer)

                        st.download_button(
                            "Download Answer",
                            answer,
                            file_name="gemini-answer.txt"
                        )
                    else:
                        st.warning(
                            "Gemini ने कोई text जवाब नहीं दिया।"
                        )

            except requests.Timeout:
                st.error("Request timeout. दोबारा कोशिश करें।")

            except requests.RequestException:
                st.error(
                    "Network error. Internet connection जाँचें।"
                )

st.divider()
st.caption("Trinity AI Control Center | Gemini Only")
