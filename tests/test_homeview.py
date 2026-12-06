"""Prüft: Rahmen hinzufügen, Einträge, Bedienung und der Dienst „Nachricht senden“."""
import json

import aiohttp
import pytest
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.config_entries import ConfigEntryState, SOURCE_USER, SOURCE_ZEROCONF
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from datetime import timedelta
from homeassistant.util import dt as dt_util
import voluptuous as vol
from homeassistant.components.image import async_get_image

from custom_components.homeview_rahmen.const import CONF_CODE, DOMAIN

from .conftest import BASE, CODE, HOST, JPEG_1, JPEG_2, PORT, STATUS, UID, mock_frame


def posts(aioclient_mock):
    return [json.loads(c[2]) if isinstance(c[2], str) else c[2] for c in aioclient_mock.mock_calls if c[0] == "POST"]


# ---------- Rahmen hinzufügen ----------

async def test_user_flow_creates_entry(hass: HomeAssistant, aioclient_mock):
    mock_frame(aioclient_mock)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert r["type"] is FlowResultType.FORM
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {"name": "Küche", "host": HOST, "port": PORT, CONF_CODE: CODE}
    )
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["title"] == "Küche"
    assert r["data"] == {"host": HOST, "port": PORT, CONF_CODE: CODE}
    assert r["result"].unique_id == UID


@pytest.mark.parametrize(
    ("status", "exc", "error"),
    [(401, None, "invalid_auth"), (429, None, "blocked"), (None, aiohttp.ClientError(), "cannot_connect")],
)
async def test_user_flow_errors(hass: HomeAssistant, aioclient_mock, status, exc, error):
    aioclient_mock.get(f"{BASE}/info", json={"app": "homeview-rahmen", "uid": UID})
    if exc:
        aioclient_mock.get(f"{BASE}/status", exc=exc)
    else:
        aioclient_mock.get(f"{BASE}/status", status=status, json={"error": "x"})
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], {"name": "x", "host": HOST, "port": PORT, CONF_CODE: CODE}
    )
    assert r["type"] is FlowResultType.FORM
    assert list(r["errors"].values()) == [error]


async def test_user_flow_not_a_homeview_frame(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(f"{BASE}/info", json={"app": "etwas-anderes", "uid": "x"})
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "x", "host": HOST, "port": PORT, CONF_CODE: CODE})
    assert r["errors"] == {"base": "not_homeview"}


def _zc(host=HOST, uid=UID):
    return ZeroconfServiceInfo(
        ip_address=__import__("ipaddress").ip_address(host), ip_addresses=[__import__("ipaddress").ip_address(host)],
        hostname="homeview.local.", name="HomeView-0a1b2c3d._homeview._tcp.local.", port=PORT,
        properties={"uid": uid, "v": "9.9"}, type="_homeview._tcp.local.",
    )


async def test_zeroconf_found_then_code(hass: HomeAssistant, aioclient_mock):
    mock_frame(aioclient_mock)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zc())
    assert r["type"] is FlowResultType.FORM and r["step_id"] == "confirm"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "Flur", CONF_CODE: CODE})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["data"]["host"] == HOST and r["title"] == "Flur"


async def test_zeroconf_without_uid_is_ignored(hass: HomeAssistant):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zc(uid=""))
    assert r["type"] is FlowResultType.ABORT and r["reason"] == "not_homeview"


async def test_known_frame_with_new_address_is_followed(hass: HomeAssistant, aioclient_mock, entry):
    mock_frame(aioclient_mock)
    new = "192.0.2.77"
    aioclient_mock.get(f"http://{new}:{PORT}/status", json=STATUS)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zc(host=new))
    assert r["type"] is FlowResultType.ABORT and r["reason"] == "already_configured"
    assert entry.data["host"] == new


# ---------- Einträge ----------

async def setup(hass, entry, aioclient_mock, status=None):
    mock_frame(aioclient_mock, status)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED


def state_of(hass, platform, key):
    reg = er.async_get(hass)
    ent = reg.async_get_entity_id(platform, DOMAIN, f"{UID}_{key}")
    assert ent, f"{platform}.{key} fehlt"
    return hass.states.get(ent)


