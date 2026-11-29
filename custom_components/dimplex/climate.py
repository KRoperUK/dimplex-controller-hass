"""Climate platform for Dimplex appliances (Path A control surface)."""

from __future__ import annotations

import functools
import logging
import math
from typing import Any, cast

from dimplex_controller import SetbackStatus
from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import ControlRejected, DimplexApiClient
from .boost import clear_boost_start, record_boost_start
from .capabilities import capabilities_for_row
from .const import (
    AWAY_FLAG,
    AWAY_TEMP_MAX,
    AWAY_TEMP_MIN,
    BOOST_FLAG,
    CONF_BOOST_DURATION,
    DEFAULT_BOOST_DURATION,
    ECO_FLAG,
    FROST_FLAG,
    MANUAL_FLAG,
    OPTIMISTIC_UPDATES,
    SETPOINT_TEMP_MAX,
    SETPOINT_TEMP_MIN,
    TIMER_OFF_LIKE,
    TIMER_USER,
    sane_temperature,
)
from .entity import DimplexEntity
from .errors import control_errors

# Climate writes hit the cloud one at a time.
PARALLEL_UPDATES = 1

_LOGGER = logging.getLogger(__name__)

PRESET_COMFORT = "comfort"
PRESET_BOOST = "boost"
PRESET_AWAY = "away"
PRESET_ECO = "eco"
PRESET_SETBACK = "setback"

DEFAULT_BOOST_TEMP = 25.0
DEFAULT_BOOST_MINUTES = DEFAULT_BOOST_DURATION
DEFAULT_AWAY_TEMP = 16.0

# The appliance-side states each preset owns. Home Assistant treats a preset as a
# single mutually-exclusive state, so selecting one engages exactly these and clears
# the rest — otherwise switching between two non-comfort presets does nothing
# visible (#173).
_MODE_BOOST = "boost"
_MODE_AWAY = "away"
_MODE_ECO_START = "eco_start"
_MODE_SETBACK = "setback"

_PRESET_STATES: dict[str, frozenset[str]] = {
    PRESET_COMFORT: frozenset(),
    PRESET_BOOST: frozenset({_MODE_BOOST}),
    PRESET_AWAY: frozenset({_MODE_AWAY}),
    PRESET_ECO: frozenset({_MODE_ECO_START}),
    PRESET_SETBACK: frozenset({_MODE_SETBACK}),
}

# Capability flag gating each state, so an unsupported one is never engaged.
_MODE_CAPABILITY: dict[str, str] = {
    _MODE_BOOST: "boost",
    _MODE_AWAY: "away",
    _MODE_ECO_START: "eco_start",
    _MODE_SETBACK: "setback_write",
}


def _mode_bit(status: Any, flag: int) -> bool | None:
    """Return whether ``flag`` is engaged, or ``None`` if modes are unknown."""
    modes = getattr(status, "ApplianceModes", None)
    if modes is None:
        return None
    try:
        return bool(int(modes) & flag)
    except (TypeError, ValueError):
        return None


def _is_boost_active(status: Any) -> bool:
    """Return True when boost appears active (model property or raw fields).

    Prefers the library's property, then the Boost mode bit, and only falls back
    to ``BoostDuration`` when the appliance reported no modes at all — a
    configured duration can outlive the mode itself.
    """
    if status is None:
        return False
    prop = getattr(type(status), "is_boost_active", None)
    if isinstance(prop, property):
        return bool(status.is_boost_active)
    bit = _mode_bit(status, BOOST_FLAG)
    if bit is not None:
        return bit
    duration = getattr(status, "BoostDuration", None)
    return duration is not None and duration > 0


def _is_away_active(status: Any) -> bool:
    """Return True when away appears active (model property or raw fields).

    As with boost, the Away mode bit wins over ``AwayDateTime``, which can hold
    a stale away-until date after the mode has been cleared.
    """
    if status is None:
        return False
    prop = getattr(type(status), "is_away_active", None)
    if isinstance(prop, property):
        return bool(status.is_away_active)
    bit = _mode_bit(status, AWAY_FLAG)
    if bit is not None:
        return bit
    away_dt = getattr(status, "AwayDateTime", None)
    return bool(away_dt and away_dt not in ("", "0001-01-01T00:00:00"))


