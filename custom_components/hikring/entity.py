"""The base of the door station's entities"""

from __future__ import annotations

from typing import TYPE_CHECKING

import hikring

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN

if TYPE_CHECKING:
    from . import HikringConfigEntry


class DoorStationEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: HikringConfigEntry, key: str) -> None:
        self._watcher = entry.runtime_data
        # The config flow sets it
        serial = entry.unique_id
        assert serial is not None
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            manufacturer="Hikvision",
            name=entry.title,
            serial_number=serial,
        )

    @property
    def available(self) -> bool:
        return self._watcher.online

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._watcher.add_listener(self._handle_event))

    @callback
    def _handle_event(self, event: hikring.Event | None) -> None:
        self.async_write_ha_state()
