"""Tests for the climate platform."""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.climate import (
    ATTR_PRESET_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    HVACMode,
)
from homeassistant.components.climate import (
    DOMAIN as CLIMATE_DOMAIN,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dimplex.climate import (
    _is_away_active,
    _is_boost_active,
    _is_frost_protect_active,
    _is_timer_off_like,
    _timer_mode_from_schedule,
)
from custom_components.dimplex.const import (
    ADVANCE_FLAG,
    AWAY_FLAG,
    AWAY_TEMP_MAX,
    BOOST_FLAG,
    DOMAIN,
    FROST_FLAG,
    HEAT_DEMAND_FLAGS,
    TIMER_FROST,
    TIMER_OFF,
    has_any_mode,
    sane_temperature,
)

from .const import MOCK_ENTRY_DATA


def _payload(*, boost=False, away=False, eco=False, frost=False, room=21.5, target=20, timer_mode=1, modes=None):
    hub = SimpleNamespace(HubId="hub-1")
    zone = SimpleNamespace(ZoneName="Living Room")
    appliance = SimpleNamespace(
        ApplianceId="appliance-1",
        FriendlyName="Living Room Heater",
        ApplianceModel="QM100RF",
        ApplianceType="Quantum",
        FirmwareVersion="6",
        SeriesIdentifier="G12",
    )
    if modes is None:
        modes = (BOOST_FLAG if boost else 0) | (AWAY_FLAG if away else 0) | (FROST_FLAG if frost else 0)
    status = SimpleNamespace(
        EcoStartEnabled=eco,
        ComfortStatus=True,
        RoomTemperature=room,
        ActiveSetPointTemperature=target,
        NormalTemperature=target,
        BoostTemperature=25.0,
        AwayTemperature=15.0,
        BoostDuration=30 if boost else 0,
        AwayDateTime="2026-07-01T00:00:00" if away else None,
        ApplianceModes=modes,
        OpenWindowEnabled=False,
        SetbackEnabled=False,
    )
    schedule = SimpleNamespace(TimerMode=timer_mode, TimerPeriods=[], ApplianceId="appliance-1")
    return {
        "appliances": [{"hub": hub, "zone": zone, "appliance": appliance, "status": status}],
        "hubs": [hub],
        "schedules": {"appliance-1": schedule},
    }


def _climate_entity(hass):
    for state in hass.states.async_all():
        if state.entity_id.startswith("climate."):
            return state.entity_id
    return None


@contextmanager
def _api_data(payload):
    schedules = payload.get("schedules") or {}
    schedule = schedules.get("appliance-1") or SimpleNamespace(TimerMode=1, TimerPeriods=[], ApplianceId="appliance-1")
    with (
        patch("custom_components.dimplex.DimplexApiClient.async_initialize"),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_get_status_data",
            return_value=payload,
        ),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_get_energy_for_hubs",
            return_value={"energy": {}},
        ),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_get_schedule",
            new_callable=AsyncMock,
            return_value=schedule,
        ),
    ):
        yield


def test_flag_values_match_the_library():
    """Guard against regressing to the pre-0.13.0 bit assumptions."""
    assert BOOST_FLAG == 2  # 16 is Advance
    assert AWAY_FLAG == 4  # 32 is FrostProtect


def test_boost_and_away_helpers():
    """Helper detection works for raw status namespaces and flag bits."""
    assert _is_boost_active(None) is False
    assert _is_away_active(None) is False

    # No ApplianceModes reported at all: fall back to the duration / date.
    boost = SimpleNamespace(BoostDuration=10, AwayDateTime=None)
    assert _is_boost_active(boost) is True

    away = SimpleNamespace(BoostDuration=0, AwayDateTime="2026-01-01T00:00:00")
    assert _is_away_active(away) is True

    flags = SimpleNamespace(BoostDuration=0, ApplianceModes=BOOST_FLAG | AWAY_FLAG, AwayDateTime=None)
    assert _is_boost_active(flags) is True
    assert _is_away_active(flags) is True

    # Advance (16) and FrostProtect (32) are not Boost/Away — the #163 bug.
    wrong = SimpleNamespace(BoostDuration=0, ApplianceModes=16 | 32, AwayDateTime=None)
    assert _is_boost_active(wrong) is False
    assert _is_away_active(wrong) is False

    # The mode bit wins over a stale duration / away-until date.
    stale = SimpleNamespace(BoostDuration=30, ApplianceModes=0, AwayDateTime="2026-01-01T00:00:00")
    assert _is_boost_active(stale) is False
    assert _is_away_active(stale) is False

    off = SimpleNamespace(BoostDuration=0, ApplianceModes=0, AwayDateTime="")
    assert _is_boost_active(off) is False
    assert _is_away_active(off) is False


def test_timer_mode_helpers():
    """Frost protection and off timer modes map to HVAC off-like."""
    assert _timer_mode_from_schedule(None) is None
    assert _timer_mode_from_schedule(SimpleNamespace(TimerMode=2)) == 2
    assert _is_timer_off_like(TIMER_FROST) is True
    assert _is_timer_off_like(TIMER_OFF) is True
    assert _is_timer_off_like(0) is False
    assert _is_timer_off_like(1) is False


