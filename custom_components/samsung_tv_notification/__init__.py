"""Samsung TV Notification integration for Home Assistant."""

import logging
from typing import Any
import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DOMAIN,
    DEFAULT_PORT,
    DEFAULT_DURATION,
    DEFAULT_STYLE,
    DEFAULT_FONT_SIZE,
    CONF_HOST,
    CONF_PORT,
    CONF_FONT_SIZE,
    ATTR_HOST,
    ATTR_MESSAGE,
    ATTR_TITLE,
    ATTR_IMAGE_URL,
    ATTR_VIDEO_URL,
    ATTR_DURATION,
    ATTR_STYLE,
    ATTR_FONT_SIZE,
    SERVICE_SEND_NOTIFICATION,
    SERVICE_CLEAR_NOTIFICATION,
)
from .dmr import async_play_media, async_stop
from .image_generator import generate_notification_image
from .views import SamsungTvNotificationMediaView, register_media, get_media_url

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["notify"]

SEND_NOTIFICATION_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MESSAGE): cv.string,
        vol.Optional(ATTR_HOST): cv.string,
        vol.Optional(ATTR_TITLE): cv.string,
        vol.Optional(ATTR_IMAGE_URL): cv.string,
        vol.Optional(ATTR_VIDEO_URL): cv.string,
        vol.Optional(ATTR_DURATION, default=DEFAULT_DURATION): cv.positive_int,
        vol.Optional(ATTR_STYLE, default=DEFAULT_STYLE): cv.string,
        vol.Optional(ATTR_FONT_SIZE): cv.positive_int,
    }
)

CLEAR_NOTIFICATION_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_HOST): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up the Samsung TV Notification component."""
    # Register HTTP view to serve media without authentication to the TV
    hass.http.register_view(SamsungTvNotificationMediaView)

    async def handle_send_notification(call: ServiceCall) -> None:
        """Handle service call to send a notification."""
        message = call.data[ATTR_MESSAGE]
        title = call.data.get(ATTR_TITLE)
        image_url = call.data.get(ATTR_IMAGE_URL)
        video_url = call.data.get(ATTR_VIDEO_URL)
        duration = call.data.get(ATTR_DURATION, DEFAULT_DURATION)
        style = call.data.get(ATTR_STYLE, DEFAULT_STYLE)

        target_host = call.data.get(ATTR_HOST)
        target_port = DEFAULT_PORT
        font_size = call.data.get(ATTR_FONT_SIZE)

        entries = hass.config_entries.async_entries(DOMAIN)
        if entries:
            entry = entries[0]
            if not target_host:
                target_host = entry.data.get(CONF_HOST)
                target_port = entry.data.get(CONF_PORT, DEFAULT_PORT)
            if font_size is None:
                font_size = entry.options.get(
                    CONF_FONT_SIZE, entry.data.get(CONF_FONT_SIZE, DEFAULT_FONT_SIZE)
                )

        if font_size is None:
            font_size = DEFAULT_FONT_SIZE

        if not target_host:
            _LOGGER.error("No Samsung TV host specified and no device configured in Samsung TV Notification")
            return

        session = async_get_clientsession(hass)

        # Video notification
        if video_url:
            _LOGGER.info("Streaming video notification to %s: %s", target_host, video_url)
            await async_play_media(
                session=session,
                host=target_host,
                port=target_port,
                media_url=video_url,
                media_type="video",
                title=title or "Vidéo de notification",
            )
            return

        # Image notification
        image_bytes = None
        if image_url:
            try:
                async with session.get(image_url, timeout=5) as resp:
                    if resp.status == 200:
                        image_bytes = await resp.read()
            except Exception as err:
                _LOGGER.warning("Could not download notification image from %s: %s", image_url, err)

        jpeg_data = generate_notification_image(
            message=message,
            title=title,
            image_data=image_bytes,
            style=style,
            font_size=font_size,
        )

        token = register_media(jpeg_data, content_type="image/jpeg", ttl_seconds=duration + 30)
        media_url = get_media_url(hass, token)

        _LOGGER.info("Sending notification image to %s: %s (font_size=%s)", target_host, media_url, font_size)
        await async_play_media(
            session=session,
            host=target_host,
            port=target_port,
            media_url=media_url,
            media_type="image",
            title=title or "Notification",
        )

    async def handle_clear_notification(call: ServiceCall) -> None:
        """Handle service call to stop current notification."""
        target_host = call.data.get(ATTR_HOST)
        target_port = DEFAULT_PORT

        if not target_host:
            entries = hass.config_entries.async_entries(DOMAIN)
            if entries:
                target_host = entries[0].data.get(CONF_HOST)
                target_port = entries[0].data.get(CONF_PORT, DEFAULT_PORT)

        if target_host:
            session = async_get_clientsession(hass)
            await async_stop(session, target_host, target_port)

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_NOTIFICATION,
        handle_send_notification,
        schema=SEND_NOTIFICATION_SCHEMA,
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_CLEAR_NOTIFICATION,
        handle_clear_notification,
        schema=CLEAR_NOTIFICATION_SCHEMA,
    )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Samsung TV Notification from a config entry."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
