"""Nächstes Foto zeigen."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .api import HomeViewError
from .entity import HomeViewEntity


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewNextPhoto(entry.runtime_data)])


class HomeViewNextPhoto(HomeViewEntity, ButtonEntity):
    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "next_photo")
        self.entity_description = ButtonEntityDescription(key="next_photo", translation_key="next_photo", icon="mdi:image-frame")

    async def async_press(self) -> None:
        try:
            await self.coordinator.api.next_photo()
        except HomeViewError as err:
            raise HomeAssistantError(f"Der Rahmen hat nicht geantwortet: {err}") from err
