import ipaddress
from urllib.parse import urlparse

_ALLOWED_SCHEMES = {"http", "https"}
_BLOCKED_HOSTNAMES = {"localhost"}


def is_safe_external_url(url: str) -> bool:
    """Best-effort guard against SSRF-prone URLs.

    Rejects non-http(s) schemes and literal loopback/private/link-local IPs
    or well-known local hostnames. Does not perform DNS resolution (no
    network call here) — a hostname that only resolves to a private IP at
    fetch time must still be rejected by the HTTP client/network layer.
    """
    try:
        parsed = urlparse(url)
    except ValueError:
        return False

    if parsed.scheme not in _ALLOWED_SCHEMES:
        return False

    hostname = parsed.hostname
    if not hostname:
        return False

    if hostname.lower() in _BLOCKED_HOSTNAMES or hostname.lower().endswith(".local"):
        return False

    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        return True

    return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast)
