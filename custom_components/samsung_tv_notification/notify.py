"""Notify entity platform for Samsung TV Notification."""

import logging
from typing import Any, Optional
from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DOMAIN,
    CONF_HOST,
    CONF_PORT,
    CONF_NAME,
    CONF_DURATION,
    CONF_FONT_SIZE,
    DEFAULT_PORT,
    DEFAULT_DURATION,
    DEFAULT_FONT_SIZE,
)
from .dmr import async_play_media, async_stop
from .image_generator import generate_notification_image
from .views import register_media, get_media_url

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the notify entity from a config entry."""
    async_add_entities([SamsungTvNotifyEntity(hass, entry)])


class SamsungTvNotifyEntity(NotifyEntity):
    """Samsung TV Notify Entity."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:television-ambient-light"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the notify entity."""
        self.hass = hass
        self.entry = entry
        self._host = entry.data[CONF_HOST]
        self._port = entry.data.get(CONF_PORT, DEFAULT_PORT)
        self._default_duration = entry.options.get(
            CONF_DURATION, entry.data.get(CONF_DURATION, DEFAULT_DURATION)
        )
        self._default_font_size = entry.options.get(
            CONF_FONT_SIZE, entry.data.get(CONF_FONT_SIZE, DEFAULT_FONT_SIZE)
        )
        self._attr_name = "Notification"
        self._attr_unique_id = f"{self._host}_notify"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, self._host)},
            "name": entry.data.get(CONF_NAME, "Samsung TV"),
            "manufacturer": "Samsung Electronics",
            "model": "Smart TV (Tizen / DLNA)",
        }

    async def async_send_message(
        self,
        message: str,
        title: Optional[str] = None,
        data: Optional[dict[str, Any]] = None,
    ) -> None:
        """Send a notification to the Samsung TV."""
        data = data or {}
        image_url = data.get("image_url")
        video_url = data.get("video_url")
        duration = data.get("duration", self._default_duration)
        style = data.get("style", "dark")
        font_size = data.get("font_size", self._default_font_size)

        session = async_get_clientsession(self.hass)

        # 1. Video notification (camera clip or doorbell stream)
        if video_url:
            _LOGGER.info("Playing video notification on Samsung TV (%s): %s", self._host, video_url)
            await async_play_media(
                session=session,
                host=self._host,
                port=self._port,
                media_url=video_url,
                media_type="video",
                title=title or "Vidéo de notification",
            )
            return

        # 2. Image notification (composite with snapshot or custom text card)
        image_bytes = None
        if image_url:
            try:
                async with session.get(image_url, timeout=5) as resp:
                    if resp.status == 200:
                        image_bytes = await resp.read()
            except Exception as err:
                _LOGGER.warning("Could not download image from %s: %s", image_url, err)

        jpeg_data = generate_notification_image(
            message=message,
            title=title,
            image_data=image_bytes,
            style=style,
            font_size=font_size,
        )

        token = register_media(jpeg_data, content_type="image/jpeg", ttl_seconds=duration + 30)
        target_url = get_media_url(self.hass, token)

        _LOGGER.info("Casting notification to Samsung TV (%s): %s", self._host, target_url)
        await async_play_media(
            session=session,
            host=self._host,
            port=self._port,
            media_url=target_url,
            media_type="image",
            title=title or "Notification",
        )
