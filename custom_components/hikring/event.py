"""The ring, as an event entity of the doorbell class"""

from __future__ import annotations

from typing import TYPE_CHECKING

import hikring

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import DoorStationEntity

if TYPE_CHECKING:
    from . import HikringConfigEntry

RING = "ring"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HikringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([RingEvent(entry)])


class RingEvent(DoorStationEntity, EventEntity):
    _attr_device_class = EventDeviceClass.DOORBELL
    _attr_event_types = [RING]

    def __init__(self, entry: HikringConfigEntry) -> None:
        super().__init__(entry, RING)

    @callback
    def _handle_event(self, event: hikring.Event | None) -> None:
        if isinstance(event, hikring.Event.Ringing):
            self._trigger_event(RING)
        super()._handle_event(event)
