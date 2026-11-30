"""Config flow for Samsung TV Notification integration."""

import logging
from typing import Any, Dict, Optional
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DOMAIN,
    DEFAULT_PORT,
    DEFAULT_DURATION,
    DEFAULT_FONT_SIZE,
    CONF_HOST,
    CONF_PORT,
    CONF_NAME,
    CONF_DURATION,
    CONF_FONT_SIZE,
)
from .dmr import async_check_device

_LOGGER = logging.getLogger(__name__)


class SamsungTvNotificationConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Samsung TV Notification."""

    VERSION = 1

    async def async_step_user(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: Dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input.get(CONF_PORT, DEFAULT_PORT)
            name = user_input.get(CONF_NAME, "Samsung Smart TV")
            duration = user_input.get(CONF_DURATION, DEFAULT_DURATION)
            font_size = user_input.get(CONF_FONT_SIZE, DEFAULT_FONT_SIZE)

            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            is_valid = await async_check_device(session, host, port)

            if not is_valid:
                _LOGGER.warning("Could not verify Samsung TV at %s:%s (device may be in standby)", host, port)

            return self.async_create_entry(
                title=name,
                data={
                    CONF_HOST: host,
                    CONF_PORT: port,
                    CONF_NAME: name,
                    CONF_DURATION: duration,
                    CONF_FONT_SIZE: font_size,
                },
            )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default="192.168.0.116"): str,
                vol.Optional(CONF_NAME, default="Samsung TV"): str,
                vol.Optional(CONF_FONT_SIZE, default=DEFAULT_FONT_SIZE): vol.All(
                    vol.Coerce(int), vol.Range(min=24, max=120)
                ),
                vol.Optional(CONF_DURATION, default=DEFAULT_DURATION): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=120)
                ),
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Get the options flow for this handler."""
        return SamsungTvNotificationOptionsFlow(config_entry)


class SamsungTvNotificationOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Samsung TV Notification."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> config_entries.ConfigFlowResult:
        """Manage options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_font_size = self.config_entry.options.get(
            CONF_FONT_SIZE,
            self.config_entry.data.get(CONF_FONT_SIZE, DEFAULT_FONT_SIZE),
        )
        current_duration = self.config_entry.options.get(
            CONF_DURATION,
            self.config_entry.data.get(CONF_DURATION, DEFAULT_DURATION),
        )

        data_schema = vol.Schema(
            {
                vol.Optional(CONF_FONT_SIZE, default=current_font_size): vol.All(
                    vol.Coerce(int), vol.Range(min=24, max=120)
                ),
                vol.Optional(CONF_DURATION, default=current_duration): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=120)
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=data_schema)
