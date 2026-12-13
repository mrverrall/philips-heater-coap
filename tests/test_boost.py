"""Boost regression tests with small Home Assistant substitutes."""

from __future__ import annotations

import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, call, patch


class ClimateEntity:
    """Model HA's separate advertised capabilities and preset validation."""

    @property
    def preset_modes(self) -> list[str]:
        return self._attr_preset_modes

    @property
    def capability_attributes(self) -> dict:
        return {"preset_modes": self.preset_modes, "hvac_modes": self._attr_hvac_modes}

    async def async_handle_set_preset_mode_service(self, preset_mode: str) -> None:
        if preset_mode not in self.preset_modes:
            raise ValueError(preset_mode)
        await self.async_set_preset_mode(preset_mode)


def load_platforms() -> tuple:
    """Load the real platforms without requiring a Home Assistant installation."""
    modules = {}

    def module(name: str, **attrs: object) -> None:
        result = ModuleType(name)
        result.__dict__.update(attrs)
        modules[name] = result

    module("homeassistant")
    module("homeassistant.components")
    module("homeassistant.components.climate", ClimateEntity=ClimateEntity,
           SWING_OFF="off", SWING_ON="on", HVACAction=Mock(),
           HVACMode=SimpleNamespace(OFF="off", HEAT="heat", AUTO="auto", FAN_ONLY="fan_only"),
           ClimateEntityFeature=SimpleNamespace(TARGET_TEMPERATURE=1, PRESET_MODE=2,
                                               TURN_ON=4, TURN_OFF=8, SWING_MODE=16))
    module("homeassistant.components.button", ButtonEntity=object)
    module("homeassistant.components.select", SelectEntity=object)
    module("homeassistant.components.number", NumberEntity=object, NumberMode=SimpleNamespace(BOX="box"))
    module("homeassistant.config_entries", ConfigEntry=object)
    module("homeassistant.const", ATTR_TEMPERATURE="temperature", CONF_HOST="host",
           PRECISION_WHOLE=1, UnitOfTemperature=SimpleNamespace(CELSIUS="°C"),
           EntityCategory=SimpleNamespace(CONFIG="config"), STATE_OFF="off", STATE_ON="on")
    module("homeassistant.core", HomeAssistant=object, callback=lambda f: f)
    module("homeassistant.helpers")
    module("homeassistant.helpers.entity", DeviceInfo=dict, EntityDescription=lambda **kw: kw)
    module("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
    name = "_heater_boost_tests"
    module(name, HeaterObserveCoordinator=object)
    modules[name].__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/philips_heater_coap")]
    with patch.dict(sys.modules, modules):
        return tuple(importlib.import_module(f"{name}.{part}") for part in
                     ("const", "climate", "button", "select", "number"))


const, climate, button, select, number = load_platforms()
api = const.PhilipsApi


class BoostTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.entry = SimpleNamespace(entry_id="heater", options={}, data={"host": "192.0.2.1"})
        self.coordinator = SimpleNamespace(
            status={api.TEMPERATURE: 189, api.POWER: 1, api.OPERATING_MODE: 0},
            model_config=const.get_model_config("CX3120"), available=True,
            async_set_control_values=AsyncMock(), async_add_listener=Mock(return_value=Mock()),
        )
        self.entity = climate.PhilipsHeaterClimate(self.coordinator, self.entry, "192.0.2.1", "Heater", "CX3120", "heater")

    async def test_hidden_presets_still_accept_service_calls(self) -> None:
        for preset in (const.PRESET_BOOST, const.PRESET_AUTO_PLUS):
            with self.subTest(preset=preset):
                self.coordinator.async_set_control_values.reset_mock()
                self.assertNotIn(preset, self.entity.capability_attributes["preset_modes"])
                await self.entity.async_handle_set_preset_mode_service(preset)
                self.assertEqual(self.coordinator.async_set_control_values.await_args_list, [
                    call({api.OPERATING_MODE: 0, api.TARGET_TEMP: 20}), call({api.POWER: 1}),
                ])
                self.assertEqual(self.entity.preset_mode, const.PRESET_AUTO)
        self.assertIn("hvac_modes", self.entity.capability_attributes)
        with self.assertRaises(ValueError):
            await self.entity.async_handle_set_preset_mode_service("invalid")

    async def test_button_applies_boost(self) -> None:
        boost = button.BoostButton(self.coordinator, self.entry)
        await boost.async_press()
        self.assertEqual(self.coordinator.async_set_control_values.await_args_list, [
            call({api.OPERATING_MODE: 0, api.TARGET_TEMP: 20}), call({api.POWER: 1}),
        ])
        self.assertEqual(boost._attr_device_info["identifiers"], self.entity._attr_device_info["identifiers"])
        self.coordinator.available = False
        self.assertFalse(boost.available)

    async def test_offset_limits_and_missing_temperature(self) -> None:
        for temperature, offset, target in ((365, 10, 37), (-50, 1, 1), (189, 5, 23), (None, 2, None)):
            with self.subTest(temperature=temperature):
                self.coordinator.status[api.TEMPERATURE] = temperature
                self.entry.options[const.CONF_AUTO_PLUS_OFFSET] = offset
                self.coordinator.async_set_control_values.reset_mock()
                await button.BoostButton(self.coordinator, self.entry).async_press()
                values = {api.OPERATING_MODE: 0}
                if target is not None:
                    values[api.TARGET_TEMP] = target
                self.assertEqual(self.coordinator.async_set_control_values.await_args_list,
                                 [call(values), call({api.POWER: 1})])

    async def test_saved_defaults_and_offset_identity_preserved(self) -> None:
        args = (self.coordinator, self.entry, "192.0.2.1", "Heater", "CX3120", "heater")
        setting = select.DefaultHeatPresetSelect(
            self.coordinator, self.entry, self.entity._attr_device_info, "heater"
        )
        self.assertEqual(setting.current_option, const.PRESET_LOW)
        self.assertIn(const.PRESET_BOOST, setting._attr_options)
        self.assertNotIn(const.PRESET_AUTO_PLUS, setting._attr_options)
        await self.entity.async_set_hvac_mode(climate.HVACMode.HEAT)
        self.assertEqual(self.coordinator.async_set_control_values.await_args_list,
                         [call(const.PRESET_MODES[const.PRESET_LOW]), call({api.POWER: 1})])
        for preset in (const.PRESET_BOOST, const.PRESET_AUTO_PLUS):
            with self.subTest(preset=preset):
                self.entry.options[const.CONF_DEFAULT_HEAT_PRESET] = preset
                self.assertEqual(setting.current_option, const.PRESET_BOOST)
                self.coordinator.async_set_control_values.reset_mock()
                await self.entity.async_set_hvac_mode(climate.HVACMode.HEAT)
                self.assertEqual(self.coordinator.async_set_control_values.await_args_list, [
                    call({api.OPERATING_MODE: 0, api.TARGET_TEMP: 20}), call({api.POWER: 1}),
                ])
        offset = number.BoostOffsetNumber(*args)
        self.assertEqual(offset._attr_unique_id, "heater_auto_plus_offset")
        self.assertEqual(offset._attr_name, "Boost temperature offset")

    async def test_boost_visibility_is_opt_in_and_preserves_legacy_calls(self) -> None:
        update = Mock(side_effect=lambda entry, *, options: setattr(entry, "options", options))
        hass = SimpleNamespace(
            data={const.DOMAIN: {self.entry.entry_id: self.coordinator}},
            config_entries=SimpleNamespace(async_update_entry=update),
        )
        add = Mock()
        await select.async_setup_entry(hass, self.entry, add)
        default_heat, visibility = add.call_args.args[0]
        self.assertEqual(visibility._attr_device_info, default_heat._attr_device_info)
        default_heat.hass = hass
        visibility.hass = hass
        offset = number.BoostOffsetNumber(
            self.coordinator, self.entry, "192.0.2.1", "Heater", "CX3120", "heater"
        )
        offset.hass = hass
        remove_option_listener = Mock()
        self.entry.add_update_listener = Mock(return_value=remove_option_listener)
        self.entity.async_on_remove = Mock()
        # Inspect the attributes published by a state write, even without a device update.
        published: list[list[str]] = []
        self.entity.async_write_ha_state = Mock(side_effect=lambda: published.append(
            self.entity.capability_attributes["preset_modes"]
        ))
        await self.entity.async_added_to_hass()
        self.entity.async_on_remove.assert_any_call(remove_option_listener)
        update_listener = self.entry.add_update_listener.call_args.args[0]
        self.assertEqual(visibility.current_option, "off")
        self.assertNotIn(const.PRESET_BOOST, self.entity.capability_attributes["preset_modes"])

        await default_heat.async_select_option(const.PRESET_BOOST)
        await update_listener(hass, self.entry)
        await offset.async_set_native_value(3)
        await update_listener(hass, self.entry)
        self.assertEqual(default_heat.current_option, const.PRESET_BOOST)
        self.assertEqual(offset.native_value, 3)
        self.assertEqual(published, [])
        self.coordinator.async_set_control_values.assert_not_awaited()

        await visibility.async_select_option("on")
        await update_listener(hass, self.entry)
        self.assertEqual(visibility.current_option, "on")
        presets, = published
        self.assertIn(const.PRESET_BOOST, presets)
        self.assertNotIn(const.PRESET_AUTO_PLUS, presets)
        self.coordinator.async_set_control_values.assert_not_awaited()
        await self.entity.async_set_hvac_mode(climate.HVACMode.HEAT)
        await self.entity.async_handle_set_preset_mode_service(const.PRESET_AUTO_PLUS)
        self.assertEqual(self.coordinator.async_set_control_values.await_args_list, [
            call({api.OPERATING_MODE: 0, api.TARGET_TEMP: 21}), call({api.POWER: 1}),
            call({api.OPERATING_MODE: 0, api.TARGET_TEMP: 21}), call({api.POWER: 1}),
        ])

        await visibility.async_select_option("off")
        await update_listener(hass, self.entry)
        self.assertEqual(visibility.current_option, "off")
        self.assertEqual(len(published), 2)
        self.assertNotIn(const.PRESET_BOOST, published[-1])

    async def test_button_setup_and_listener_cleanup(self) -> None:
        add = Mock()
        hass = SimpleNamespace(data={const.DOMAIN: {self.entry.entry_id: self.coordinator}})
        await button.async_setup_entry(hass, self.entry, add)
        boost = add.call_args.args[0][0]
        boost.async_on_remove = Mock()
        boost.async_write_ha_state = Mock()
        await boost.async_added_to_hass()
        boost.async_on_remove.assert_called_once_with(self.coordinator.async_add_listener.return_value)
        self.coordinator.async_add_listener.call_args.args[0]()
        boost.async_write_ha_state.assert_called_once()

    async def test_model_specific_presets_remain_visible(self) -> None:
        self.assertIn(const.PRESET_MEDIUM, self.entity.capability_attributes["preset_modes"])
        self.coordinator.model_config = const.get_model_config("CX5120")
        entity = climate.PhilipsHeaterClimate(self.coordinator, self.entry, "192.0.2.1", "Heater", "CX5120", "heater")
        self.assertNotIn(const.PRESET_MEDIUM, entity.capability_attributes["preset_modes"])
