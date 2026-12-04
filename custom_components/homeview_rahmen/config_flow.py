"""Rahmen hinzufügen: automatisch gefunden oder von Hand."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import HomeViewApi, HomeViewAuthError, HomeViewBlockedError, HomeViewError
from .const import CONF_CODE, DEFAULT_PORT, DOMAIN

DEFAULT_NAME = "HomeView Rahmen"


class HomeViewConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._port: int = DEFAULT_PORT

    async def _check(self, host: str, port: int, code: str) -> tuple[str, dict[str, str]]:
        """Fragt den Rahmen: wer bist du, und stimmt der Code? Gibt (Kennung, Fehler) zurück."""
        api = HomeViewApi(async_get_clientsession(self.hass), host, port, code)
        try:
            info = await api.info()
            uid = str(info.get("uid", ""))
            if info.get("app") != "homeview-rahmen" or not uid:
                return "", {"base": "not_homeview"}
            await api.status()  # prüft den Code
        except HomeViewAuthError:
            return "", {CONF_CODE: "invalid_auth"}
        except HomeViewBlockedError:
            return "", {"base": "blocked"}
        except HomeViewError:
            return "", {"base": "cannot_connect"}
        return uid, {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host, port = user_input[CONF_HOST].strip(), user_input[CONF_PORT]
            uid, errors = await self._check(host, port, user_input[CONF_CODE])
            if not errors:
                await self.async_set_unique_id(uid)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host, CONF_PORT: port, CONF_CODE: user_input[CONF_CODE]})
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                    data={CONF_HOST: host, CONF_PORT: port, CONF_CODE: user_input[CONF_CODE]},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=(user_input or {}).get(CONF_NAME, DEFAULT_NAME)): str,
                    vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str,
                    vol.Required(CONF_PORT, default=(user_input or {}).get(CONF_PORT, DEFAULT_PORT)): int,
                    vol.Required(CONF_CODE, default=""): str,
                }
            ),
            errors=errors,
        )

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        uid = discovery_info.properties.get("uid")
        if not uid:
            return self.async_abort(reason="not_homeview")
        await self.async_set_unique_id(uid)
        # Ein bekannter Rahmen mit neuer Adresse (zum Beispiel nach einem Router-Wechsel) wird einfach nachgeführt.
        self._abort_if_unique_id_configured(updates={CONF_HOST: discovery_info.host, CONF_PORT: discovery_info.port})
        self._host, self._port = discovery_info.host, discovery_info.port
        self.context["title_placeholders"] = {"name": f"{DEFAULT_NAME} ({uid})"}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None and self._host:
            uid, errors = await self._check(self._host, self._port, user_input[CONF_CODE])
            if not errors:
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                    data={CONF_HOST: self._host, CONF_PORT: self._port, CONF_CODE: user_input[CONF_CODE]},
                )
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default=(user_input or {}).get(CONF_NAME, DEFAULT_NAME)): str, vol.Required(CONF_CODE, default=""): str}
            ),
            errors=errors,
            description_placeholders={"name": self.context.get("title_placeholders", {}).get("name", DEFAULT_NAME)},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Der Code wurde am Rahmen erneuert: neuen Code eintragen."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            _, errors = await self._check(entry.data[CONF_HOST], entry.data[CONF_PORT], user_input[CONF_CODE])
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_CODE: user_input[CONF_CODE]})
        return self.async_show_form(step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_CODE): str}), errors=errors)
