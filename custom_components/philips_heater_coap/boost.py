"""Shared one-shot Boost command."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry

from .const import (
    CONF_AUTO_PLUS_OFFSET,
    DEFAULT_AUTO_PLUS_OFFSET,
    MAX_TEMP,
    MIN_TEMP,
    PRESET_AUTO,
    PRESET_MODES,
    PhilipsApi,
)

if TYPE_CHECKING:
    from . import HeaterObserveCoordinator


async def async_boost(coordinator: HeaterObserveCoordinator, entry: ConfigEntry) -> None:
    """Select Auto with a target offset from the current whole-degree temperature."""
    values = dict(PRESET_MODES[PRESET_AUTO])
    temperature = coordinator.status.get(PhilipsApi.TEMPERATURE)
    if temperature is not None:
        offset = entry.options.get(CONF_AUTO_PLUS_OFFSET, DEFAULT_AUTO_PLUS_OFFSET)
        values[PhilipsApi.TARGET_TEMP] = max(
            MIN_TEMP, min(int(temperature / 10) + offset, MAX_TEMP)
        )
    await coordinator.async_set_control_values(values)
    await coordinator.async_set_control_values({PhilipsApi.POWER: 1})
