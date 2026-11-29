"""Water heater platform for Dimplex hot-water cylinders.

Shows what the Dimplex app shows (mode, target temperature, hot water
available) and sets the water target. The target write uses the cylinder's
Normal or Boost temperature endpoint, whichever mode it is in, within the
app's 40-65 °C bounds; those endpoints are APK-confirmed but untested on a
real cylinder, like the ``dimplex.set_hot_water_temperature`` action that
already wrote them (#333).
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.water_heater import WaterHeaterEntity, WaterHeaterEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import DimplexApiClient
from .capabilities import capabilities_for_row
from .const import (
    HOT_WATER_MODES,
    HOT_WATER_TEMP_MAX,
    HOT_WATER_TEMP_MIN,
    OPTIMISTIC_UPDATES,
    hot_water_mode,
    sane_temperature,
)
from .entity import DimplexEntity
from .errors import control_errors

# Target writes hit the cloud one at a time.
PARALLEL_UPDATES = 1

# Band a reported water target is believed in; wider than the write bounds so
# an unusual reading still shows rather than reading unknown.
WATER_TEMP_MIN = 10.0
WATER_TEMP_MAX = 75.0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one water heater per hot-water cylinder."""
    runtime = entry.runtime_data
    entities: list[DimplexWaterHeater] = []
    for row in (runtime.status.data or {}).get("appliances", []):
        caps = capabilities_for_row(row["appliance"], row.get("status"), row.get("product"))
        if caps.hot_water:
            entities.append(DimplexWaterHeater(runtime.status, entry, row, runtime.api))
    async_add_entities(entities)


class DimplexWaterHeater(DimplexEntity, WaterHeaterEntity):
    """A Dimplex hot-water cylinder."""

    _attr_name = None
    _attr_translation_key = "cylinder"
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = WaterHeaterEntityFeature.TARGET_TEMPERATURE
    _attr_operation_list = list(HOT_WATER_MODES)
    # The app's normal/boost pickers (2.29.1 client constants, #332).
    _attr_min_temp = HOT_WATER_TEMP_MIN
    _attr_max_temp = HOT_WATER_TEMP_MAX

    def __init__(
        self, coordinator: Any, config_entry: ConfigEntry, appliance_row: dict[str, Any], api: DimplexApiClient
    ) -> None:
        super().__init__(coordinator, config_entry, appliance_row)
        self._attr_unique_id = f"{config_entry.entry_id}_{self._appliance.ApplianceId}_water_heater"
        self._api = api
        # Written but not yet polled back, as on the number entities (#210).
        self._pending: float | None = None
        self._pending_updates_left = 0

    @property
    def current_operation(self) -> str | None:
        """The app's mode: standby, timer, holiday, boost or hygiene."""
        return hot_water_mode(self._status)

    @property
    def target_temperature(self) -> float | None:
        """Water target temperature, preferring a value written but not yet polled back."""
        if self._pending is not None:
            return self._pending
        return self._reported_target

    @property
    def _reported_target(self) -> float | None:
        status = self._status
        if status is None:
            return None
        return sane_temperature(
            getattr(status, "ActiveSetPointTemperature", None), lo=WATER_TEMP_MIN, hi=WATER_TEMP_MAX
        )

    def _handle_coordinator_update(self) -> None:
        """Drop the pending target once the poll agrees, or once it expires."""
        if self._pending is not None:
            reported = self._reported_target
            if reported is not None and abs(reported - self._pending) <= 0.01:
                self._pending = None
            else:
                self._pending_updates_left -= 1
                if self._pending_updates_left <= 0:
                    self._pending = None
        super()._handle_coordinator_update()

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Write the target for the mode the cylinder is in: Boost when boosting, else Normal."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        value = min(max(float(temperature), HOT_WATER_TEMP_MIN), HOT_WATER_TEMP_MAX)
        # ActiveSetPointTemperature follows the running mode, so writing the other
        # mode's temperature would never read back.
        mode = "boost" if self.current_operation == "boost" else "normal"
        name = getattr(self._appliance, "FriendlyName", None) or "Dimplex appliance"
        with control_errors(name):
            await self._api.async_set_hot_water_temperature(
                self._hub.HubId, self._appliance.ApplianceId, mode=mode, temperature=value
            )
        self._pending = value
        self._pending_updates_left = OPTIMISTIC_UPDATES
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Cylinder readings the water heater card has no slot for."""
        status = self._status
        if status is None:
            return {}
        return {
            "hot_water_available": getattr(status, "AvailableHotWater", None),
            "capacity": getattr(status, "Capacity", None),
            "heating_up": getattr(status, "HeatingUp", None),
            "green_energy_active": getattr(status, "IsGreenEnergyActive", None),
            "appliance_modes": getattr(status, "ApplianceModes", None),
        }
