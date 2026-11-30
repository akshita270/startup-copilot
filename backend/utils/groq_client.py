import asyncio
import time
from typing import Optional
from groq import Groq
from config import get_settings

_client: Optional[Groq] = None
MODEL = "openai/gpt-oss-20b"
FALLBACK_MODEL = "llama-3.3-70b-versatile"


class _EmptyResponseError(RuntimeError):
    def __init__(self, msg: str, finish_reason: str = ""):
        super().__init__(msg)
        self.finish_reason = finish_reason

# Cost per million tokens: (input, output)
_MODEL_COSTS: dict[str, tuple[float, float]] = {
    "llama-3.3-70b-versatile": (0.59, 0.79),
    "openai/gpt-oss-20b": (0.60, 0.80),
}

def calc_cost(prompt_tokens: int, completion_tokens: int, model: str) -> float:
    inp, out = _MODEL_COSTS.get(model, (0.60, 0.80))
    return (prompt_tokens * inp + completion_tokens * out) / 1_000_000


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        settings = get_settings()
        _client = Groq(api_key=settings.groq_api_key, timeout=60.0)
    return _client


async def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    retries: int = 3,
    agent_name: str = "unknown",
) -> tuple[str, dict]:
    from utils.langfuse_client import agent_generation
    client = get_groq_client()

    def _call(model: str):
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = response.choices[0].message.content or ""
        finish_reason = response.choices[0].finish_reason
        if not content.strip():
            raise _EmptyResponseError(f"empty response (finish_reason={finish_reason})", finish_reason=finish_reason)
        return content, response.usage

    import structlog
    log = structlog.get_logger()

    with agent_generation(agent_name, MODEL, system_prompt, user_prompt) as gen:
        current_model = MODEL
        for attempt in range(retries):
            try:
                loop = asyncio.get_running_loop()
                t0 = time.monotonic()
                result, usage = await loop.run_in_executor(None, lambda: _call(current_model))
                if gen:
                    gen.update(
                        output=result[:4000],
                        usage_details={
                            "input": usage.prompt_tokens,
                            "output": usage.completion_tokens,
                            "total": usage.total_tokens,
                        },
                    )
                usage_dict = {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                    "model": current_model,
                    "cost_usd": calc_cost(usage.prompt_tokens, usage.completion_tokens, current_model),
                }
                return result, usage_dict
            except Exception as e:
                err = str(e).lower()
                log.warning("groq.attempt_failed", agent=agent_name, attempt=attempt, error=str(e)[:200])

                # Empty response (finish_reason=length) → try fallback model immediately
                if isinstance(e, _EmptyResponseError) and current_model != FALLBACK_MODEL:
                    log.warning("groq.fallback", agent=agent_name, from_model=current_model, to_model=FALLBACK_MODEL, reason="empty_response")
                    current_model = FALLBACK_MODEL
                    continue

                # Detect rate limit — parse Retry-After if the SDK exposes it
                is_rate_limit = "rate_limit" in err or "429" in err or "rate limit" in err
                if is_rate_limit:
                    retry_after = None
                    try:
                        # Groq SDK raises RateLimitError with a response attribute
                        resp_headers = getattr(getattr(e, "response", None), "headers", {})
                        retry_after = float(resp_headers.get("retry-after", 0) or 0)
                    except Exception:
                        pass
                    wait = retry_after if retry_after and retry_after > 0 else min(30 * (2 ** attempt), 120)
                    log.warning("groq.rate_limit", agent=agent_name, wait_s=wait, attempt=attempt)
                    await asyncio.sleep(wait)
                elif "timeout" in err or "timed out" in err:
                    if gen:
                        gen.update(output=f"TIMEOUT: {e}", level="ERROR")
                    raise RuntimeError(f"Groq API timed out after 30s (attempt {attempt + 1})")
                elif ("500" in err or "503" in err or "service unavailable" in err or "internal server" in err) and current_model != FALLBACK_MODEL:
                    log.warning("groq.fallback", agent=agent_name, from_model=current_model, to_model=FALLBACK_MODEL, error=str(e))
                    current_model = FALLBACK_MODEL
                    # retry immediately with fallback model, don't count as an attempt
                    continue
                elif attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt)  # 1s, 2s exponential
                else:
                    if gen:
                        gen.update(output=f"ERROR: {e}", level="ERROR")
                    raise RuntimeError(f"Groq API error after {retries} attempts: {e}")

    raise RuntimeError("Groq API: max retries exceeded")  # pragma: no cover