def _is_frost_protect_active(status: Any) -> bool:
    """Return True when frost protection is engaged (the app's "off" state)."""
    if status is None:
        return False
    prop = getattr(type(status), "is_frost_protect_active", None)
    if isinstance(prop, property):
        return bool(status.is_frost_protect_active)
    return bool(_mode_bit(status, FROST_FLAG))


def _timer_mode_from_schedule(schedule: Any) -> int | None:
    """Return the integer TimerMode from a schedule payload, if present."""
    if schedule is None:
        return None
    mode = getattr(schedule, "TimerMode", None)
    if mode is None:
        return None
    try:
        return int(mode)
    except (TypeError, ValueError):
        return None


def _live_modes(status: Any) -> int | None:
    """Return the live ``ApplianceModes`` bitfield, or ``None`` when unknown.

    The schedule cache refreshes every 15 minutes and holds the mode the user
    left behind, so it must not overrule the status frame the cloud just sent.
    A heater switched to Manual in the app reports ``off`` while it heats when
    the cached schedule is authoritative (#272, #283).
    """
    if status is None:
        return None
    modes = getattr(status, "ApplianceModes", None)
    if modes is None:
        return None
    try:
        return int(modes)
    except (TypeError, ValueError):
        return None


def _is_timer_off_like(timer_mode: int | None) -> bool:
    """True for frost protection / off timer modes (app 'off' for most heaters)."""
    return timer_mode in TIMER_OFF_LIKE


