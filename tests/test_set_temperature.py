"""Tests for climate.async_set_temperature handling optional hvac_mode (#13)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_boost import load_platforms


class SetTemperatureHvacModeTest(unittest.IsolatedAsyncioTestCase):
    async def test_set_temperature_applies_hvac_mode_and_target_temp(self) -> None:
        const_mod, climate_mod = load_platforms()[:2]
        api = const_mod.PhilipsApi
        coordinator = SimpleNamespace(
            status={api.POWER: 0, api.OPERATING_MODE: 0, api.TARGET_TEMP: 20},
            model_config=const_mod.get_model_config("CX5120"),
            available=True,
            async_set_control_values=AsyncMock(),
        )
        entry = SimpleNamespace(
            entry_id="test-entry",
            data={"host": "127.0.0.1", "model": "CX5120"},
            options={},
            title="Test Heater",
        )
        entity = climate_mod.PhilipsHeaterClimate(
            coordinator, entry, "127.0.0.1", "Test Heater", "CX5120", "test-entry"
        )

        await entity.async_set_temperature(temperature=22, hvac_mode="auto")

        calls = coordinator.async_set_control_values.await_args_list
        merged = {}
        for call in calls:
            merged.update(call.args[0])
        self.assertEqual(merged.get(api.OPERATING_MODE), 0)
        self.assertEqual(merged.get(api.POWER), 1)
        self.assertEqual(merged.get(api.TARGET_TEMP), 22)

    async def test_set_temperature_without_hvac_mode_only_sets_temp(self) -> None:
        const_mod, climate_mod = load_platforms()[:2]
        api = const_mod.PhilipsApi
        coordinator = SimpleNamespace(
            status={api.POWER: 1, api.OPERATING_MODE: 0, api.TARGET_TEMP: 20},
            model_config=const_mod.get_model_config("CX5120"),
            available=True,
            async_set_control_values=AsyncMock(),
        )
        entry = SimpleNamespace(
            entry_id="test-entry",
            data={"host": "127.0.0.1", "model": "CX5120"},
            options={},
            title="Test Heater",
        )
        entity = climate_mod.PhilipsHeaterClimate(
            coordinator, entry, "127.0.0.1", "Test Heater", "CX5120", "test-entry"
        )

        await entity.async_set_temperature(temperature=24)

        coordinator.async_set_control_values.assert_awaited_once_with({api.TARGET_TEMP: 24})
