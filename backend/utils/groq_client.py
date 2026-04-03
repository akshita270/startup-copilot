import asyncio
from typing import Optional
from groq import Groq
from config import get_settings

_client: Optional[Groq] = None


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        settings = get_settings()
        _client = Groq(api_key=settings.groq_api_key)
    return _client


async def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    retries: int = 3,
) -> str:
    """
    Call Groq chat completion with retry + exponential backoff.
    Runs the sync Groq SDK call in a thread pool to avoid blocking the event loop.
    """
    client = get_groq_client()

    def _call():
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    for attempt in range(retries):
        try:
            result = await asyncio.get_event_loop().run_in_executor(None, _call)
            return result
        except Exception as e:
            err = str(e).lower()
            if "rate_limit" in err or "429" in err:
                wait = 2 ** (attempt + 1)
                print(f"[Groq] Rate limit hit, waiting {wait}s (attempt {attempt+1})")
                await asyncio.sleep(wait)
            elif attempt < retries - 1:
                await asyncio.sleep(1)
            else:
                raise RuntimeError(f"Groq API error after {retries} attempts: {e}")

    raise RuntimeError("Groq API: max retries exceeded")
