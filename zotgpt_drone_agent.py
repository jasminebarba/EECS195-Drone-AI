"""Optional text summary of one synthetic run. No API calls on import."""

import json
import os

from telemetry import simulate


def analyze(client, model, report):
    response = client.chat.completions.create(
        model=model,
        max_tokens=200,
        messages=[
            {"role": "system", "content": (
                "Summarize this simulated telemetry in two sentences. "
                "Use only the reported values. Treat null as unknown. "
                "Do not infer flight safety or suggest flight commands."
            )},
            {"role": "user", "content": json.dumps(report)},
        ],
    )
    text = response.choices[0].message.content
    if not text or not text.strip():
        raise ValueError("Empty model response")
    return text.strip()


def main():
    from dotenv import load_dotenv
    from openai import APIError, OpenAI

    load_dotenv()
    try:
        key = os.environ["ZOTGPT_API_KEY"]
        url = os.environ["ZOTGPT_BASE_URL"]
        model = os.environ["ZOTGPT_MODEL"]
    except KeyError as error:
        raise SystemExit(f"Missing {error.args[0]}") from None

    if not url.startswith("https://") or not key.strip() or not model.strip():
        raise SystemExit("Check the gateway HTTPS URL, key and model.")

    report = simulate()
    try:
        with OpenAI(api_key="gateway-auth", base_url=url, timeout=30,
                    max_retries=0, default_headers={"x-portkey-api-key": key}) as client:
            print(analyze(client, model, report))
    except (APIError, ValueError, IndexError) as error:
        raise SystemExit(f"Summary unavailable ({type(error).__name__})") from None


if __name__ == "__main__":
    main()
