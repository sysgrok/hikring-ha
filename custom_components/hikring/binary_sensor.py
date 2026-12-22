"""Whether the door station is ringing: from the ring until the call is answered, rejected or not answered"""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DoorStationEntity

if TYPE_CHECKING:
    from . import HikringConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HikringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([Ringing(entry)])


class Ringing(DoorStationEntity, BinarySensorEntity):
    def __init__(self, entry: HikringConfigEntry) -> None:
        super().__init__(entry, "ringing")

    @property
    def is_on(self) -> bool:
        return self._watcher.ringing
