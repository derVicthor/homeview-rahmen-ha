"""Wann die Nachtruhe beginnt und endet."""
from __future__ import annotations

import datetime

from homeassistant.components.time import TimeEntity, TimeEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .api import HomeViewError
from .entity import HomeViewEntity


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewNightTime(entry.runtime_data, "night_from"), HomeViewNightTime(entry.runtime_data, "night_to")])


class HomeViewNightTime(HomeViewEntity, TimeEntity):
    """Auf die Minute genau. Hat der Rahmen Zeiten je Wochentag, meldet er keine gemeinsamen Zeiten: dann nicht verfügbar."""

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self.entity_description = TimeEntityDescription(key=key, translation_key=key, icon="mdi:weather-night")

    @property
    def available(self) -> bool:
        return super().available and (self.coordinator.data or {}).get(self._key) is not None

    @property
    def native_value(self) -> datetime.time | None:
        minutes = (self.coordinator.data or {}).get(self._key)
        if not isinstance(minutes, int) or not 0 <= minutes < 1440:
            return None
        return datetime.time(minutes // 60, minutes % 60)

    async def async_set_value(self, value: datetime.time) -> None:
        minutes = value.hour * 60 + value.minute
        try:
            if self._key == "night_from":
                await self.coordinator.api.set_night(start=minutes)
            else:
                await self.coordinator.api.set_night(end=minutes)
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
        await self.coordinator.async_request_refresh()
