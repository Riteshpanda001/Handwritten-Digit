"""
Shared SlowAPI rate limiter configuration and proxy-aware key extractor.
"""
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def get_real_client_ip(request: Request) -> str:
    """
    Extracts client IP, prioritizing the first entry in X-Forwarded-For
    to correctly identify users behind reverse proxies (like Render/Cloudflare),
    falling back to the standard client address.
    """
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip

    return get_remote_address(request)


limiter = Limiter(key_func=get_real_client_ip)
