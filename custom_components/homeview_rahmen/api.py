"""Der Draht zum Rahmen: ein kleiner Client für die lokale Schnittstelle der App."""
from __future__ import annotations

from typing import Any

import aiohttp


class HomeViewError(Exception):
    """Der Rahmen ist nicht erreichbar oder antwortet unerwartet."""


class HomeViewAuthError(HomeViewError):
    """Der Code stimmt nicht (mehr)."""


class HomeViewBlockedError(HomeViewError):
    """Zu viele falsche Codes: der Rahmen wartet eine Minute."""


class HomeViewApi:
    """Spricht mit einem Rahmen. Kein Zustand außer Adresse und Code."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, code: str | None = None) -> None:
        self._session = session
        self._base = f"http://{host}:{port}"
        self._code = code

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._code}"} if self._code else {}

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            async with self._session.request(
                method, self._base + path, headers=self._headers(), timeout=aiohttp.ClientTimeout(total=8), **kwargs
            ) as resp:
                if resp.status == 401:
                    raise HomeViewAuthError("Code falsch")
                if resp.status == 429:
                    raise HomeViewBlockedError("Zu viele falsche Codes")
                data = await resp.json(content_type=None)
                if resp.status != 200:
                    raise HomeViewError(str(data.get("error", resp.status)) if isinstance(data, dict) else str(resp.status))
                return data if isinstance(data, dict) else {}
        except HomeViewError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise HomeViewError(str(err)) from err

    async def info(self) -> dict[str, Any]:
        """Wer bist du? Braucht keinen Code."""
        return await self._request("GET", "/info")

    async def status(self) -> dict[str, Any]:
        return await self._request("GET", "/status")

    async def view(self) -> bytes | None:
        """Ein kleines Bild dessen, was der Rahmen gerade zeigt. None, solange der Bildschirm aus ist."""
        try:
            async with self._session.get(
                self._base + "/view.jpg", headers=self._headers(), timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status == 401:
                    raise HomeViewAuthError("Code falsch")
                if resp.status == 429:
                    raise HomeViewBlockedError("Zu viele falsche Codes")
                if resp.status == 503:
                    return None
                if resp.status != 200:
                    raise HomeViewError(f"Bild: Antwort {resp.status}")
                return await resp.read()
        except HomeViewError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise HomeViewError(str(err)) from err

    async def command(self, cmd: str, **args: Any) -> None:
        await self._request("POST", "/cmd", json={"cmd": cmd, **args})

    async def next_photo(self) -> None:
        await self.command("next")

    async def prev_photo(self) -> None:
        await self.command("prev")

    async def set_pause(self, on: bool, minutes: int = 60) -> None:
        await self.command("pause", on=on, minutes=int(minutes))

    async def set_night(self, mode: str | None = None, start: int | None = None, end: int | None = None) -> None:
        """Nachtruhe: mode none/dim/off, Zeiten in Minuten nach Mitternacht (nur das, was gegeben ist, wird geändert)."""
        args: dict[str, Any] = {}
        if mode is not None:
            args["mode"] = mode
        if start is not None:
            args["from"] = int(start)
        if end is not None:
            args["to"] = int(end)
        await self.command("night", **args)

    async def set_screen(self, on: bool) -> None:
        await self.command("screen", on=on)

    async def set_brightness(self, percent: int) -> None:
        await self.command("brightness", percent=int(percent))

    async def send_message(self, text: str, sender: str = "", line: str = "", sound: bool = True, minutes: int = 120) -> None:
        await self.command("message", text=text, **{"from": sender}, line=line, sound=sound, minutes=minutes)
