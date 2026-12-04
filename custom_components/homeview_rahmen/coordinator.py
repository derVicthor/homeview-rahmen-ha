"""Holt den Zustand eines Rahmens regelmäßig ab."""
from __future__ import annotations

from datetime import timedelta
import hashlib
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HomeViewApi, HomeViewAuthError, HomeViewBlockedError, HomeViewError
from .const import DOMAIN, SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)


class HomeViewCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Ein Rahmen, ein Koordinator."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: HomeViewApi) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} {entry.title}", update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS)
        )
        self.api = api
        self.view_image: bytes | None = None  # das letzte Bild, das der Rahmen geliefert hat
        self.view_updated = None  # wann es sich zuletzt geändert hat
        self._view_hash = ""

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.api.status()
            await self._async_update_view(data)
            return data
        except HomeViewAuthError as err:
            raise ConfigEntryAuthFailed from err
        except HomeViewBlockedError as err:
            raise UpdateFailed("Der Rahmen wartet kurz, weil zu oft ein falscher Code kam") from err
        except HomeViewError as err:
            # Ein verschenkter Rahmen ist oft einfach aus oder weg: das ist normal, kein Fehler im Protokoll.
            raise UpdateFailed(f"Rahmen nicht erreichbar: {err}") from err

    async def _async_update_view(self, data: dict[str, Any]) -> None:
        """Holt das Bild mit ab, wenn der Rahmen es kann und der Bildschirm an ist. Ein Fehler hier stört den Rest nicht."""
        if not data.get("view") or not data.get("screen"):
            return
        try:
            image = await self.api.view()
        except (HomeViewAuthError, HomeViewBlockedError):
            raise
        except HomeViewError as err:
            _LOGGER.debug("Bild vom Rahmen nicht geholt: %s", err)
            return
        if image is None:
            return
        digest = hashlib.sha1(image, usedforsecurity=False).hexdigest()
        if digest != self._view_hash:
            self._view_hash = digest
            self.view_image = image
            self.view_updated = dt_util.utcnow()
