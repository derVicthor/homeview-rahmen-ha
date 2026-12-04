"""Ja/Nein-Zustände des Rahmens."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .entity import HomeViewEntity

PHOTO_SERVER = BinarySensorEntityDescription(
    key="photo_server",
    translation_key="photo_server",
    device_class=BinarySensorDeviceClass.CONNECTIVITY,
    entity_category=EntityCategory.DIAGNOSTIC,
)
CHARGING = BinarySensorEntityDescription(
    key="charging", translation_key="charging", device_class=BinarySensorDeviceClass.BATTERY_CHARGING
)


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    entities = [HomeViewBinarySensor(coordinator, PHOTO_SERVER)]
    if "charging" in (coordinator.data or {}):
        entities.append(HomeViewBinarySensor(coordinator, CHARGING))
    async_add_entities(entities)


class HomeViewBinarySensor(HomeViewEntity, BinarySensorEntity):
    def __init__(self, coordinator, description: BinarySensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data or {}
        if self.entity_description.key == "charging":
            return bool(data.get("charging"))
        # "down" ist 1, wenn der Fotoserver nicht antwortet; ohne Angabe gehen wir von „erreichbar" aus.
        return not bool(data.get("down", 0))