@pytest.mark.asyncio
async def test_climate_set_temperature_and_presets(hass):
    """Climate services call the API adapter for temperature and presets."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("current_temperature") == 21.5
    assert state.attributes.get("temperature") == 20
    assert state.attributes.get("preset_mode") == "comfort"

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
        ) as set_temp,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_target_temperature",
            new_callable=AsyncMock,
        ) as rewrite_schedule,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 22.5},
            blocking=True,
        )
        set_temp.assert_awaited_once_with("hub-1", "appliance-1", 22.5)
        # The destructive schedule rewrite is only a fallback.
        rewrite_schedule.assert_not_awaited()

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ) as set_boost,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "boost"},
            blocking=True,
        )
        assert set_boost.await_count == 1
        assert set_boost.await_args.kwargs["enable"] is True
        assert set_boost.await_args.kwargs["temperature"] == 25.0

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ) as set_away,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "away"},
            blocking=True,
        )
        assert set_away.await_count == 1
        assert set_away.await_args.kwargs["enable"] is True

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_eco_start",
            new_callable=AsyncMock,
        ) as set_eco,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "eco"},
            blocking=True,
        )
        set_eco.assert_awaited_once_with("hub-1", "appliance-1", True)


def _setback_climate(hass, *, setback_enabled, eco=False):
    from custom_components.dimplex.climate import DimplexClimate

    payload = _payload(eco=eco)
    status = payload["appliances"][0]["status"]
    status.SetbackEnabled = setback_enabled
    status.SetbackTemperature = 17.5
    coordinator = SimpleNamespace(data=payload, async_request_refresh=AsyncMock())
    api = SimpleNamespace(async_set_setback_temperature=AsyncMock(), async_set_eco_start=AsyncMock())
    config_entry = SimpleNamespace(entry_id="test", runtime_data=SimpleNamespace(), options={})
    climate = DimplexClimate(coordinator, config_entry, payload["appliances"][0], api)
    climate.hass = hass
    return climate, api


@pytest.mark.asyncio
async def test_setback_preset_engages_setback_at_the_held_target(hass):
    """The setback preset switches setback on without changing its target (#351)."""
    from dimplex_controller import SetbackStatus

    climate, api = _setback_climate(hass, setback_enabled=False, eco=True)
    assert "setback" in climate.preset_modes
    assert climate.preset_mode == "eco"

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_preset_mode("setback")

    # Presets are exclusive, so EcoStart is cleared first (#173).
    api.async_set_eco_start.assert_awaited_once_with("hub-1", "appliance-1", False)
    api.async_set_setback_temperature.assert_awaited_once_with(
        "hub-1", "appliance-1", 17.5, status=SetbackStatus.ACTIVE
    )
    assert climate.preset_mode == "setback"


@pytest.mark.asyncio
async def test_leaving_the_setback_preset_switches_setback_off(hass):
    """Comfort clears an active setback, which nothing in HA could do before (#351)."""
    from dimplex_controller import SetbackStatus

    climate, api = _setback_climate(hass, setback_enabled=True)
    assert climate.preset_mode == "setback"

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_preset_mode("comfort")

    api.async_set_setback_temperature.assert_awaited_once_with(
        "hub-1", "appliance-1", 17.5, status=SetbackStatus.INACTIVE
    )


@pytest.mark.asyncio
async def test_climate_set_temperature_clamps_to_the_entity_limits(hass):
    """An out-of-range setpoint is clamped to min/max before the first write (#294).

    Home Assistant's own service layer rejects an out-of-range temperature
    first, so the clamp is exercised at entity level: defence in depth for
    any caller that bypasses the service validation.
    """
    from unittest.mock import AsyncMock

    from custom_components.dimplex.climate import DimplexClimate

    row = _payload()["appliances"][0]
    coordinator = SimpleNamespace(data=_payload(), async_request_refresh=AsyncMock())
    api = SimpleNamespace(async_set_appliance_setpoint=AsyncMock(), async_set_target_temperature=AsyncMock())
    config_entry = SimpleNamespace(entry_id="test", runtime_data=SimpleNamespace(), options={})
    climate = DimplexClimate(coordinator, config_entry, row, api)
    climate.hass = hass

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_temperature(temperature=45)

    api.async_set_appliance_setpoint.assert_awaited_once_with("hub-1", "appliance-1", 30.0)
    api.async_set_target_temperature.assert_not_awaited()


def _stepped_climate(hass, appliance_type, model):
    from unittest.mock import AsyncMock

    from custom_components.dimplex.climate import DimplexClimate

    payload = _payload()
    payload["appliances"][0]["appliance"].ApplianceType = appliance_type
    payload["appliances"][0]["appliance"].ApplianceModel = model
    coordinator = SimpleNamespace(data=payload, async_request_refresh=AsyncMock())
    api = SimpleNamespace(async_set_appliance_setpoint=AsyncMock(), async_set_target_temperature=AsyncMock())
    config_entry = SimpleNamespace(entry_id="test", runtime_data=SimpleNamespace(), options={})
    climate = DimplexClimate(coordinator, config_entry, payload["appliances"][0], api)
    climate.hass = hass
    return climate, api


@pytest.mark.asyncio
@pytest.mark.parametrize(("requested", "written"), [(21.5, 22.0), (22.5, 23.0), (21.4, 21.0)])
async def test_qrad_targets_move_in_whole_degrees(hass, requested, written):
    """QRad steps and writes whole degrees, as the official app's picker does (#366)."""
    climate, api = _stepped_climate(hass, "QRad", "QRAD200E")
    assert climate.target_temperature_step == 1.0

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_temperature(temperature=requested)

    api.async_set_appliance_setpoint.assert_awaited_once_with("hub-1", "appliance-1", written)


@pytest.mark.asyncio
async def test_other_families_keep_half_degrees(hass):
    """Non-QRad heaters keep the 0.5 °C step (#366)."""
    climate, api = _stepped_climate(hass, "Quantum", "QM100RF")
    assert climate.target_temperature_step == 0.5

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_temperature(temperature=21.5)

    api.async_set_appliance_setpoint.assert_awaited_once_with("hub-1", "appliance-1", 21.5)
    """A BoostTemperature of 255 (no target) falls back to the default boost temp (#294)."""
    from custom_components.dimplex.climate import DEFAULT_BOOST_TEMP

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()
    payload["appliances"][0]["status"].BoostTemperature = 255

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ) as set_boost,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "boost"},
            blocking=True,
        )
        assert set_boost.await_count == 1
        assert set_boost.await_args.kwargs["temperature"] == DEFAULT_BOOST_TEMP


