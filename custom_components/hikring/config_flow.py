"""Setting up a door station: one login checks the host, the user and the password"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import hikring
import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME

from .const import DOMAIN
from .watcher import door_station

TITLE = "Door station"

USER_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_HOST): str,
        probatio.Required(CONF_USERNAME, default="admin"): str,
        probatio.Required(CONF_PASSWORD): str,
    }
)

REAUTH_SCHEMA = probatio.Schema({probatio.Required(CONF_PASSWORD): str})


class HikringConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            serial = await self._check_login(user_input, errors)
            if serial is not None:
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured(updates={CONF_HOST: user_input[CONF_HOST]})
                return self.async_create_entry(title=TITLE, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            serial = await self._check_login({**entry.data, **user_input}, errors)
            if serial is not None:
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(entry, data_updates=user_input)

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"host": entry.data[CONF_HOST]},
        )

    async def _check_login(self, data: Mapping[str, Any], errors: dict[str, str]) -> str | None:
        """The serial number, or `None` with the reason in `errors`"""
        try:
            station = door_station(self.hass, dict(data))
            return await self.hass.async_add_executor_job(station.check_login)
        except hikring.LoginError:
            errors["base"] = "invalid_auth"
        except ConnectionError:
            errors["base"] = "cannot_connect"
        return None
