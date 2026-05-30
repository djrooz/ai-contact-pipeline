"""Anthropic Claude wrapper for JSON extraction tasks."""
import json
from typing import Optional, Union

from anthropic import Anthropic

from config import CLAUDE_API_KEY, CLAUDE_MODEL


def claude_json(prompt: str, key: Optional[str] = None,
                max_tokens: int = 1024,
                start: str = "{") -> Union[dict, list]:
    """Call Claude with JSON prefill. Use start='{' for objects, '[' for arrays."""
    client = Anthropic(api_key=key or CLAUDE_API_KEY)
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=max_tokens,
        messages=[
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": start},
        ],
    )
    raw = start + response.content[0].text
    if "```" in raw:
        raw = raw[:raw.index("```")]
    return json.loads(raw.strip())