@pytest.mark.asyncio
async def test_climate_boost_preset_records_the_engage_time(hass):
    """A preset boost starts the countdown sensor's engage record (#302)."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "boost"},
            blocking=True,
        )

    record = config_entry.runtime_data.boost_starts.get("appliance-1")
    assert record is not None
    assert record["duration_minutes"] == 60

    # Leaving boost clears the record, so the countdown retires to unknown.
    # Simulate the cloud having engaged the boost in between.
    payload["appliances"][0]["status"].BoostDuration = 30
    payload["appliances"][0]["status"].ApplianceModes = BOOST_FLAG
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "comfort"},
            blocking=True,
        )

    assert "appliance-1" not in config_entry.runtime_data.boost_starts


@pytest.mark.asyncio
async def test_climate_comfort_clears_modes(hass):
    """Comfort preset clears boost, away, and eco when active."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(boost=True, away=True, eco=True)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state.attributes.get("preset_mode") == "boost"

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ) as set_boost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ) as set_away,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_eco_start",
            new_callable=AsyncMock,
        ) as set_eco,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "comfort"},
            blocking=True,
        )
        assert set_boost.await_count == 1
        assert set_boost.await_args.kwargs["enable"] is False
        assert set_away.await_count == 1
        assert set_away.await_args.kwargs["enable"] is False
        set_eco.assert_awaited_once_with("hub-1", "appliance-1", False)


@pytest.mark.asyncio
async def test_climate_turn_off_clears_boost_and_away(hass):
    """Turning climate off clears boost/away and engages frost protection."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(boost=True, away=True)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ) as set_boost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ) as set_away,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
        ) as set_frost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_timer_mode",
            new_callable=AsyncMock,
        ) as set_timer,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        assert set_boost.await_count == 1
        assert set_away.await_count == 1
        set_frost.assert_awaited_once_with("hub-1", "appliance-1", enable=True)
        # No schedule write — SetTimerMode is what Quantum answers with 403.
        set_timer.assert_not_awaited()


@pytest.mark.asyncio
async def test_climate_frost_timer_reports_hvac_off(hass):
    """A frost/off schedule with no live modes still surfaces as HVAC off (issue #149).

    The schedule is only authoritative when the appliance reports no
    ApplianceModes at all (#283); with live bits present they win instead.
    """
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(timer_mode=2, modes=None)
    payload["appliances"][0]["status"].ApplianceModes = None

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "off"
    assert state.attributes.get("hvac_action") == "off"
    assert state.attributes.get("preset_mode") is None


@pytest.mark.asyncio
async def test_live_modes_win_over_a_stale_off_like_schedule(hass):
    """A Manual heater with a cached off-like schedule reports heat, not off (#283).

    Fixture: live ECO bit (64, what QRAD firmware 28 reports for Manual) with a
    frost-protection schedule left behind. The old code read the schedule as
    "off" while the heater heated; the mode, action and preset must now agree
    on heat.
    """
    from custom_components.dimplex.const import ECO_FLAG

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(modes=ECO_FLAG, timer_mode=2)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "heat"
    assert state.attributes.get("hvac_action") != "off"
    assert state.attributes.get("preset_mode") is not None


@pytest.mark.asyncio
async def test_climate_manual_timer_reports_heat(hass):
    """Manual/user timer modes report HVAC heat when status is present."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(timer_mode=1)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "heat"


def test_sane_temperature_drops_sentinel():
    """0xFF (255) sentinel and junk map to None; real values pass through unchanged."""
    assert sane_temperature(255) is None
    assert sane_temperature(255.0) is None
    assert sane_temperature(300) is None
    assert sane_temperature("255") is None
    assert sane_temperature(None) is None
    assert sane_temperature("") is None
    assert sane_temperature("nan-ish") is None
    # Valid readings are returned as float.
    assert sane_temperature(21.5) == 21.5
    assert sane_temperature(7) == 7.0
    assert sane_temperature("20") == 20.0


def test_sane_temperature_rejects_out_of_physical_range():
    """A glitch like 200 °C is discarded, not surfaced on the climate card (#251).

    Before #251 only the 0xFF (255) sentinel was filtered, so any other
    out-of-band value reached the entity verbatim.
    """
    from custom_components.dimplex.const import (
        PHYSICAL_TEMP_MAX,
        PHYSICAL_TEMP_MIN,
    )

    # Physically impossible indoor readings -> None.
    assert sane_temperature(200) is None
    assert sane_temperature(-100) is None
    # Genuine ambient readings outside the 7-30 setpoint band still pass on the
    # default (wide physical) band — a cold hallway or a hot conservatory.
    assert sane_temperature(-5) == -5.0
    assert sane_temperature(45) == 45.0
    # The physical band edges are inclusive.
    assert sane_temperature(PHYSICAL_TEMP_MIN) == PHYSICAL_TEMP_MIN
    assert sane_temperature(PHYSICAL_TEMP_MAX) == PHYSICAL_TEMP_MAX


def test_sane_temperature_tight_setpoint_band():
    """A setpoint read uses the narrower 7-30 band passed by the caller."""
    from custom_components.dimplex.const import SETPOINT_TEMP_MAX, SETPOINT_TEMP_MIN

    # 50 °C is physically plausible as an ambient reading but not a valid setpoint.
    assert sane_temperature(50, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) is None
    assert sane_temperature(5, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) is None
    # In-band setpoints pass, edges inclusive.
    assert sane_temperature(21, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) == 21.0
    assert sane_temperature(SETPOINT_TEMP_MIN, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) == SETPOINT_TEMP_MIN
    assert sane_temperature(SETPOINT_TEMP_MAX, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) == SETPOINT_TEMP_MAX
    # The sentinel is still caught first, regardless of band.
    assert sane_temperature(255, lo=SETPOINT_TEMP_MIN, hi=SETPOINT_TEMP_MAX) is None


def test_has_any_mode():
    """Mode-bit helper tolerates missing / unparseable ApplianceModes."""
    assert has_any_mode(SimpleNamespace(ApplianceModes=BOOST_FLAG), HEAT_DEMAND_FLAGS) is True
    assert has_any_mode(SimpleNamespace(ApplianceModes=ADVANCE_FLAG), HEAT_DEMAND_FLAGS) is True
    assert has_any_mode(SimpleNamespace(ApplianceModes=AWAY_FLAG), HEAT_DEMAND_FLAGS) is False
    assert has_any_mode(SimpleNamespace(ApplianceModes=None), HEAT_DEMAND_FLAGS) is False
    assert has_any_mode(SimpleNamespace(ApplianceModes="junk"), HEAT_DEMAND_FLAGS) is False
    assert has_any_mode(SimpleNamespace(), HEAT_DEMAND_FLAGS) is False
    assert has_any_mode(None, HEAT_DEMAND_FLAGS) is False
    assert has_any_mode(SimpleNamespace(ApplianceModes=BOOST_FLAG), 0) is False


@pytest.mark.asyncio
async def test_climate_target_temperature_ignores_sentinel(hass):
    """A 255 ActiveSetPointTemperature must not surface as a 255 °C target (issue: sentinel)."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    # Mirror the live QM100RF idle/EcoStart reading: active setpoint 255, no normal temp.
    payload = _payload(eco=True, target=255)
    payload["appliances"][0]["status"].NormalTemperature = None

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("temperature") is None

    # The target-temperature sensor must also drop the sentinel.
    sensor_state = None
    for candidate in hass.states.async_all():
        if candidate.entity_id.startswith("sensor.") and "target_temperature" in candidate.entity_id:
            sensor_state = candidate
            break
    assert sensor_state is not None
    assert sensor_state.state in ("unknown", "unavailable")


@pytest.mark.asyncio
async def test_climate_target_temperature_falls_back_past_sentinel(hass):
    """When the active setpoint is the sentinel, fall back to a real normal temp."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(timer_mode=1, target=20)
    payload["appliances"][0]["status"].ActiveSetPointTemperature = 255

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("temperature") == 20


@pytest.mark.asyncio
async def test_climate_control_error_surfaces_homeassistant_error(hass):
    """A rejected control call (e.g. Quantum 403) becomes a clean error, not a 500 (#149)."""
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.dimplex.api import CannotConnect

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(timer_mode=1)  # heat, no boost/away -> turn off goes straight to frost protect

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
            side_effect=CannotConnect("403"),
        ),
        _api_data(payload),
        pytest.raises(HomeAssistantError),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )


def test_frost_protect_helper():
    """Frost protection is read from the mode bit, not the timer mode."""
    assert _is_frost_protect_active(None) is False
    assert _is_frost_protect_active(SimpleNamespace(ApplianceModes=FROST_FLAG)) is True
    assert _is_frost_protect_active(SimpleNamespace(ApplianceModes=BOOST_FLAG)) is False
    assert _is_frost_protect_active(SimpleNamespace(ApplianceModes=None)) is False
    assert _is_frost_protect_active(SimpleNamespace()) is False


@pytest.mark.asyncio
async def test_climate_frost_mode_bit_reports_hvac_off(hass):
    """The FrostProtect mode bit alone means off, with no schedule read needed."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    # Timer mode is a normal user timer — only the mode bit says "off".
    payload = _payload(frost=True, timer_mode=1)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "off"
    assert state.attributes.get("hvac_action") == "off"
    assert state.attributes.get("preset_mode") is None


@pytest.mark.asyncio
async def test_climate_turn_on_clears_frost_protection(hass):
    """Turning on clears the frost mode rather than only rewriting the schedule."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(frost=True, timer_mode=1)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
        ) as set_frost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_timer_mode",
            new_callable=AsyncMock,
        ) as set_timer,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        set_frost.assert_awaited_once_with("hub-1", "appliance-1", enable=False)
        set_timer.assert_not_awaited()


