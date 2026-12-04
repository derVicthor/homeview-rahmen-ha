"""Bildschirm ein und aus."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .api import HomeViewError
from .entity import HomeViewEntity


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewScreenSwitch(entry.runtime_data)])


class HomeViewScreenSwitch(HomeViewEntity, SwitchEntity):
    """Aus heißt: der Bildschirm bleibt dunkel (die Ein-Taste am Rahmen weckt ihn jederzeit)."""

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "screen")
        self.entity_description = SwitchEntityDescription(key="screen", translation_key="screen", icon="mdi:image-frame")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        return bool(data["screen"]) if "screen" in data else None

    async def _set(self, on: bool) -> None:
        try:
            await self.coordinator.api.set_screen(on)
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