async def test_entities_show_the_frame(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    assert state_of(hass, "sensor", "photos").state == "420"
    assert state_of(hass, "sensor", "version").state == "9.9"
    assert state_of(hass, "sensor", "free_mb").state == "12000"
    assert state_of(hass, "switch", "screen").state == "on"
    assert state_of(hass, "number", "brightness").state == "60"
    assert state_of(hass, "binary_sensor", "photo_server").state == "on"
    # Netzteil-Rahmen: kein Akku, also auch keine Akku-Einträge
    reg = er.async_get(hass)
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{UID}_battery") is None
    assert reg.async_get_entity_id("binary_sensor", DOMAIN, f"{UID}_charging") is None
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, UID)})
    assert dev.name == "Wohnzimmer" and dev.sw_version == "9.9"


async def test_battery_entities_appear_when_frame_reports_one(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, battery=80, charging=True))
    assert state_of(hass, "sensor", "battery").state == "80"
    assert state_of(hass, "binary_sensor", "charging").state == "on"


async def test_photo_server_down_is_shown(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, down=1))
    assert state_of(hass, "binary_sensor", "photo_server").state == "off"


# ---------- Bedienung ----------

async def test_screen_switch_sends_commands(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    ent = state_of(hass, "switch", "screen").entity_id
    await hass.services.async_call("switch", "turn_off", {"entity_id": ent}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": ent}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "screen", "on": False}, {"cmd": "screen", "on": True}]


async def test_brightness_and_next_photo(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    await hass.services.async_call("number", "set_value", {"entity_id": state_of(hass, "number", "brightness").entity_id, "value": 35}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": state_of(hass, "button", "next_photo").entity_id}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "brightness", "percent": 35}, {"cmd": "next"}]


async def test_command_error_is_reported_plainly(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE}/status", json=STATUS)
    aioclient_mock.post(f"{BASE}/cmd", status=400, json={"error": "percent muss 1 bis 100 sein"})
    with pytest.raises(HomeAssistantError, match="nicht geantwortet"):
        await hass.services.async_call("button", "press", {"entity_id": state_of(hass, "button", "next_photo").entity_id}, blocking=True)


# ---------- Nachricht senden ----------

async def test_send_message_to_chosen_frame(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, UID)})
    await hass.services.async_call(
        DOMAIN, "send_message",
        {"device_id": dev.id, "message": "Wir denken an dich!", "sender": "Anna", "line": "Bis Sonntag", "duration": 30},
        blocking=True,
    )
    assert posts(aioclient_mock) == [
        {"cmd": "message", "text": "Wir denken an dich!", "from": "Anna", "line": "Bis Sonntag", "sound": True, "minutes": 30}
    ]


async def test_send_message_without_target_goes_to_all_frames(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    await hass.services.async_call(DOMAIN, "send_message", {"message": "Hallo"}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "message", "text": "Hallo", "from": "", "line": "", "sound": True, "minutes": 120}]


@pytest.mark.parametrize("data", [{"message": ""}, {"message": "x" * 281}, {"message": "ok", "sender": "y" * 41}, {"message": "ok", "duration": 0}])
async def test_send_message_rejects_bad_input(hass: HomeAssistant, aioclient_mock, entry, data):
    await setup(hass, entry, aioclient_mock)
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "send_message", data, blocking=True)
    assert posts(aioclient_mock) == []


async def test_send_message_names_the_frame_that_did_not_answer(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/cmd", exc=aiohttp.ClientError("weg"))
    with pytest.raises(HomeAssistantError, match="Wohnzimmer"):
        await hass.services.async_call(DOMAIN, "send_message", {"message": "Hallo"}, blocking=True)


# ---------- Ausfall und neuer Code ----------

async def test_frame_off_makes_entities_unavailable(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE}/status", exc=aiohttp.ClientError("aus"))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=40))
    await hass.async_block_till_done()
    assert state_of(hass, "sensor", "photos").state == "unavailable"


async def test_wrong_code_starts_reauth(hass: HomeAssistant, aioclient_mock, entry):
    aioclient_mock.get(f"{BASE}/info", json={"app": "homeview-rahmen", "uid": UID})
    aioclient_mock.get(f"{BASE}/status", status=401, json={"error": "x"})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress())


async def test_unload(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_automatic_brightness_shows_no_value(hass: HomeAssistant, aioclient_mock, entry):
    status = {k: v for k, v in STATUS.items() if k != "brightness"}
    status["auto"] = True
    await setup(hass, entry, aioclient_mock, status)
    assert state_of(hass, "number", "brightness").state in ("unknown", "unavailable")


# ---------- Aktuelle Anzeige (Bild) ----------

def view_calls(aioclient_mock):
    return [c for c in aioclient_mock.mock_calls if c[0] == "GET" and str(c[1]).endswith("/view.jpg")]


async def refresh(hass, seconds=40):
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def test_view_shows_what_the_frame_shows(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    ent = state_of(hass, "image", "view")
    assert ent.state != "unavailable"
    img = await async_get_image(hass, ent.entity_id)
    assert img.content == JPEG_1 and img.content_type == "image/jpeg"


async def test_view_follows_the_frame(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    first = state_of(hass, "image", "view").state
    aioclient_mock.clear_requests()
    mock_frame(aioclient_mock, view=JPEG_2)
    await refresh(hass)
    ent = state_of(hass, "image", "view")
    assert ent.state != first  # neues Bild, also meldet Home Assistant eine Änderung
    assert (await async_get_image(hass, ent.entity_id)).content == JPEG_2


async def test_same_picture_is_no_change(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    first = state_of(hass, "image", "view").state
    await refresh(hass)
    assert state_of(hass, "image", "view").state == first


async def test_view_keeps_last_picture_while_screen_is_off(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    mock_frame(aioclient_mock, dict(STATUS, screen=False))
    await refresh(hass)
    assert view_calls(aioclient_mock) == []  # bei ausgeschaltetem Bildschirm wird nicht nachgefragt
    ent = state_of(hass, "image", "view")
    assert ent.state != "unavailable"
    assert (await async_get_image(hass, ent.entity_id)).content == JPEG_1


async def test_view_not_there_before_first_picture(hass: HomeAssistant, aioclient_mock, entry):
    mock_frame(aioclient_mock, view=None)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert state_of(hass, "image", "view").state == "unavailable"
    assert state_of(hass, "sensor", "photos").state == "420"  # der Rest läuft trotzdem


async def test_older_app_without_picture_is_fine(hass: HomeAssistant, aioclient_mock, entry):
    status = {k: v for k, v in STATUS.items() if k != "view"}
    await setup(hass, entry, aioclient_mock, status)
    assert view_calls(aioclient_mock) == []
    assert state_of(hass, "image", "view").state == "unavailable"
    assert state_of(hass, "sensor", "photos").state == "420"


async def test_picture_error_does_not_disturb_the_rest(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    mock_frame(aioclient_mock, view=aiohttp.ClientError("weg"))
    await refresh(hass)
    assert state_of(hass, "sensor", "photos").state == "420"
    assert state_of(hass, "switch", "screen").state == "on"
    assert state_of(hass, "image", "view").state != "unavailable"  # das letzte Bild bleibt



# ---------- Vorheriges Foto, Diashow anhalten, Raumhelligkeit ----------

async def test_previous_photo_button(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    await hass.services.async_call("button", "press", {"entity_id": state_of(hass, "button", "prev_photo").entity_id}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "prev"}]


async def test_slideshow_switch_holds_and_continues(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, paused=False))
    st = state_of(hass, "switch", "slideshow")
    assert st.state == "on"
    await hass.services.async_call("switch", "turn_off", {"entity_id": st.entity_id}, blocking=True)
    await hass.services.async_call("switch", "turn_on", {"entity_id": st.entity_id}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "pause", "on": True, "minutes": 60}, {"cmd": "pause", "on": False, "minutes": 60}]


async def test_slideshow_switch_shows_a_pause(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, paused=True))
    assert state_of(hass, "switch", "slideshow").state == "off"


async def test_older_app_has_no_slideshow_switch_value(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)  # STATUS ohne "paused"
    assert state_of(hass, "switch", "slideshow").state == "unavailable"


async def test_pause_service_with_duration(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, UID)})
    await hass.services.async_call(DOMAIN, "pause_slideshow", {"device_id": dev.id, "duration": 30}, blocking=True)
    await hass.services.async_call(DOMAIN, "pause_slideshow", {}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "pause", "on": True, "minutes": 30}, {"cmd": "pause", "on": True, "minutes": 60}]


@pytest.mark.parametrize("duration", [0, 721])
async def test_pause_service_rejects_bad_duration(hass: HomeAssistant, aioclient_mock, entry, duration):
    await setup(hass, entry, aioclient_mock)
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(DOMAIN, "pause_slideshow", {"duration": duration}, blocking=True)
    assert posts(aioclient_mock) == []


async def test_pause_service_names_the_frame_that_did_not_answer(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/cmd", exc=aiohttp.ClientError("weg"))
    with pytest.raises(HomeAssistantError, match="Wohnzimmer"):
        await hass.services.async_call(DOMAIN, "pause_slideshow", {}, blocking=True)


async def test_room_brightness_only_with_light_sensor(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    assert er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{UID}_lux") is None


async def test_room_brightness_shows_value_even_when_dark(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, lux=0.0))
    assert state_of(hass, "sensor", "lux").state == "0.0"


async def test_room_brightness_appears_after_the_app_update(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)
    assert er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{UID}_lux") is None
    aioclient_mock.clear_requests()
    mock_frame(aioclient_mock, dict(STATUS, lux=42.5))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=40))
    await hass.async_block_till_done()
    assert state_of(hass, "sensor", "lux").state == "42.5"