@pytest.mark.asyncio
async def test_climate_turn_on_restores_legacy_frost_timer_mode(hass):
    """Appliances parked in the frost/off timer mode by older releases recover."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(timer_mode=TIMER_FROST)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
        ) as set_frost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_timer_mode",
            new_callable=AsyncMock,
        ) as set_timer,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        # Mode bit is clear, so only the legacy schedule needs restoring.
        set_frost.assert_not_awaited()
        set_timer.assert_awaited_once_with("hub-1", "appliance-1", 0)


@pytest.mark.asyncio
async def test_climate_turn_on_leaves_a_live_manual_mode_alone(hass):
    """Pressing "heat" must not overwrite live Manual with User Timer (#284).

    Fixture: live MANUAL bit with a stale off-like schedule — the heater the
    app shows as Manual. The old code rewrote the schedule to USER_TIMER on
    every turn-on, which is the integration's half of the #272 "returns to
    User Timer" symptom.
    """
    from custom_components.dimplex.const import MANUAL_FLAG

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(modes=MANUAL_FLAG, timer_mode=TIMER_FROST)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
        ) as set_frost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_timer_mode",
            new_callable=AsyncMock,
        ) as set_timer,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        set_frost.assert_not_awaited()
        set_timer.assert_not_awaited()


def _frost_cycle_climate(hass, pre_frost_modes, pre_frost_setpoint=20.0):
    """A climate entity that saw ``pre_frost_modes`` and then a frost frame."""
    from unittest.mock import AsyncMock

    from custom_components.dimplex.climate import DimplexClimate

    payload = _payload(modes=pre_frost_modes, target=pre_frost_setpoint)
    row = payload["appliances"][0]
    coordinator = SimpleNamespace(data=payload, async_request_refresh=AsyncMock())
    api = SimpleNamespace(
        async_set_frost_protect=AsyncMock(), async_set_manual=AsyncMock(), async_set_timer_mode=AsyncMock()
    )
    config_entry = SimpleNamespace(entry_id="test", runtime_data=SimpleNamespace(), options={})
    climate = DimplexClimate(coordinator, config_entry, row, api)
    climate.hass = hass
    # The cloud engages frost protection (bit 32) and reports its 7 °C floor.
    row["status"].ApplianceModes = FROST_FLAG
    row["status"].ActiveSetPointTemperature = 7.0
    with patch.object(climate, "async_write_ha_state"):
        climate._handle_coordinator_update()
    return climate, api


@pytest.mark.asyncio
@pytest.mark.parametrize("manual_modes", [128, 64])
async def test_turn_on_from_frost_restores_manual(hass, manual_modes):
    """Leaving frost re-selects the Manual hold it interrupted (#367).

    Clearing frost alone drops a QRAD into User Timer, where it ignores every
    setpoint and boost. 64 is firmware 28's Manual (#346).
    """
    climate, api = _frost_cycle_climate(hass, manual_modes, pre_frost_setpoint=19.0)

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_hvac_mode(HVACMode.HEAT)

    api.async_set_frost_protect.assert_awaited_once_with("hub-1", "appliance-1", enable=False)
    api.async_set_manual.assert_awaited_once_with("hub-1", "appliance-1", temperature=19.0)
    api.async_set_timer_mode.assert_not_awaited()


@pytest.mark.asyncio
async def test_turn_on_from_frost_never_restores_the_frost_floor(hass):
    """A 7 °C Manual setpoint engaged frost, so it is restored as 8 °C (#367)."""
    climate, api = _frost_cycle_climate(hass, 64, pre_frost_setpoint=7.0)

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_hvac_mode(HVACMode.HEAT)

    api.async_set_manual.assert_awaited_once_with("hub-1", "appliance-1", temperature=8.0)


@pytest.mark.asyncio
async def test_turn_on_from_frost_leaves_a_timer_heater_on_its_timer(hass):
    """A heater that was on User Timer before frost only has frost cleared (#367)."""
    climate, api = _frost_cycle_climate(hass, 1)

    with patch.object(climate, "async_write_ha_state"):
        await climate.async_set_hvac_mode(HVACMode.HEAT)

    api.async_set_frost_protect.assert_awaited_once_with("hub-1", "appliance-1", enable=False)
    api.async_set_manual.assert_not_awaited()
    """An appliance that *refuses* the dedicated setpoint still gets its target."""
    from custom_components.dimplex.api import ControlRejected

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
            side_effect=ControlRejected("Forbidden", status=403),
        ) as set_point,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_target_temperature",
            new_callable=AsyncMock,
        ) as rewrite_schedule,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 19.0},
            blocking=True,
        )
        set_point.assert_awaited_once()
        rewrite_schedule.assert_awaited_once_with("hub-1", "appliance-1", 19.0)


