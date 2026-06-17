import time
import json
import httpx
from app.config import settings


class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
        self.timeout = httpx.Timeout(120.0)

    def chat(self, system_prompt: str, user_message: str, temperature: float | None = None, max_tokens: int | None = None, top_p: float | None = None) -> dict:
        temp = temperature if temperature is not None else settings.DRAFT_TEMPERATURE
        mt = max_tokens if max_tokens is not None else settings.DRAFT_MAX_TOKENS
        tp = top_p if top_p is not None else settings.DRAFT_TOP_P

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temp,
            "max_tokens": mt,
            "top_p": tp,
            "frequency_penalty": settings.DRAFT_FREQUENCY_PENALTY,
        }

        start = time.time()
        last_error = None

        for attempt in range(4):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                if resp.status_code == 429:
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                body = resp.json()
                return {
                    "content": body["choices"][0]["message"]["content"],
                    "tokens_in": body.get("usage", {}).get("prompt_tokens", 0),
                    "tokens_out": body.get("usage", {}).get("completion_tokens", 0),
                    "duration_ms": int((time.time() - start) * 1000),
                    "success": True,
                    "error": None,
                }
            except Exception as e:
                last_error = str(e)
                if attempt < 1:
                    time.sleep(1)
                    continue

        return {
            "content": "",
            "tokens_in": 0,
            "tokens_out": 0,
            "duration_ms": int((time.time() - start) * 1000),
            "success": False,
            "error": last_error,
        }

    def chat_stream(self, system_prompt: str, user_message: str, temperature: float | None = None, max_tokens: int | None = None, top_p: float | None = None):
        temp = temperature if temperature is not None else settings.DRAFT_TEMPERATURE
        mt = max_tokens if max_tokens is not None else settings.DRAFT_MAX_TOKENS
        tp = top_p if top_p is not None else settings.DRAFT_TOP_P

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temp,
            "max_tokens": mt,
            "top_p": tp,
            "frequency_penalty": settings.DRAFT_FREQUENCY_PENALTY,
            "stream": True,
        }

        with httpx.Client(timeout=self.timeout) as client:
            with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue


deepseek = DeepSeekClient()
