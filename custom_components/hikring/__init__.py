"""Calls of a Hikvision video intercom door station, without Hikvision's SDK"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .watcher import DoorStationWatcher

PLATFORMS = [Platform.BINARY_SENSOR, Platform.EVENT]

type HikringConfigEntry = ConfigEntry[DoorStationWatcher]


async def async_setup_entry(hass: HomeAssistant, entry: HikringConfigEntry) -> bool:
    watcher = DoorStationWatcher(hass, entry)
    entry.runtime_data = watcher

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    watcher.start()
    entry.async_on_unload(watcher.stop)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: HikringConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