# ---------- Nachtruhe ----------

NIGHT = dict(STATUS, night="dim", night_from=22 * 60, night_to=7 * 60 + 30)


async def test_night_entities_show_the_frame(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, NIGHT)
    assert state_of(hass, "select", "night").state == "dim"
    assert state_of(hass, "time", "night_from").state == "22:00:00"
    assert state_of(hass, "time", "night_to").state == "07:30:00"


@pytest.mark.parametrize("mode", ["none", "dim", "off"])
async def test_night_mode_is_sent(hass: HomeAssistant, aioclient_mock, entry, mode):
    await setup(hass, entry, aioclient_mock, NIGHT)
    await hass.services.async_call("select", "select_option", {"entity_id": state_of(hass, "select", "night").entity_id, "option": mode}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "night", "mode": mode}]


async def test_night_times_are_sent_in_minutes(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, NIGHT)
    from datetime import time
    await hass.services.async_call("time", "set_value", {"entity_id": state_of(hass, "time", "night_from").entity_id, "time": time(23, 15)}, blocking=True)
    await hass.services.async_call("time", "set_value", {"entity_id": state_of(hass, "time", "night_to").entity_id, "time": time(6, 5)}, blocking=True)
    assert posts(aioclient_mock) == [{"cmd": "night", "from": 23 * 60 + 15}, {"cmd": "night", "to": 6 * 60 + 5}]


async def test_night_times_unavailable_with_hours_per_weekday(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, dict(STATUS, night="off"))  # der Rahmen meldet dann keine gemeinsamen Zeiten
    assert state_of(hass, "select", "night").state == "off"
    assert state_of(hass, "time", "night_from").state == "unavailable"
    assert state_of(hass, "time", "night_to").state == "unavailable"


async def test_older_app_has_no_night_values(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock)  # STATUS ohne Nachtruhe
    assert state_of(hass, "select", "night").state == "unavailable"
    assert state_of(hass, "time", "night_from").state == "unavailable"


async def test_night_error_is_reported_plainly(hass: HomeAssistant, aioclient_mock, entry):
    await setup(hass, entry, aioclient_mock, NIGHT)
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/cmd", exc=aiohttp.ClientError("weg"))
    with pytest.raises(HomeAssistantError, match="nicht geantwortet"):
        await hass.services.async_call("select", "select_option", {"entity_id": state_of(hass, "select", "night").entity_id, "option": "off"}, blocking=True)
