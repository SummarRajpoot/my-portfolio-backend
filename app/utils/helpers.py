import math
import re
from datetime import datetime
from typing import Any

from fastapi import Request


def slugify(text: str) -> str:
    text_normalized = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    text_hyphenated = re.sub(r"[\s_-]+", "-", text_normalized)
    return text_hyphenated


def generate_excerpt(content: str, length: int = 200) -> str:
    if len(content) <= length:
        return content
    truncated = content[:length].rsplit(" ", 1)[0]
    return f"{truncated}..."


def calculate_read_time(content: str, words_per_minute: int = 200) -> str:
    words = re.findall(r"\w+", content)
    minutes = max(1, math.ceil(len(words) / max(1, words_per_minute)))
    return f"{minutes} min read"


def validate_email(email: str) -> bool:
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.match(pattern, email))


def format_datetime(dt: datetime) -> str:
    return dt.strftime("%b %d, %Y")


def get_client_ip(request: Request) -> str:
    x_forwarded_for: str | None = request.headers.get("x-forwarded-for")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    real_ip: str | None = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip
    client: Any = request.client
    if client is not None:
        return client.host
    return "0.0.0.0"

