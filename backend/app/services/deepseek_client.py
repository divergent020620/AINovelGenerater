import time
import json
import httpx
from app.config import settings


class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
        self.timeout = httpx.Timeout(180.0)

    def _build_payload(self, system_prompt, user_message, temperature, max_tokens, top_p,
                       frequency_penalty=None, model=None, thinking_mode=None, thinking_budget=None,
                       reasoning_effort=None, extra_body=None):
        payload = {
            "model": model or settings.DEEPSEEK_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
        }
        fp = frequency_penalty if frequency_penalty is not None else settings.DRAFT_FREQUENCY_PENALTY
        payload["frequency_penalty"] = fp

        # Thinking / reasoning support (works with all deepseek-v4-* models)
        use_thinking = thinking_mode if thinking_mode is not None else settings.THINKING_MODE
        payload["thinking"] = {"type": "enabled"} if use_thinking else {"type": "disabled"}
        if use_thinking:
            budget = thinking_budget if thinking_budget is not None else settings.THINKING_BUDGET
            payload["thinking_token_budget"] = budget
            effort = reasoning_effort if reasoning_effort is not None else settings.REASONING_EFFORT
            payload["reasoning_effort"] = effort

        if extra_body:
            payload.update(extra_body)

        return payload

    def chat(self, system_prompt: str, user_message: str,
             temperature: float | None = None, max_tokens: int | None = None,
             top_p: float | None = None, frequency_penalty: float | None = None,
             model: str | None = None, thinking_mode: bool | None = None,
             thinking_budget: int | None = None,
             reasoning_effort: str | None = None, **kwargs) -> dict:
        temp = temperature if temperature is not None else settings.DRAFT_TEMPERATURE
        mt = max_tokens if max_tokens is not None else settings.DRAFT_MAX_TOKENS
        tp = top_p if top_p is not None else settings.DRAFT_TOP_P

        payload = self._build_payload(
            system_prompt, user_message, temp, mt, tp,
            frequency_penalty=frequency_penalty, model=model,
            thinking_mode=thinking_mode, thinking_budget=thinking_budget,
            reasoning_effort=reasoning_effort,
            extra_body=kwargs,
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        start = time.time()
        last_error = None

        for attempt in range(4):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.base_url}/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                if resp.status_code == 429:
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue
                resp.raise_for_status()
                body = resp.json()
                choice = body["choices"][0]
                msg = choice.get("message", {})
                content = msg.get("content", "")
                reasoning = msg.get("reasoning_content", "")
                if reasoning and not content:
                    content = reasoning
                return {
                    "content": content,
                    "reasoning_content": reasoning,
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
            "reasoning_content": "",
            "tokens_in": 0,
            "tokens_out": 0,
            "duration_ms": int((time.time() - start) * 1000),
            "success": False,
            "error": last_error,
        }

    async def chat_stream(self, system_prompt: str, user_message: str,
                          temperature: float | None = None, max_tokens: int | None = None,
                          top_p: float | None = None, frequency_penalty: float | None = None,
                          model: str | None = None, thinking_mode: bool | None = None,
                          thinking_budget: int | None = None,
                          reasoning_effort: str | None = None, **kwargs):
        temp = temperature if temperature is not None else settings.DRAFT_TEMPERATURE
        mt = max_tokens if max_tokens is not None else settings.DRAFT_MAX_TOKENS
        tp = top_p if top_p is not None else settings.DRAFT_TOP_P

        payload = self._build_payload(
            system_prompt, user_message, temp, mt, tp,
            frequency_penalty=frequency_penalty, model=model,
            thinking_mode=thinking_mode, thinking_budget=thinking_budget,
            reasoning_effort=reasoning_effort,
            extra_body=kwargs,
        )
        payload["stream"] = True

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            # Also capture reasoning_content for streaming reasoner
                            reasoning = delta.get("reasoning_content", "")
                            if reasoning:
                                yield reasoning
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue


deepseek = DeepSeekClient()
