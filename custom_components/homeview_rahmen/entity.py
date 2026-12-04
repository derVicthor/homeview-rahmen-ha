"""Gemeinsame Basis aller Einträge eines Rahmens."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HomeViewCoordinator


class HomeViewEntity(CoordinatorEntity[HomeViewCoordinator]):
    """Ein Eintrag (Sensor, Schalter, …) eines Rahmens."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HomeViewCoordinator, key: str) -> None:
        super().__init__(coordinator)
        uid = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{uid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            name=coordinator.config_entry.title,
            manufacturer="HomeView",
            model="Bilderrahmen",
            sw_version=coordinator.data.get("v") if coordinator.data else None,
        )
