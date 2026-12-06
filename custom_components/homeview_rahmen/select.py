"""Nachtruhe: keine, gedimmt oder Bildschirm aus."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .api import HomeViewError
from .entity import HomeViewEntity

NIGHT_MODES = ["none", "dim", "off"]


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewNightMode(entry.runtime_data)])


class HomeViewNightMode(HomeViewEntity, SelectEntity):
    """„Keine“: der Rahmen bleibt nachts hell. „Gedimmt“: das Foto ist nur schwach zu sehen. „Bildschirm aus“: alles dunkel."""

    _attr_options = NIGHT_MODES

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "night")
        self.entity_description = SelectEntityDescription(key="night", translation_key="night", icon="mdi:weather-night")

    @property
    def available(self) -> bool:
        # Eine ältere App kennt die Nachtruhe nicht: dann nicht verfügbar
        return super().available and (self.coordinator.data or {}).get("night") in NIGHT_MODES

    @property
    def current_option(self) -> str | None:
        value = (self.coordinator.data or {}).get("night")
        return value if value in NIGHT_MODES else None

    async def async_select_option(self, option: str) -> None:
        try:
            await self.coordinator.api.set_night(mode=option)
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
        await self.coordinator.async_request_refresh()
