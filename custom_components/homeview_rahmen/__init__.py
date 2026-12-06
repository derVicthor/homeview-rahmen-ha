"""HomeView Rahmen: der Bilderrahmen im eigenen Smart Home."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service import async_extract_config_entry_ids
from homeassistant.helpers.typing import ConfigType

from .api import HomeViewApi, HomeViewError
from .const import (
    ATTR_DURATION,
    ATTR_LINE,
    ATTR_MESSAGE,
    ATTR_SENDER,
    ATTR_SOUND,
    CONF_CODE,
    DOMAIN,
    SERVICE_PAUSE_SLIDESHOW,
    SERVICE_SEND_MESSAGE,
)
from .coordinator import HomeViewCoordinator

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.SELECT,
    Platform.TIME,
]

type HomeViewConfigEntry = ConfigEntry[HomeViewCoordinator]

# Ohne Ziel geht die Nachricht an alle eingerichteten Rahmen; mit Ziel (Gerät, Bereich, …) nur an die gewählten.
SEND_MESSAGE_SCHEMA = vol.Schema(
    {
        **cv.TARGET_SERVICE_FIELDS,
        vol.Required(ATTR_MESSAGE): vol.All(cv.string, vol.Length(min=1, max=280)),
        vol.Optional(ATTR_SENDER, default=""): vol.All(cv.string, vol.Length(max=40)),
        vol.Optional(ATTR_LINE, default=""): vol.All(cv.string, vol.Length(max=80)),
        vol.Optional(ATTR_SOUND, default=True): cv.boolean,
        vol.Optional(ATTR_DURATION, default=120): vol.All(vol.Coerce(int), vol.Range(min=1, max=720)),
    }
)

PAUSE_SCHEMA = vol.Schema(
    {
        **cv.TARGET_SERVICE_FIELDS,
        vol.Optional(ATTR_DURATION, default=60): vol.All(vol.Coerce(int), vol.Range(min=1, max=720)),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Die Dienste „Nachricht senden“ und „Diashow anhalten“ gehören zur Erweiterung, nicht zu einem einzelnen Rahmen."""

    async def chosen_entries(call: ServiceCall) -> list[HomeViewConfigEntry]:
        entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
        if any(k in call.data for k in ("device_id", "entity_id", "area_id", "label_id", "floor_id")):
            wanted = await async_extract_config_entry_ids(call)
            entries = [e for e in entries if e.entry_id in wanted]
        if not entries:
            raise ServiceValidationError("Es ist kein passender HomeView-Rahmen eingerichtet.")
        return entries

    async def pause_slideshow(call: ServiceCall) -> None:
        failed: list[str] = []
        for entry in await chosen_entries(call):
            try:
                await entry.runtime_data.api.set_pause(True, call.data[ATTR_DURATION])
                await entry.runtime_data.async_request_refresh()
            except HomeViewError as err:
                failed.append(f"{entry.title}: {err}")
        if failed:
            raise HomeAssistantError("Diashow nicht angehalten bei " + "; ".join(failed))

    async def send_message(call: ServiceCall) -> None:
        entries = await chosen_entries(call)
        failed: list[str] = []
        for entry in entries:
            try:
                await entry.runtime_data.api.send_message(
                    call.data[ATTR_MESSAGE],
                    call.data[ATTR_SENDER],
                    call.data[ATTR_LINE],
                    call.data[ATTR_SOUND],
                    call.data[ATTR_DURATION],
                )
            except HomeViewError as err:
                failed.append(f"{entry.title}: {err}")
        if failed:
            raise HomeAssistantError("Nachricht nicht angekommen bei " + "; ".join(failed))

    hass.services.async_register(DOMAIN, SERVICE_SEND_MESSAGE, send_message, schema=SEND_MESSAGE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_PAUSE_SLIDESHOW, pause_slideshow, schema=PAUSE_SCHEMA)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry) -> bool:
    api = HomeViewApi(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_CODE])
    coordinator = HomeViewCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HomeViewConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
