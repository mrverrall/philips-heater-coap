"""Button platform for the Philips Heater Boost shortcut."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import HeaterObserveCoordinator
from .boost import async_boost
from .const import DOMAIN, PhilipsApi


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Boost button on the heater device."""
    async_add_entities([BoostButton(hass.data[DOMAIN][entry.entry_id], entry)])


class BoostButton(ButtonEntity):
    """Apply the configured offset once, then let the heater regulate in Auto."""

    _attr_has_entity_name = True
    _attr_name = "Boost"
    _attr_icon = "mdi:rocket-launch"
    _attr_should_poll = False

    def __init__(self, coordinator: HeaterObserveCoordinator, entry: ConfigEntry) -> None:
        """Initialize the button using the shared coordinator and device identity."""
        self._coordinator = coordinator
        self._entry = entry
        device_id = entry.data.get("device_id", entry.entry_id)
        host = entry.data[CONF_HOST]
        status = coordinator.status
        self._attr_unique_id = f"{device_id}_boost"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=entry.data.get("name", f"Philips Heater {host}"),
            manufacturer="Philips",
            model=status.get(PhilipsApi.MODEL_ID) or entry.data.get("model", "Unknown"),
            sw_version=status.get(PhilipsApi.SOFTWARE_VERSION),
            configuration_url=f"http://{host}",
        )

    async def async_added_to_hass(self) -> None:
        """Track coordinator availability and remove the listener on unload."""
        self.async_on_remove(
            self._coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Update availability when the coordinator receives new state."""
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Return whether the heater is connected."""
        return self._coordinator.available

    async def async_press(self) -> None:
        """Apply Boost without manually refreshing heater state."""
        await async_boost(self._coordinator, self._entry)