def _translate_control_errors(func: Any) -> Any:
    """Surface Dimplex control failures on this entity as a clear HomeAssistantError.

    Thin wrapper over :func:`.errors.control_errors`, which switch entities and the
    ``dimplex.*`` actions share, so the same failure reads the same way wherever the
    user triggered it (dimplex-controller-hass#149).
    """

    @functools.wraps(func)
    async def _wrapper(self: DimplexClimate, *args: Any, **kwargs: Any) -> Any:
        name = getattr(self._appliance, "FriendlyName", None) or "Dimplex appliance"
        with control_errors(name):
            return await func(self, *args, **kwargs)

    return _wrapper


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up climate platform."""
    runtime = entry.runtime_data
    entities = []
    for row in (runtime.status.data or {}).get("appliances", []):
        caps = capabilities_for_row(row["appliance"], row.get("status"), row.get("product"))
        if not caps.climate:
            _LOGGER.debug(
                "Skipping climate for non-room appliance %s",
                getattr(row["appliance"], "FriendlyName", None),
            )
            continue
        entities.append(DimplexClimate(runtime.status, entry, row, runtime.api))
    async_add_entities(entities)


class DimplexClimate(DimplexEntity, ClimateEntity):
    """Thermostat-style control for a Dimplex appliance.

    HVAC OFF engages frost protection, which is how the official app turns a
    heater off — there is no "off" mode, only the 7 °C anti-freeze floor. HEAT
    clears it. Boost/away remain climate presets.
    """

    _attr_name = None  # device name is the climate entity name
    _attr_translation_key = "heater"  # names the custom setback preset (#351)
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]

    def __init__(
        self,
        coordinator: DataUpdateCoordinator[dict[str, Any]],
        config_entry: ConfigEntry,
        appliance_row: dict[str, Any],
        api: DimplexApiClient,
    ) -> None:
        super().__init__(coordinator, config_entry, appliance_row)
        self._api = api
        # Values written to the appliance but not yet reflected by a poll.
        self._optimistic: dict[str, Any] = {}
        self._optimistic_updates_left = 0
        # The Manual setpoint seen before frost protection engaged, or None when
        # the heater was not in Manual. Clearing frost alone leaves a QRAD in
        # User Timer, so turning on re-selects Manual from this (#367).
        # shortcut: in memory only, so a restart while in frost falls back to
        # clearing frost alone; persist it if that turns out to matter.
        self._pre_frost_manual: float | None = None
        self._remember_pre_frost_mode()

    @property
    def _caps(self) -> Any:
        return capabilities_for_row(self._appliance, self._status, self._product)

    @property
    def min_temp(self) -> float:
        """Lowest settable target, from the appliance capability matrix.

        The cloud's own pickers stop at 7 °C — the frost-protection floor — so
        offering less than that just produces rejected writes.
        """
        return float(self._caps.min_temp)

    @property
    def max_temp(self) -> float:
        return float(self._caps.max_temp)

    @property
    def target_temperature_step(self) -> float:
        """The app's picker granularity: whole degrees on QRad (#366)."""
        return float(self._caps.temperature_step)

    @property
    def _timer_mode(self) -> int | None:
        schedules = (self.coordinator.data or {}).get("schedules") or {}
        return _timer_mode_from_schedule(schedules.get(self._appliance.ApplianceId))

    @property
    def unique_id(self) -> str:
        return f"{self.config_entry.entry_id}_{self._appliance.ApplianceId}_climate"

    @property
    def preset_modes(self) -> list[str] | None:
        return list(self._caps.climate_presets())

    @property
    def _setback_temperature(self) -> float:
        """The setback target the appliance holds, for writes that only toggle setback."""
        held = sane_temperature(getattr(self._status, "SetbackTemperature", None), lo=self.min_temp, hi=self.max_temp)
        return held if held is not None else DEFAULT_AWAY_TEMP

    @property
    def _boost_minutes(self) -> int:
        """Boost length: the per-appliance select, then the entry option, then the
        appliance's own default.

        The boost-duration select (#252) records a per-appliance choice in
        ``runtime_data``; it wins when set. Failing that, the entry-wide
        ``CONF_BOOST_DURATION`` option, then the capability matrix's
        ``default_boost_minutes`` — one of the values the integration used to copy
        and then never read (#199).
        """
        raw: Any = self.config_entry.runtime_data.boost_minutes.get(self._appliance.ApplianceId)
        if raw is None:
            raw = self.config_entry.options.get(CONF_BOOST_DURATION)
        if raw is None:
            raw = getattr(self._caps, "default_boost_minutes", None) or DEFAULT_BOOST_MINUTES
        try:
            minutes = int(raw)
        except (TypeError, ValueError):
            return DEFAULT_BOOST_MINUTES
        return max(1, min(minutes, 24 * 60))

    def _invalidate_schedules(self) -> None:
        invalidate = getattr(self.coordinator, "invalidate_schedules", None)
        if callable(invalidate):
            invalidate()

    # ── optimistic state ────────────────────────────────────────
    def _hold_optimistic(self, **fields: Any) -> None:
        """Show a just-written value immediately rather than after the next poll."""
        self._optimistic.update(fields)
        self._optimistic_updates_left = OPTIMISTIC_UPDATES
        self.async_write_ha_state()

    @property
    def _reported(self) -> dict[str, Any]:
        """The values the last poll actually carries, by optimistic-state key."""
        return {
            "target_temperature": self._real_target_temperature,
            "hvac_mode": self._real_hvac_mode,
            "preset_mode": self._real_preset_mode,
        }

    def _optimistic_confirmed(self) -> bool:
        """True when the cloud now reports every value written optimistically."""
        reported = self._reported
        for key, written in self._optimistic.items():
            current = reported[key]
            if key == "target_temperature":
                if current is None or abs(current - written) > 0.01:
                    return False
            elif current != written:
                return False
        return True

    def _remember_pre_frost_mode(self) -> None:
        """Record whether the live, non-frost mode is Manual, and its setpoint."""
        status = self._status
        modes = _live_modes(status)
        if modes is None or modes & FROST_FLAG:
            return
        # Bit 64 is how QRAD firmware 28 holds Manual (#346).
        if not modes & (MANUAL_FLAG | ECO_FLAG):
            self._pre_frost_manual = None
            return
        setpoint = sane_temperature(
            getattr(status, "ActiveSetPointTemperature", None), lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX
        )
        if setpoint is None:
            setpoint = sane_temperature(
                getattr(status, "NormalTemperature", None), lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX
            )
        self._pre_frost_manual = setpoint if setpoint is not None else 21.0

    def _handle_coordinator_update(self) -> None:
        """Drop optimistic values once the poll agrees, or once they expire."""
        self._remember_pre_frost_mode()
        if self._optimistic:
            if self._optimistic_confirmed():
                self._optimistic.clear()
            else:
                self._optimistic_updates_left -= 1
                if self._optimistic_updates_left <= 0:
                    _LOGGER.debug(
                        "%s never confirmed the value written for %s; falling back to what it reports",
                        self._appliance.FriendlyName,
                        sorted(self._optimistic),
                    )
                    self._optimistic.clear()
        super()._handle_coordinator_update()

    @property
    def current_temperature(self) -> float | None:
        """Return the room temperature, ignoring the cloud's 0xFF sentinel.

        The cloud reports 255 for a temperature field with no active value (see
        ``sane_temperature``). Without this filter the thermostat card showed
        255 °C and the recorder stored it.
        """
        status = self._status
        if status is None:
            return None
        return sane_temperature(getattr(status, "RoomTemperature", None))

    @property
    def target_temperature(self) -> float | None:
        """Target, preferring a value written but not yet polled back."""
        if "target_temperature" in self._optimistic:
            return cast("float | None", self._optimistic["target_temperature"])
        return self._real_target_temperature

    @property
    def _real_target_temperature(self) -> float | None:
        status = self._status
        if status is None:
            return None
        if _is_boost_active(status):
            boost = sane_temperature(status.BoostTemperature, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX)
            if boost is not None:
                return boost
        if _is_away_active(status):
            away = sane_temperature(status.AwayTemperature, lo=AWAY_TEMP_MIN, hi=AWAY_TEMP_MAX)
            if away is not None:
                return away
        active = sane_temperature(status.ActiveSetPointTemperature, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX)
        if active is not None:
            return active
        return sane_temperature(status.NormalTemperature, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX)

    @property
    def hvac_mode(self) -> HVACMode:
        """Mode, preferring a value written but not yet polled back."""
        if "hvac_mode" in self._optimistic:
            return cast("HVACMode", self._optimistic["hvac_mode"])
        return self._real_hvac_mode

    @property
    def _real_hvac_mode(self) -> HVACMode:
        status = self._status
        if status is None:
            return HVACMode.OFF
        modes = _live_modes(status)
        if modes is not None:
            # Live bits win: frost protection is the app's "off", anything else
            # with a known mode field is heat — including a heater the app
            # shows as Manual while the cached schedule still says off (#283).
            # The schedule is only consulted when modes are absent.
            if modes & FROST_FLAG:
                return HVACMode.OFF
            return HVACMode.HEAT
        # Legacy fallback: no live mode field, so read the cached schedule.
        # Appliances left in the frost/off *timer* mode by earlier releases
        # still read as off here.
        if _is_timer_off_like(self._timer_mode):
            return HVACMode.OFF
        # Without a clear "off" bit in overview, treat missing temps as off.
        if status.RoomTemperature is None and status.ActiveSetPointTemperature is None:
            return HVACMode.OFF
        return HVACMode.HEAT

    @property
    def hvac_action(self) -> HVACAction | None:
        status = self._status
        if status is None:
            return HVACAction.OFF
        modes = _live_modes(status)
        if modes is not None:
            if modes & FROST_FLAG:
                return HVACAction.OFF
        elif _is_timer_off_like(self._timer_mode):
            return HVACAction.OFF
        if status.ComfortStatus:
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def preset_mode(self) -> str | None:
        """Preset, preferring a value written but not yet polled back."""
        if "preset_mode" in self._optimistic:
            return cast("str | None", self._optimistic["preset_mode"])
        return self._real_preset_mode

    @property
    def _real_preset_mode(self) -> str | None:
        status = self._status
        if status is None:
            return None
        modes = _live_modes(status)
        if modes is not None:
            # Frost/off is expressed as HVACMode.OFF — do not also surface away/boost.
            if modes & FROST_FLAG:
                return None
        elif _is_timer_off_like(self._timer_mode):
            return None
        if _is_boost_active(status):
            return PRESET_BOOST
        if _is_away_active(status):
            return PRESET_AWAY
        if status.EcoStartEnabled:
            return PRESET_ECO
        if getattr(status, "SetbackEnabled", None) and PRESET_SETBACK in (self.preset_modes or []):
            return PRESET_SETBACK
        return PRESET_COMFORT

    @_translate_control_errors
    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set a new target temperature.

        Uses ``SetApplianceSetpointTemperature`` — the endpoint the official app
        uses. It applies immediately and does not touch the stored schedule.
        Appliances that reject it fall back to the legacy schedule rewrite, which
        is what this integration used to do unconditionally and which Quantum
        answers with HTTP 403 (#149).
        """
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        # Clamp to the entity's own advertised limits before the first write:
        # an unclamped value would either be refused or, on appliances without
        # setpoint support, rewrite every schedule period with it (#294).
        requested = float(temperature)
        # Service calls are not held to the entity's step, so a regulator such as
        # Versatile Thermostat could still send 21.5 °C to a whole-degree QRad
        # (#366). Half-up, not round()'s half-to-even, so 21.5 and 22.5 both go up.
        step = self.target_temperature_step
        stepped = math.floor(requested / step + 0.5) * step
        clamped = min(max(stepped, self.min_temp), self.max_temp)
        if clamped != stepped:
            _LOGGER.warning(
                "Requested %.1f °C is outside the %.0f-%.0f °C range for %s; using %.1f °C",
                requested,
                self.min_temp,
                self.max_temp,
                self._appliance.FriendlyName,
                clamped,
            )
        temperature = clamped
        hub_id = self._hub.HubId
        appliance_id = self._appliance.ApplianceId
        if not self._caps.setpoint_write:
            # The library says this appliance has no dedicated setpoint endpoint, so
            # the schedule rewrite is the only path. Trying anyway would spend a
            # request on a guaranteed refusal, and the refusal path then rewrites
            # every period anyway (#199).
            _LOGGER.debug(
                "%s reports no setpoint write support; using the schedule rewrite directly",
                self._appliance.FriendlyName,
            )
            await self._api.async_set_target_temperature(hub_id, appliance_id, float(temperature))
        else:
            try:
                await self._api.async_set_appliance_setpoint(hub_id, appliance_id, float(temperature))
            except ControlRejected as err:
                # Only a refusal (403/405/501) earns the destructive path. A timeout or
                # 5xx raises plain CannotConnect and propagates, because rewriting every
                # timer period over a dropped connection would silently destroy the
                # user's schedule (#197).
                _LOGGER.warning(
                    "%s refused the dedicated setpoint endpoint (%s); rewriting its timer "
                    "schedule to %s °C instead, which overwrites every period",
                    self._appliance.FriendlyName,
                    getattr(err, "status", None) or "rejected",
                    temperature,
                )
                await self._api.async_set_target_temperature(hub_id, appliance_id, float(temperature))
        self._hold_optimistic(target_temperature=float(temperature))
        await self.coordinator.async_request_refresh()

    @_translate_control_errors
    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set HVAC mode.

        OFF → frost protection at 7 °C, which is how the official app turns a
        heater off, plus clearing boost/away. HEAT → clear frost protection and,
        when the heater was in Manual before frost engaged, re-select Manual
        (#367); otherwise restore user-timer mode for appliances an earlier
        release parked in the frost/off *timer* mode.
        """
        hub_id = self._hub.HubId
        appliance_id = self._appliance.ApplianceId
        status = self._status
        temp = sane_temperature(status.ActiveSetPointTemperature) if status else None
        if temp is None and status is not None:
            temp = sane_temperature(status.NormalTemperature)
        if temp is None:
            temp = DEFAULT_AWAY_TEMP

        if hvac_mode == HVACMode.OFF:
            if _is_boost_active(status):
                await self._api.async_set_boost(
                    hub_id,
                    appliance_id,
                    temperature=temp,
                    enable=False,
                )
            if _is_away_active(status):
                await self._api.async_set_away(
                    hub_id,
                    appliance_id,
                    temperature=temp,
                    enable=False,
                )
            await self._api.async_set_frost_protect(hub_id, appliance_id, enable=True)
            # Off is expressed as the absence of a preset, so hold that too.
            self._hold_optimistic(hvac_mode=HVACMode.OFF, preset_mode=None)
        elif hvac_mode == HVACMode.HEAT:
            restore_manual = self._pre_frost_manual if _is_frost_protect_active(status) else None
            if _is_frost_protect_active(status):
                await self._api.async_set_frost_protect(hub_id, appliance_id, enable=False)
            if restore_manual is not None:
                # Clearing frost leaves the heater in User Timer, where it ignores
                # setpoints and boost; the app leaves frost by choosing a mode, so
                # re-select the Manual it was in (#367). A 7 °C setpoint is what
                # engaged frost in the first place, so never restore the floor.
                frost_floor = float(self._caps.frost_temp)
                temperature = restore_manual if restore_manual > frost_floor else frost_floor + 1
                await self._api.async_set_manual(hub_id, appliance_id, temperature=temperature)
            elif _is_timer_off_like(self._timer_mode):
                # Legacy restore: only when the appliance reports no live mode
                # bits at all. A heater in Manual whose cached schedule still
                # says off must be left alone — writing USER_TIMER over it is
                # what converted Manual heaters to user timers (#272, #284).
                live = _live_modes(status)
                if live is None or live == 0:
                    await self._api.async_set_timer_mode(hub_id, appliance_id, TIMER_USER)
                    self._invalidate_schedules()
            self._hold_optimistic(hvac_mode=HVACMode.HEAT)

        await self.coordinator.async_request_refresh()

    @_translate_control_errors
    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Apply a climate preset (gated by appliance capabilities).

        A preset is a single mutually-exclusive state, so this engages the states the
        requested preset owns and clears the others. Previously each branch only
        *added* its own state, which made switching between two non-comfort presets a
        no-op — `eco` enabled EcoStart but left Away engaged, and because
        :attr:`preset_mode` resolves boost before away before EcoStart, the entity
        kept reporting ``away`` and nothing appeared to happen (#173).
        """
        allowed = self.preset_modes or []
        if preset_mode not in allowed and preset_mode != PRESET_COMFORT:
            _LOGGER.warning(
                "Preset %s not supported for %s (allowed: %s)",
                preset_mode,
                self._appliance.FriendlyName,
                allowed,
            )
            return

        wanted = _PRESET_STATES.get(preset_mode)
        if wanted is None:
            _LOGGER.warning("Unsupported preset mode: %s", preset_mode)
            return

        status = self._status
        # Temperature to accompany a clear. The cloud wants one on every mode write,
        # so fall back through the appliance's own setpoints before a fixed default.
        fallback_temp = sane_temperature(status.ActiveSetPointTemperature) if status else None
        if fallback_temp is None and status is not None:
            fallback_temp = sane_temperature(status.NormalTemperature)
        if fallback_temp is None:
            fallback_temp = 21.0

        hub_id = self._hub.HubId
        appliance_id = self._appliance.ApplianceId
        caps = self._caps

        # Clear first, so the appliance never holds two conflicting modes at once.
        if _MODE_BOOST not in wanted and _is_boost_active(status):
            await self._api.async_set_boost(hub_id, appliance_id, temperature=fallback_temp, enable=False)
            clear_boost_start(self.config_entry.runtime_data, appliance_id)
        if _MODE_AWAY not in wanted and _is_away_active(status):
            await self._api.async_set_away(hub_id, appliance_id, temperature=fallback_temp, enable=False)
        if _MODE_ECO_START not in wanted and status and status.EcoStartEnabled:
            await self._api.async_set_eco_start(hub_id, appliance_id, False)
        if (
            _MODE_SETBACK not in wanted
            and PRESET_SETBACK in allowed
            and status
            and getattr(status, "SetbackEnabled", None)
        ):
            await self._api.async_set_setback_temperature(
                hub_id, appliance_id, self._setback_temperature, status=SetbackStatus.INACTIVE
            )

        for state in wanted:
            if not getattr(caps, _MODE_CAPABILITY[state], True):
                _LOGGER.debug("Appliance %s does not support %s", self._appliance.FriendlyName, state)
                continue
            if state == _MODE_BOOST:
                # The 0xFF (255) sentinel means "no boost target", not 255 °C —
                # run it through the same sanity helper the read path uses, or
                # the boost write would target an impossible temperature (#294).
                boost_temp = (
                    sane_temperature(status.BoostTemperature, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX)
                    if status
                    else None
                )
                if boost_temp is None:
                    boost_temp = DEFAULT_BOOST_TEMP
                await self._api.async_set_boost(
                    hub_id,
                    appliance_id,
                    temperature=boost_temp,
                    duration_minutes=self._boost_minutes,
                    enable=True,
                )
                # The cloud sends no boost expiry, so the countdown sensor is
                # synthesised from this engage time and duration (#302).
                record_boost_start(self.config_entry.runtime_data, appliance_id, self._boost_minutes)
            elif state == _MODE_AWAY:
                away_temp = float(status.AwayTemperature) if status and status.AwayTemperature else DEFAULT_AWAY_TEMP
                # Away tops out well below the setpoint range (#174).
                away_temp = min(max(away_temp, AWAY_TEMP_MIN), AWAY_TEMP_MAX)
                await self._api.async_set_away(hub_id, appliance_id, temperature=away_temp, enable=True)
            elif state == _MODE_ECO_START:
                await self._api.async_set_eco_start(hub_id, appliance_id, True)
            elif state == _MODE_SETBACK:
                # The setback write carries the temperature too; resend the one the
                # appliance holds so engaging setback does not change it (#351).
                await self._api.async_set_setback_temperature(
                    hub_id, appliance_id, self._setback_temperature, status=SetbackStatus.ACTIVE
                )

        self._hold_optimistic(preset_mode=preset_mode)
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self) -> None:
        """Turn the entity on."""
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        """Turn the entity off."""
        await self.async_set_hvac_mode(HVACMode.OFF)