@pytest.mark.asyncio
async def test_climate_set_temperature_does_not_rewrite_schedule_on_transient_error(hass):
    """A timeout or 5xx must never trigger the destructive schedule rewrite (#197).

    ``async_set_target_temperature`` overwrites *every* period of the appliance's
    timer schedule. Before #197 it ran for any ``CannotConnect``, so a single dropped
    connection while nudging the target destroyed the user's schedule silently.
    """
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.dimplex.api import CannotConnect

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
            side_effect=CannotConnect("timed out"),
        ) as set_point,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_target_temperature",
            new_callable=AsyncMock,
        ) as rewrite_schedule,
        _api_data(payload),
        pytest.raises(HomeAssistantError, match="Could not reach the Dimplex cloud"),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 19.0},
            blocking=True,
        )

    set_point.assert_awaited_once()
    rewrite_schedule.assert_not_awaited()


@pytest.mark.asyncio
async def test_climate_temperature_limits_come_from_capabilities(hass):
    """min/max temp follow the cloud's own 7-30 °C range, not a hard-coded 5.0."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("min_temp") == 7.0
    assert state.attributes.get("max_temp") == 30.0


@pytest.mark.asyncio
async def test_a_setpoint_incapable_appliance_skips_the_dedicated_endpoint(hass):
    """An appliance the library marks ``setpoint_write=False`` gets no wasted request.

    The dedicated endpoint is guaranteed to be refused for these, and the refusal
    path rewrites every timer period anyway — so asking first costs a round trip and
    produces a misleading "refused" warning in the log (#199).
    """
    from custom_components.dimplex.capabilities import LocalCapabilities

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()
    no_setpoint = LocalCapabilities(setpoint_write=False)

    with (
        _api_data(payload),
        patch("custom_components.dimplex.climate.capabilities_for_row", return_value=no_setpoint),
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    assert entity_id is not None

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
        ) as set_point,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_target_temperature",
            new_callable=AsyncMock,
        ) as rewrite_schedule,
        patch("custom_components.dimplex.climate.capabilities_for_row", return_value=no_setpoint),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 19.0},
            blocking=True,
        )

    set_point.assert_not_awaited()
    rewrite_schedule.assert_awaited_once_with("hub-1", "appliance-1", 19.0)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("payload_kwargs", "preset", "expect_boost_enable", "expect_away_enable", "expect_eco"),
    [
        # away -> eco: the reported no-op. Away must be cleared, EcoStart enabled.
        ({"away": True}, "eco", None, False, True),
        # away -> boost
        ({"away": True}, "boost", True, False, None),
        # boost -> away
        ({"boost": True}, "boost_to_away", None, None, None),
        # eco -> boost: EcoStart must be turned off, not left on underneath.
        ({"eco": True}, "boost", True, None, False),
    ],
)
async def test_preset_switch_clears_the_previous_preset(
    hass, payload_kwargs, preset, expect_boost_enable, expect_away_enable, expect_eco
):
    """Selecting a preset establishes it outright rather than layering onto the last (#173)."""
    if preset == "boost_to_away":
        preset = "away"
        expect_boost_enable, expect_away_enable = False, True

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(**payload_kwargs)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ) as set_boost,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ) as set_away,
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_eco_start",
            new_callable=AsyncMock,
        ) as set_eco,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: preset},
            blocking=True,
        )

    for mock, expected, name in (
        (set_boost, expect_boost_enable, "boost"),
        (set_away, expect_away_enable, "away"),
    ):
        if expected is None:
            assert mock.await_count == 0, f"{name} should not have been written"
        else:
            assert mock.await_count == 1, f"{name} should have been written once"
            assert mock.await_args.kwargs["enable"] is expected

    if expect_eco is None:
        assert set_eco.await_count == 0
    else:
        set_eco.assert_awaited_once_with("hub-1", "appliance-1", expect_eco)


