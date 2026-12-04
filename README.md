# AI Control Center

A mobile-friendly Streamlit starter that sends one task to Gemini and Claude in parallel, then asks ChatGPT to synthesize both responses.

## Included
- One task box and optional instructions
- Parallel Gemini + Claude requests
- ChatGPT final synthesis
- Visible provider errors instead of silently pretending a call succeeded
- Downloadable final text output
- Environment variables / Streamlit Secrets configuration

## Important status
This package contains application source code. It is **not deployed**, and no provider account or API is connected by default. You must configure valid API keys and model IDs from each provider. API access and usage may cost money; free quotas vary and can change. No unlimited-free promise is made.

## Run locally
1. Install Python 3.10 or newer.
2. Unzip this folder.
3. Open a terminal in this folder and run:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```

4. Open the local URL printed by Streamlit.

## Configure keys
You can enter keys in the app sidebar for the current session, or configure them as environment variables / Streamlit Secrets:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `ANTHROPIC_API_KEY`
- `ANTHROPIC_MODEL`

Use model IDs currently available to your provider accounts. The app deliberately does not assume that a particular model name is enabled for every account.

For Streamlit Community Cloud, deploy this folder from a GitHub repository and add the six values under **App settings → Secrets**. Keep the repository private if it contains other private project material; never add actual API keys to source files or Git history.

## Mobile and PC
Once deployed to a cloud host, open the same app URL in a phone or computer browser. Streamlit Community Cloud may offer a free hosting tier, subject to its current limits and availability.

## Troubleshooting
- `401` / `403`: check key validity and provider API permissions.
- `404`: check the model ID and endpoint availability.
- `429`: quota or rate limit reached; wait or check provider limits.
- Timeout / network error: retry or increase timeout.
- If one research provider fails, the app displays its error and does not pretend the full three-AI workflow completed.

## Architecture
User task → Gemini research + Claude draft (parallel) → ChatGPT synthesis → downloadable result.
