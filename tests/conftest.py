"""Gemeinsames für die Tests: ein nachgebauter Rahmen (Adresse 192.0.2.10 ist eine Beispieladresse)."""
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.homeview_rahmen.const import CONF_CODE, DOMAIN

JPEG_1 = b"\xff\xd8\xff\xe0frame-one"
JPEG_2 = b"\xff\xd8\xff\xe0frame-two"
HOST, PORT, CODE, UID = "192.0.2.10", 8767, "ABCD-EFGH-JKLM-NPQR", "0a1b2c3d"
BASE = f"http://{HOST}:{PORT}"

STATUS = {
    "v": "9.9",
    "uid": UID,
    "screen": True,
    "brightness": 60,
    "up": 3600,
    "sync": 12,
    "view": True,
    "photos": 420,
    "errs": 0,
    "down": 0,
    "store_mb": 900,
    "videos_mb": 300,
    "free_mb": 12000,
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def entry(hass):
    e = MockConfigEntry(
        domain=DOMAIN,
        unique_id=UID,
        title="Wohnzimmer",
        data={"host": HOST, "port": PORT, CONF_CODE: CODE},
    )
    e.add_to_hass(hass)
    return e


def mock_frame(aioclient_mock, status=None, view=JPEG_1):
    """Der Rahmen antwortet, wie die App es tut."""
    aioclient_mock.get(f"{BASE}/info", json={"app": "homeview-rahmen", "uid": UID, "v": "9.9"})
    aioclient_mock.get(f"{BASE}/status", json=status if status is not None else STATUS)
    aioclient_mock.post(f"{BASE}/cmd", json={"ok": True})
    if view is None:  # Bildschirm aus oder noch nicht gezeichnet
        aioclient_mock.get(f"{BASE}/view.jpg", status=503, json={"error": "Der Bildschirm ist aus oder noch nicht bereit"})
    elif isinstance(view, Exception):  # das Bild kommt nicht an, der Rest schon
        aioclient_mock.get(f"{BASE}/view.jpg", exc=view)
    else:
        aioclient_mock.get(f"{BASE}/view.jpg", content=view)