@pytest.mark.asyncio
async def test_away_preset_clamps_to_the_away_ceiling(hass):
    """The away preset must not replay an out-of-range AwayTemperature (#174)."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload()
    # An appliance reporting an Away target above the ceiling — the cloud would
    # reduce it silently, so send what will actually be applied.
    payload["appliances"][0]["status"].AwayTemperature = 25.0

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_away",
            new_callable=AsyncMock,
        ) as set_away,
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "away"},
            blocking=True,
        )

    assert set_away.await_args.kwargs["temperature"] == AWAY_TEMP_MAX == 18.0


@pytest.mark.asyncio
async def test_climate_current_temperature_ignores_sentinel(hass):
    """A 255 RoomTemperature must not surface as 255 °C on the thermostat card.

    ``current_temperature`` was the one temperature read that skipped
    ``sane_temperature()``, so when the cloud reported its 0xFF "no value" sentinel
    the card showed 255 °C and the recorder stored it in history.
    """
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    payload = _payload(room=255)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes.get("current_temperature") is None

    # The room-temperature sensor already filtered it; both must agree.
    sensor_state = next(
        (
            candidate
            for candidate in hass.states.async_all()
            if candidate.entity_id.startswith("sensor.") and "room_temperature" in candidate.entity_id
        ),
        None,
    )
    assert sensor_state is not None
    assert sensor_state.state in ("unknown", "unavailable")


@pytest.mark.asyncio
async def test_climate_current_temperature_passes_real_readings(hass):
    """The sentinel filter must not swallow legitimate temperatures."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    with _api_data(_payload(room=19.5)):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get(_climate_entity(hass))
    assert state is not None
    assert state.attributes.get("current_temperature") == 19.5


# ── optimistic state (#198) ─────────────────────────────────────
#
# The cloud takes time to reflect a write and async_request_refresh is debounced,
# so the poll immediately after a write still carries the old value. Without
# optimistic state the UI reverted and corrected itself a poll later — the
# "my change didn't take" report.


async def _setup_climate(hass, payload):
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    with _api_data(payload):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    return config_entry, _climate_entity(hass)


def _coordinator(hass, config_entry):
    return config_entry.runtime_data.status


@pytest.mark.asyncio
async def test_temperature_write_is_visible_before_the_cloud_confirms_it(hass):
    """A written target shows immediately even though the poll still reports the old one."""
    payload = _payload(target=20)
    config_entry, entity_id = await _setup_climate(hass, payload)
    assert hass.states.get(entity_id).attributes.get("temperature") == 20

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 22.5},
            blocking=True,
        )
        await hass.async_block_till_done()

    # The payload still reports 20 °C, so this is the optimistic value.
    assert hass.states.get(entity_id).attributes.get("temperature") == 22.5
    assert _coordinator(hass, config_entry).data is payload


@pytest.mark.asyncio
async def test_optimistic_target_is_released_once_the_cloud_agrees(hass):
    """Once a poll reports the written value the entity defers to the poll again."""
    payload = _payload(target=20)
    config_entry, entity_id = await _setup_climate(hass, payload)
    status = payload["appliances"][0]["status"]

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 22.5},
            blocking=True,
        )

    coordinator = _coordinator(hass, config_entry)

    # The cloud catches up: the held value is confirmed and released.
    status.ActiveSetPointTemperature = 22.5
    status.NormalTemperature = 22.5
    coordinator.async_set_updated_data(payload)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes.get("temperature") == 22.5

    # A later poll is now believed verbatim — proof the override is gone.
    status.ActiveSetPointTemperature = 20
    status.NormalTemperature = 20
    coordinator.async_set_updated_data(payload)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).attributes.get("temperature") == 20


@pytest.mark.asyncio
async def test_optimistic_target_expires_when_it_is_never_confirmed(hass):
    """A write the appliance never adopts must not be shown forever.

    The cloud reduces an out-of-range Away target and can ignore a control
    outright, so a held value needs a bound — after it, the entity reports what
    the appliance actually says.
    """
    payload = _payload(target=20)
    config_entry, entity_id = await _setup_climate(hass, payload)

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 22.5},
            blocking=True,
        )

    coordinator = _coordinator(hass, config_entry)
    for _ in range(3):
        coordinator.async_set_updated_data(payload)
        await hass.async_block_till_done()

    assert hass.states.get(entity_id).attributes.get("temperature") == 20


@pytest.mark.asyncio
async def test_preset_write_is_visible_before_the_cloud_confirms_it(hass):
    """Selecting a preset shows at once rather than after the confirming poll."""
    payload = _payload()  # comfort
    _, entity_id = await _setup_climate(hass, payload)
    assert hass.states.get(entity_id).attributes.get("preset_mode") == "comfort"

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_boost",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "boost"},
            blocking=True,
        )
        await hass.async_block_till_done()

    # The payload carries no boost bit yet, so this is the optimistic value.
    assert hass.states.get(entity_id).attributes.get("preset_mode") == "boost"


@pytest.mark.asyncio
async def test_turn_off_is_visible_before_the_cloud_confirms_it(hass):
    """Turning off shows as off at once, with no preset left showing."""
    payload = _payload(timer_mode=1)  # heat
    _, entity_id = await _setup_climate(hass, payload)
    assert hass.states.get(entity_id).state == "heat"

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_frost_protect",
            new_callable=AsyncMock,
        ),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state.state == "off"
    assert state.attributes.get("preset_mode") is None


