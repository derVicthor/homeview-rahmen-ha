"""Was der Rahmen gerade zeigt, als Bild."""
from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .entity import HomeViewEntity


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([HomeViewView(hass, entry.runtime_data)])


class HomeViewView(HomeViewEntity, ImageEntity):
    """Ein kleines Bild der aktuellen Anzeige. Es erneuert sich mit jeder Abfrage, solange der Bildschirm an ist."""

    _attr_translation_key = "view"
    _attr_icon = "mdi:image-frame"
    _attr_content_type = "image/jpeg"

    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        HomeViewEntity.__init__(self, coordinator, "view")
        ImageEntity.__init__(self, hass)
        self._attr_image_last_updated = coordinator.view_updated

    @property
    def available(self) -> bool:
        # Erst da, wenn der Rahmen das erste Bild geliefert hat. Bei ausgeschaltetem Bildschirm bleibt das letzte stehen.
        return super().available and self.coordinator.view_image is not None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._attr_image_last_updated = self.coordinator.view_updated
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        return self.coordinator.view_image
