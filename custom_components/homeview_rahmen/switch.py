"""Bildschirm ein und aus, Diashow laufen lassen oder anhalten."""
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
    async_add_entities([HomeViewScreenSwitch(entry.runtime_data), HomeViewSlideshowSwitch(entry.runtime_data)])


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


class HomeViewSlideshowSwitch(HomeViewEntity, SwitchEntity):
    """Aus heißt: das Foto bleibt stehen. Die Pause endet nach 60 Minuten von selbst (anders lang mit dem Dienst „Diashow anhalten“)."""

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "slideshow")
        self.entity_description = SwitchEntityDescription(key="slideshow", translation_key="slideshow", icon="mdi:image-frame")

    @property
    def available(self) -> bool:
        # Eine ältere App kennt die Pause nicht: dann nicht verfügbar, statt falsch zu zeigen
        return super().available and "paused" in (self.coordinator.data or {})

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        return not data["paused"] if "paused" in data else None

    async def _set(self, running: bool) -> None:
        try:
            await self.coordinator.api.set_pause(not running)
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