@pytest.mark.asyncio
async def test_no_optimistic_state_is_held_after_a_failed_write(hass):
    """A write that raises must not leave an optimistic value behind."""
    from homeassistant.exceptions import HomeAssistantError

    from custom_components.dimplex.api import CannotConnect

    payload = _payload(target=20)
    _, entity_id = await _setup_climate(hass, payload)

    with (
        patch(
            "custom_components.dimplex.DimplexApiClient.async_set_appliance_setpoint",
            new_callable=AsyncMock,
            side_effect=CannotConnect("timed out"),
        ),
        _api_data(payload),
        pytest.raises(HomeAssistantError),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: 22.5},
            blocking=True,
        )

    assert hass.states.get(entity_id).attributes.get("temperature") == 20


@pytest.mark.asyncio
async def test_boost_duration_falls_back_to_the_appliance_default(hass):
    """With no option set, the capability matrix's own default is used, not a constant.

    `default_boost_minutes` was one of the values the integration copied and then
    never read (#199).
    """
    from custom_components.dimplex.capabilities import LocalCapabilities

    payload = _payload()
    caps = LocalCapabilities(default_boost_minutes=120)

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    with (
        _api_data(payload),
        patch("custom_components.dimplex.climate.capabilities_for_row", return_value=caps),
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    entity_id = _climate_entity(hass)
    with (
        patch("custom_components.dimplex.DimplexApiClient.async_set_boost", new_callable=AsyncMock) as set_boost,
        patch("custom_components.dimplex.climate.capabilities_for_row", return_value=caps),
        _api_data(payload),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_PRESET_MODE: "boost"},
            blocking=True,
        )

    assert set_boost.await_args.kwargs["duration_minutes"] == 120


# ---------------------------------------------------------------------------
# Remaining helper and property branches
# ---------------------------------------------------------------------------


def _bare_entity(*, status=None, schedule=None, options=None, boost_minutes=None):
    """Build a climate entity without the full integration, for property tests."""
    from custom_components.dimplex.climate import DimplexClimate

    appliance = SimpleNamespace(ApplianceId="appliance-1", FriendlyName="Living Room Heater")
    row = {
        "appliance": appliance,
        "hub": SimpleNamespace(HubId="hub-1"),
        "zone": SimpleNamespace(ZoneName="Living Room"),
        "status": status,
    }
    entity = object.__new__(DimplexClimate)
    entity.coordinator = SimpleNamespace(
        data={
            "appliances": [row],
            "schedules": {"appliance-1": schedule} if schedule is not None else {},
        },
        async_request_refresh=AsyncMock(),
    )
    entity._appliance = appliance
    entity._hub = row["hub"]
    entity._product = None
    entity._optimistic = {}
    entity._optimistic_updates_left = 0
    entity._api = AsyncMock()
    entity.config_entry = SimpleNamespace(
        entry_id="test",
        runtime_data=SimpleNamespace(boost_minutes=boost_minutes or {}),
        options=options or {},
    )
    entity.async_write_ha_state = lambda: None
    entity._hold_optimistic = lambda **fields: None
    return entity


