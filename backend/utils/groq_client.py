import asyncio
import time
from typing import Optional
from groq import Groq
from config import get_settings

_client: Optional[Groq] = None
MODEL = "openai/gpt-oss-20b"


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        settings = get_settings()
        _client = Groq(api_key=settings.groq_api_key, timeout=30.0)
    return _client


async def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    retries: int = 3,
    agent_name: str = "unknown",
    trace=None,
) -> str:
    from utils.langfuse_client import create_generation, end_generation
    client = get_groq_client()
    generation = create_generation(trace, agent_name, system_prompt, user_prompt, MODEL)

    def _call():
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content, response.usage

    for attempt in range(retries):
        try:
            loop = asyncio.get_running_loop()
            t0 = time.monotonic()
            result, usage = await loop.run_in_executor(None, _call)
            latency = time.monotonic() - t0
            end_generation(generation, result, {
                "input": usage.prompt_tokens,
                "output": usage.completion_tokens,
                "total": usage.total_tokens,
                "latency_ms": int(latency * 1000),
            })
            return result
        except Exception as e:
            err = str(e).lower()
            if "rate_limit" in err or "429" in err:
                wait = 5 * (attempt + 1)
                await asyncio.sleep(wait)
            elif "timeout" in err or "timed out" in err:
                end_generation(generation, f"TIMEOUT: {e}")
                raise RuntimeError(f"Groq API timed out after 30s (attempt {attempt + 1})")
            elif attempt < retries - 1:
                await asyncio.sleep(1)
            else:
                end_generation(generation, f"ERROR: {e}")
                raise RuntimeError(f"Groq API error after {retries} attempts: {e}")

    raise RuntimeError("Groq API: max retries exceeded")
