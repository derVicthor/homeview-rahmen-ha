"""Zahlen und Texte vom Rahmen."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HomeViewConfigEntry
from .entity import HomeViewEntity


@dataclass(frozen=True, kw_only=True)
class HomeViewSensorDescription(SensorEntityDescription):
    value_key: str


SENSORS: tuple[HomeViewSensorDescription, ...] = (
    HomeViewSensorDescription(
        key="version", translation_key="version", value_key="v", entity_category=EntityCategory.DIAGNOSTIC
    ),
    HomeViewSensorDescription(
        key="battery",
        translation_key="battery",
        value_key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    HomeViewSensorDescription(
        key="photos", translation_key="photos", value_key="photos", state_class=SensorStateClass.MEASUREMENT, icon="mdi:image-multiple"
    ),
    HomeViewSensorDescription(
        key="store_mb",
        translation_key="store_mb",
        value_key="store_mb",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HomeViewSensorDescription(
        key="videos_mb",
        translation_key="videos_mb",
        value_key="videos_mb",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HomeViewSensorDescription(
        key="free_mb",
        translation_key="free_mb",
        value_key="free_mb",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    HomeViewSensorDescription(
        key="uptime",
        translation_key="uptime",
        value_key="up",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: HomeViewConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    # Ein Rahmen am Netzteil hat keinen Akku: den Eintrag gibt es nur, wenn der Rahmen einen meldet.
    async_add_entities(
        HomeViewSensor(coordinator, d) for d in SENSORS if d.value_key in (coordinator.data or {})
    )


class HomeViewSensor(HomeViewEntity, SensorEntity):
    entity_description: HomeViewSensorDescription

    def __init__(self, coordinator, description: HomeViewSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return (self.coordinator.data or {}).get(self.entity_description.value_key)