def _status(**overrides):
    """A minimal status namespace with the fields the climate properties read."""
    values = {
        "ApplianceModes": 0,
        "BoostDuration": 0,
        "AwayDateTime": None,
        "EcoStartEnabled": False,
        "RoomTemperature": 20.0,
        "ActiveSetPointTemperature": 20.0,
        "NormalTemperature": 20.0,
        "BoostTemperature": 25.0,
        "AwayTemperature": 15.0,
        "ComfortStatus": False,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_mode_helpers_tolerate_unparseable_values():
    """A non-numeric mode field or timer mode is "unknown", not a crash."""
    assert _is_boost_active(SimpleNamespace(ApplianceModes="not-a-number", BoostDuration=0)) is False
    assert _is_away_active(SimpleNamespace(ApplianceModes="not-a-number", AwayDateTime=None)) is False
    assert _is_frost_protect_active(SimpleNamespace(ApplianceModes="not-a-number")) is False
    assert _timer_mode_from_schedule(SimpleNamespace(TimerMode="weekly")) is None
    assert _timer_mode_from_schedule(SimpleNamespace()) is None


def test_mode_helpers_prefer_the_library_property():
    """A library model that exposes the active property is believed over raw bits."""

    class BoostStatus:
        ApplianceModes = 0
        BoostDuration = 0

        @property
        def is_boost_active(self):
            return True

    class AwayStatus:
        ApplianceModes = 0
        AwayDateTime = None

        @property
        def is_away_active(self):
            return True

    class FrostStatus:
        ApplianceModes = 0

        @property
        def is_frost_protect_active(self):
            return True

    assert _is_boost_active(BoostStatus()) is True
    assert _is_away_active(AwayStatus()) is True
    assert _is_frost_protect_active(FrostStatus()) is True


def test_live_modes_tolerates_missing_and_unparseable_values():
    """``_live_modes`` reports None when there is nothing usable to read."""
    from custom_components.dimplex.climate import _live_modes

    assert _live_modes(None) is None
    assert _live_modes(SimpleNamespace(ApplianceModes=None)) is None
    assert _live_modes(SimpleNamespace(ApplianceModes="manual")) is None
    assert _live_modes(SimpleNamespace(ApplianceModes=3)) == 3


def test_climate_properties_are_safe_without_a_status():
    """A missing status frame yields sensible defaults instead of raising."""
    from homeassistant.components.climate import HVACAction, HVACMode

    entity = _bare_entity(status=None)

    assert entity.current_temperature is None
    assert entity.target_temperature is None
    assert entity.hvac_mode is HVACMode.OFF
    assert entity.hvac_action is HVACAction.OFF
    assert entity.preset_mode is None


def test_hvac_action_is_idle_when_not_calling_for_heat():
    """A live heater that is not calling for heat reports idle."""
    from homeassistant.components.climate import HVACAction

    entity = _bare_entity(status=_status(ComfortStatus=False))

    assert entity.hvac_action is HVACAction.IDLE


def test_hvac_mode_falls_back_to_the_cached_schedule_without_live_modes():
    """Legacy appliances without mode bits read heat unless both temperatures are absent."""
    from homeassistant.components.climate import HVACMode

    heat = _bare_entity(
        status=SimpleNamespace(ApplianceModes=None, RoomTemperature=20.0, ActiveSetPointTemperature=20.0),
        schedule=SimpleNamespace(TimerMode=1),
    )
    off = _bare_entity(
        status=SimpleNamespace(ApplianceModes=None, RoomTemperature=None, ActiveSetPointTemperature=None),
        schedule=SimpleNamespace(TimerMode=1),
    )

    assert heat.hvac_mode is HVACMode.HEAT
    assert off.hvac_mode is HVACMode.OFF


def test_boost_minutes_falls_back_when_the_option_is_unusable():
    """A non-numeric boost option does not break the preset write."""
    from custom_components.dimplex.climate import DEFAULT_BOOST_MINUTES

    entity = _bare_entity(status=_status(), options={"boost_duration": "not-a-number"})

    assert entity._boost_minutes == DEFAULT_BOOST_MINUTES


@pytest.mark.asyncio
async def test_set_temperature_without_a_value_is_a_no_op():
    """A service call carrying no temperature returns before any write."""
    entity = _bare_entity(status=_status())

    await entity.async_set_temperature()

    entity._api.async_set_appliance_setpoint.assert_not_awaited()
    entity._api.async_set_target_temperature.assert_not_awaited()


@pytest.mark.asyncio
async def test_hvac_mode_uses_the_normal_temperature_when_the_setpoint_is_missing():
    """A write still carries a temperature when the active setpoint is absent."""
    from homeassistant.components.climate import HVACMode

    entity = _bare_entity(
        status=_status(ActiveSetPointTemperature=None, NormalTemperature=19.0),
        schedule=SimpleNamespace(TimerMode=1),
    )

    await entity.async_set_hvac_mode(HVACMode.HEAT)

    entity.coordinator.async_request_refresh.assert_awaited_once()


@pytest.mark.asyncio
async def test_hvac_mode_off_uses_the_default_when_no_temperature_is_known():
    """Turning off with no temperatures at all falls back to the away default."""
    from homeassistant.components.climate import HVACMode

    entity = _bare_entity(
        status=_status(ActiveSetPointTemperature=None, NormalTemperature=None),
        schedule=SimpleNamespace(TimerMode=1),
    )

    await entity.async_set_hvac_mode(HVACMode.OFF)

    entity._api.async_set_frost_protect.assert_awaited_once()


@pytest.mark.asyncio
async def test_preset_not_offered_is_refused(hass, caplog):
    """A preset the appliance does not advertise is logged and skipped."""
    import logging

    from custom_components.dimplex.capabilities import LocalCapabilities

    entity = _bare_entity(status=_status())
    caps = LocalCapabilities(boost=False)

    with (
        caplog.at_level(logging.WARNING, logger="custom_components.dimplex.climate"),
        patch("custom_components.dimplex.climate.capabilities_for_row", return_value=caps),
    ):
        await entity.async_set_preset_mode("boost")

    assert "not supported for Living Room Heater" in caplog.text
    entity._api.async_set_boost.assert_not_awaited()


@pytest.mark.asyncio
async def test_unknown_preset_mode_is_refused(caplog):
    """A preset that is advertised but unknown is logged and skipped."""
    import logging
    from unittest.mock import PropertyMock

    from custom_components.dimplex.climate import DimplexClimate

    entity = _bare_entity(status=_status())

    with (
        caplog.at_level(logging.WARNING, logger="custom_components.dimplex.climate"),
        patch.object(DimplexClimate, "preset_modes", new_callable=PropertyMock, return_value=["nonsense"]),
    ):
        await entity.async_set_preset_mode("nonsense")

    assert "Unsupported preset mode: nonsense" in caplog.text


@pytest.mark.asyncio
async def test_preset_falls_back_to_the_normal_temperature():
    """Clearing a mode sends the normal setpoint when the active one is missing."""
    from custom_components.dimplex.capabilities import LocalCapabilities

    entity = _bare_entity(
        status=_status(ActiveSetPointTemperature=None, NormalTemperature=19.0, EcoStartEnabled=True),
        schedule=SimpleNamespace(TimerMode=1),
    )

    with patch(
        "custom_components.dimplex.climate.capabilities_for_row",
        return_value=LocalCapabilities(),
    ):
        await entity.async_set_preset_mode("away")

    # Away is engaged at the appliance's away temperature, and EcoStart cleared.
    entity._api.async_set_eco_start.assert_awaited_once_with("hub-1", "appliance-1", False)
    entity._api.async_set_away.assert_awaited_once()


@pytest.mark.asyncio
async def test_preset_falls_back_to_a_fixed_temperature():
    """With no known setpoint at all, clearing a mode still sends 21 °C."""
    from custom_components.dimplex.capabilities import LocalCapabilities

    entity = _bare_entity(
        status=_status(ActiveSetPointTemperature=None, NormalTemperature=None, EcoStartEnabled=True),
        schedule=SimpleNamespace(TimerMode=1),
    )

    with patch(
        "custom_components.dimplex.climate.capabilities_for_row",
        return_value=LocalCapabilities(),
    ):
        await entity.async_set_preset_mode("away")

    entity._api.async_set_eco_start.assert_awaited_once_with("hub-1", "appliance-1", False)


@pytest.mark.asyncio
async def test_setup_skips_an_appliance_the_capabilities_say_is_not_climate(hass):
    """A non-room appliance gets no thermostat entity."""
    from custom_components.dimplex.capabilities import LocalCapabilities

    payload = _payload()
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    with (
        _api_data(payload),
        patch(
            "custom_components.dimplex.climate.capabilities_for_row",
            return_value=LocalCapabilities(climate=False),
        ),
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert _climate_entity(hass) is None
