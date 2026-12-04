"""Helligkeit des Bildschirms."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .api import HomeViewError
from .entity import HomeViewEntity


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewBrightness(entry.runtime_data)])


class HomeViewBrightness(HomeViewEntity, NumberEntity):
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "brightness")
        self.entity_description = NumberEntityDescription(key="brightness", translation_key="brightness", icon="mdi:brightness-6")

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data or {}).get("brightness")

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.coordinator.api.set_brightness(int(value))
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
        await self.coordinator.async_request_refresh()
