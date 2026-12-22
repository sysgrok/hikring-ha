"""The door station's events, from a thread of their own into Home Assistant"""

from __future__ import annotations

from collections.abc import Callable
import logging
import threading
from typing import TYPE_CHECKING

import hikring

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback

if TYPE_CHECKING:
    from . import HikringConfigEntry

_LOGGER = logging.getLogger(__name__)


def door_station(hass: HomeAssistant, data: dict[str, str]) -> hikring.DoorStation:
    """The door station of the config entry data; its time zone is taken to be the one of Home Assistant"""
    return hikring.DoorStation(
        data[CONF_HOST],
        data[CONF_USERNAME],
        data[CONF_PASSWORD],
        time_zone=hass.config.time_zone,
    )


class DoorStationWatcher:
    """Runs the blocking event iteration of `hikring` in its own thread, and hands the events to the entities.

    The iteration logs in again by itself when the door station is offline. It ends only on a failed login, which then
    starts a reauthentication: trying again could make the door station lock the user out.
    """

    def __init__(self, hass: HomeAssistant, entry: HikringConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        self._events = door_station(hass, dict(entry.data)).events()
        self._listeners: list[Callable[[hikring.Event | None], None]] = []
        self.online = False
        self.ringing = False

    def start(self) -> None:
        threading.Thread(target=self._run, name=f"hikring {self._entry.data[CONF_HOST]}", daemon=True).start()

    @callback
    def stop(self) -> None:
        # The thread ends within 10 s at most; nothing to wait for
        self._events.stop()

    @callback
    def add_listener(self, listener: Callable[[hikring.Event | None], None]) -> CALLBACK_TYPE:
        """`listener` gets every event, and `None` when the iteration ended"""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _run(self) -> None:
        try:
            for event in self._events:
                self._hass.loop.call_soon_threadsafe(self._handle, event)
            _LOGGER.debug("Stopped")
        except hikring.LoginError as err:
            _LOGGER.error("%s; not trying again", err)
            self._hass.loop.call_soon_threadsafe(self._login_failed)
        except Exception:
            _LOGGER.exception("Door station events failed")
            self._hass.loop.call_soon_threadsafe(self._handle, None)

    @callback
    def _handle(self, event: hikring.Event | None) -> None:
        match event:
            case hikring.Event.Online(serial=serial):
                _LOGGER.debug("Logged in to %s", serial)
                self.online = True
            case hikring.Event.Offline(reason=reason):
                if self.online:
                    _LOGGER.warning("Door station offline: %s", reason)
                self.online = False
                self.ringing = False
            case hikring.Event.Ringing():
                self.ringing = True
            case hikring.Event.RingingStopped():
                self.ringing = False
            case None:
                self.online = False
                self.ringing = False

        for listener in list(self._listeners):
            listener(event)

    @callback
    def _login_failed(self) -> None:
        self._handle(None)
        self._entry.async_start_reauth(self._hass)
