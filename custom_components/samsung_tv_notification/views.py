"""HTTP View to serve notification media directly to the Samsung TV."""

import time
import secrets
from typing import Dict, Tuple
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.network import get_url

# Cache store: token -> (bytes, content_type, expiration_timestamp)
_MEDIA_STORE: Dict[str, Tuple[bytes, str, float]] = {}


def register_media(data: bytes, content_type: str = "image/jpeg", ttl_seconds: int = 60) -> str:
    """Store media bytes in memory and return a secure access token."""
    token = secrets.token_urlsafe(16)
    _cleanup_expired()
    _MEDIA_STORE[token] = (data, content_type, time.time() + ttl_seconds)
    return token


def _cleanup_expired() -> None:
    """Remove expired media items from memory."""
    now = time.time()
    expired = [k for k, v in _MEDIA_STORE.items() if v[2] < now]
    for k in expired:
        _MEDIA_STORE.pop(k, None)


def get_media_url(hass: HomeAssistant, token: str) -> str:
    """Get the full URL reachable by the TV for this media token."""
    base_url = get_url(hass, allow_internal=True, allow_ip=True)
    return f"{base_url}/api/samsung_tv_notification/media/{token}.jpg"


class SamsungTvNotificationMediaView(HomeAssistantView):
    """View to serve generated or proxied notification media to Samsung TV without authentication."""

    url = "/api/samsung_tv_notification/media/{token}.jpg"
    name = "api:samsung_tv_notification:media"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        """Handle GET requests from the TV."""
        _cleanup_expired()
        entry = _MEDIA_STORE.get(token)
        if not entry:
            return web.Response(status=404, text="Media expired or not found")

        content, content_type, _ = entry
        headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-cache, no-store",
            "Connection": "close",
        }
        return web.Response(body=content, headers=headers)

    async def head(self, request: web.Request, token: str) -> web.Response:
        """Handle HEAD requests from the TV."""
        _cleanup_expired()
        entry = _MEDIA_STORE.get(token)
        if not entry:
            return web.Response(status=404)

        content, content_type, _ = entry
        headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(content)),
            "Accept-Ranges": "bytes",
            "Connection": "close",
        }
        return web.Response(status=200, headers=headers)
