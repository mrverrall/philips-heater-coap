"""Select platform for Philips Heater."""

from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, STATE_OFF, STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo, EntityDescription
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HeaterObserveCoordinator
from .const import (
    CONF_DEFAULT_HEAT_PRESET,
    CONF_SHOW_BOOST_PRESET,
    DEFAULT_HEAT_PRESET,
    DEFAULT_SHOW_BOOST_PRESET,
    DOMAIN,
    PhilipsApi,
    PRESET_AUTO,
    PRESET_AUTO_PLUS,
    PRESET_BOOST,
    PRESET_FAN,
    PRESET_HIGH,
    PRESET_LOW,
    PRESET_MEDIUM,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Philips Heater select from config entry."""

    coordinator = hass.data[DOMAIN][entry.entry_id]
    host = entry.data[CONF_HOST]
    name = entry.data.get("name", f"Philips Heater {host}")
    model = coordinator.status.get(PhilipsApi.MODEL_ID) or entry.data.get("model", "Unknown")
    device_id = entry.data.get("device_id", entry.entry_id)
    device_info = DeviceInfo(
        identifiers={(DOMAIN, device_id)},
        name=name,
        manufacturer="Philips",
        model=model,
        sw_version=coordinator.status.get(PhilipsApi.SOFTWARE_VERSION),
        configuration_url=f"http://{host}",
    )

    async_add_entities([
        DefaultHeatPresetSelect(coordinator, entry, device_info, device_id),
        ShowBoostPresetSelect(entry, device_info, device_id),
    ])


class DefaultHeatPresetSelect(SelectEntity):
    """Select entity for choosing default heat preset."""

    _attr_has_entity_name = True
    _attr_name = "Default heat preset"
    _attr_icon = "mdi:fire"
    _attr_entity_category = EntityCategory.CONFIG

    entity_description = EntityDescription(
        key="default_heat_preset",
        name="Default heat preset",
        icon="mdi:fire",
    )

    def __init__(
        self,
        coordinator: HeaterObserveCoordinator,
        entry: ConfigEntry,
        device_info: DeviceInfo,
        device_id: str,
    ) -> None:
        """Initialize the select entity."""
        self._entry = entry
        self._attr_unique_id = f"{device_id}_default_heat_preset"
        self._attr_device_info = device_info

        self._attr_options = [PRESET_LOW, PRESET_MEDIUM, PRESET_HIGH, PRESET_AUTO, PRESET_BOOST, PRESET_FAN]
        if not coordinator.model_config["supports_medium_heat"]:
            self._attr_options.remove(PRESET_MEDIUM)

    @property
    def current_option(self) -> str:
        """Return the current default heat preset."""
        preset = self._entry.options.get(CONF_DEFAULT_HEAT_PRESET, DEFAULT_HEAT_PRESET)
        return PRESET_BOOST if preset == PRESET_AUTO_PLUS else preset

    async def async_select_option(self, option: str) -> None:
        """Change the default heat preset."""
        new_options = {**self._entry.options, CONF_DEFAULT_HEAT_PRESET: option}
        self.hass.config_entries.async_update_entry(self._entry, options=new_options)


class ShowBoostPresetSelect(SelectEntity):
    """Choose whether Boost appears in the climate preset dropdown."""

    _attr_has_entity_name = True
    _attr_name = "Show Boost in climate presets"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = [STATE_OFF, STATE_ON]

    def __init__(self, entry: ConfigEntry, device_info: DeviceInfo, device_id: str) -> None:
        """Initialize the Boost visibility setting."""
        self._entry = entry
        self._attr_unique_id = f"{device_id}_{CONF_SHOW_BOOST_PRESET}"
        self._attr_device_info = device_info

    @property
    def current_option(self) -> str:
        """Return whether Boost is shown."""
        shown = self._entry.options.get(CONF_SHOW_BOOST_PRESET, DEFAULT_SHOW_BOOST_PRESET)
        return STATE_ON if shown else STATE_OFF

    async def async_select_option(self, option: str) -> None:
        """Save the setting and let the entry update listener reload it."""
        new_options = {**self._entry.options, CONF_SHOW_BOOST_PRESET: option == STATE_ON}
        self.hass.config_entries.async_update_entry(self._entry, options=new_options)
