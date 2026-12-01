"""Constants for dimplex integration."""

from datetime import timedelta
from typing import Any

import dimplex_controller as _dc
from dimplex_controller import (
    MODE_TEMP_MAX,
    MODE_TEMP_MIN,
    NO_SETPOINT_SENTINEL,
    ApplianceModeFlag,
    TimerMode,
)
from homeassistant.const import Platform

# The Dimplex cloud reports 0xFF (255) for a temperature field when there is no
# active value for it — e.g. ``ActiveSetPointTemperature`` while the heater is
# idle, running EcoStart, or between schedule periods. Surfacing that verbatim
# produced a nonsensical "255 °C" target temperature on the climate entity and
# the target-temperature sensor. Treat 255 (and anything at/above it) as unset.
SETPOINT_SENTINEL = float(NO_SETPOINT_SENTINEL)

# --- Temperature bounds ----------------------------------------------------
# Setpoints and most mode carousels span 7–30 °C.
SETPOINT_TEMP_MIN = float(MODE_TEMP_MIN)
SETPOINT_TEMP_MAX = float(MODE_TEMP_MAX)

# Away is the exception: the cloud accepts only 7–18 °C for it, and the official
# app's Away picker will not offer above 18. A higher request is silently reduced
# to 18 somewhere in the cloud or the appliance, so clamp locally and say so
# rather than letting it happen invisibly (#174).
#
# Prefer the library's own bounds once it publishes Away-specific ones
# (KRoperUK/dimplex-controller-py#98); until then use the measured figures.
AWAY_TEMP_MIN = float(getattr(_dc, "AWAY_TEMP_MIN", 7.0))
AWAY_TEMP_MAX = float(getattr(_dc, "AWAY_TEMP_MAX", 18.0))
# Cylinder normal/boost target bounds from the 2.29.1 app's client constants
# (#332), shared by the water heater and dimplex.set_hot_water_temperature.
HOT_WATER_TEMP_MIN = 40.0
HOT_WATER_TEMP_MAX = 65.0

# Physical plausibility band for ANY temperature read from the cloud. Setpoints
# live in 7–30 °C, but ``RoomTemperature`` is an ambient reading that can
# legitimately fall below 7 or rise above 30 (a cold hallway, a hot
# conservatory), so the generic sanity check cannot use the setpoint band. These
# are deliberately wide — no real indoor sensor reads outside them — so a glitch
# like 200 °C is rejected while every genuine reading passes (#251). The 0xFF
# (255) sentinel is above the ceiling and so is caught here too, but the explicit
# sentinel check in ``sane_temperature`` stays first so 255 is never logged as
# merely "out of range".
PHYSICAL_TEMP_MIN = -40.0
PHYSICAL_TEMP_MAX = 80.0

# --- Appliance mode bits ---------------------------------------------------
# ``EApplianceModes`` values, sourced from the library rather than hard-coded.
# Before dimplex-controller 0.13.0 this integration assumed boost was bit 16
# and away bit 32; those are in fact Advance and FrostProtect (#163).
BOOST_FLAG = int(ApplianceModeFlag.BOOST)
AWAY_FLAG = int(ApplianceModeFlag.AWAY)
ADVANCE_FLAG = int(ApplianceModeFlag.ADVANCE)
FROST_FLAG = int(ApplianceModeFlag.FROST_PROTECT)
# Room-heater program bits the climate entity now reads directly. The reporter's
# QRAD firmware 28 holds Manual as 64 (ECO) while the app shows Manual, and
# 128 is the library's MANUAL — both mean "not off" to the thermostat, which is
# why they live here rather than hard-coded in climate.py (#283).
ECO_FLAG = int(ApplianceModeFlag.ECO)
MANUAL_FLAG = int(ApplianceModeFlag.MANUAL)

# Modes that mean the appliance is being driven above its schedule, and so is
# probably drawing power. Used to keep energy polling responsive and to
# estimate live power.
HEAT_DEMAND_FLAGS = BOOST_FLAG | ADVANCE_FLAG

# Hot-water cylinder modes. A live ASHW cylinder (EDL200UK-630RF) the app shows
# as "Timer" reports ApplianceModes = 8192 (Normal) with no Timer bit, so Normal
# and Timer both read as the app's "Timer".
TIMER_FLAG = int(ApplianceModeFlag.TIMER_MODE)
HOLIDAY_FLAG = int(ApplianceModeFlag.HOLIDAY)
HYGIENE_FLAG = int(ApplianceModeFlag.HYGIENE)
NORMAL_FLAG = int(ApplianceModeFlag.NORMAL)
STANDBY_FLAG = int(ApplianceModeFlag.STANDBY)

HOT_WATER_MODES: tuple[str, ...] = ("standby", "timer", "holiday", "boost", "hygiene")

# ``EFrequency`` values (days between anti-legionella cycles) to names.
HYGIENE_FREQUENCY_NAMES: dict[int, str] = {0: "off", 1: "daily", 7: "weekly", 28: "monthly"}


def hot_water_mode(status: Any) -> str | None:
    """Map a cylinder's ``ApplianceModes`` bits to the app's mode name."""
    modes = getattr(status, "ApplianceModes", None) if status is not None else None
    if modes is None:
        return None
    # Most specific first: a boost or hygiene run sits on top of the base mode.
    for flag, name in (
        (HYGIENE_FLAG, "hygiene"),
        (BOOST_FLAG, "boost"),
        (HOLIDAY_FLAG, "holiday"),
        (STANDBY_FLAG, "standby"),
        (NORMAL_FLAG | TIMER_FLAG, "timer"),
    ):
        if modes & flag:
            return name
    return None


# ``EStatusTwo`` values, index-aligned: the schedule-profile names the app shows.
SCHEDULE_PROFILES: tuple[str, ...] = ("user_timer", "home_all_day", "out_all_day")


def schedule_profile(status: Any) -> str | None:
    """Map a heater's overview to the app's active-profile name, if known.

    When the TIMER bit is engaged the official app names the schedule from
    ``StatusTwo`` (0 = user timer, 1 = home all day, 2 = out all day) and never
    reads ``TimerModeDetails.TimerMode`` — which the cloud leaves at 0 on
    Quantum no matter which profile is applied (dimplex-controller-hass#312).
    """
    if status is None or not has_any_mode(status, TIMER_FLAG):
        return None
    raw = getattr(status, "StatusTwo", None)
    if raw is None:
        return None
    try:
        return SCHEDULE_PROFILES[int(raw)]
    except (IndexError, TypeError, ValueError):
        return None


# --- Timer modes -----------------------------------------------------------
TIMER_USER = int(TimerMode.USER_TIMER)
TIMER_MANUAL = int(TimerMode.MANUAL)
TIMER_FROST = int(TimerMode.FROST_PROTECTION)
TIMER_OFF = int(TimerMode.OFF)
# Timer modes the app presents as "off" for most heaters.
TIMER_OFF_LIKE = frozenset({TIMER_FROST, TIMER_OFF})


def schedule_slot(schedule: Any, status: Any) -> int:
    """Return the timer slot a schedule write should target.

    The cached schedule echoes the profile it was fetched for, so prefer it;
    when the cache has nothing usable, fall back to the live overview's
    active profile rather than silently writing the user timer (#331).
    """
    mode = getattr(schedule, "TimerMode", None) if schedule is not None else None
    if mode is not None:
        try:
            return int(mode)
        except (TypeError, ValueError):
            pass
    named = schedule_profile(status)
    if named is not None:
        return SCHEDULE_PROFILES.index(named)
    return TIMER_USER


def _period_key(period: Any) -> tuple[int, str, str, float] | None:
    """Normalise one timer/profile period for set comparison, or ``None``."""
    try:
        return (
            int(period.DayOfWeek),
            str(period.StartTime),
            str(period.EndTime),
            float(period.Temperature),
        )
    except (AttributeError, TypeError, ValueError):
        return None


def matching_saved_profile(schedule: Any, profiles: Any) -> str | None:
    """Return the saved profile whose periods equal the cached schedule.

    The cloud keeps no link between a timer and the profile it was copied
    from — applying a profile copies its periods onto the slot — so the only
    honest "active saved profile" is an exact period-set match. The first
    profile in list order wins when two saved profiles hold identical
    periods. ``None`` means the timer was edited since (or nothing matches),
    not that the cloud knows less (#336).
    """
    periods = getattr(schedule, "TimerPeriods", None) if schedule is not None else None
    if not periods:
        return None
    wanted = {key for period in periods if (key := _period_key(period)) is not None}
    if not wanted:
        return None
    for profile in profiles or []:
        name = getattr(profile, "ProfileName", None)
        if not name:
            continue
        have = {
            key
            for period in getattr(profile, "UserHeatingProfilePeriods", None) or []
            if (key := _period_key(period)) is not None
        }
        if have and have == wanted:
            return str(name)
    return None


def sane_temperature(
    value: Any,
    *,
    lo: float = PHYSICAL_TEMP_MIN,
    hi: float = PHYSICAL_TEMP_MAX,
) -> float | None:
    """Return a real temperature, or ``None`` for sentinel/out-of-range readings.

    ``None``/empty and the 0xFF (255) sentinel both map to ``None`` so callers can
    fall back or report "unknown" rather than an impossible value.

    A reading outside ``[lo, hi]`` also maps to ``None``. The default band is the
    wide physical range (``PHYSICAL_TEMP_MIN``..``PHYSICAL_TEMP_MAX``), so a cloud
    glitch such as 200 °C is discarded while a genuine ambient ``RoomTemperature``
    below 7 or above 30 still passes — only the 0xFF sentinel was filtered before,
    so any other out-of-band value reached the climate entity verbatim (#251).
    Pass the tighter setpoint band (``lo=SETPOINT_TEMP_MIN``,
    ``hi=SETPOINT_TEMP_MAX``) for a setpoint read, which has a narrower valid range
    than an ambient reading.

    No logging: this is a pure helper on the hot status path, and a repeatedly
    glitching cloud field would otherwise spam the log. Returning ``None`` is the
    same "unknown" signal callers already handle for the sentinel.
    """
    if value is None or value == "":
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    # Sentinel first, so 255 is never reported as merely "out of range".
    if num >= SETPOINT_SENTINEL:
        return None
    if num < lo or num > hi:
        return None
    return num


def has_any_mode(status: Any, flags: int) -> bool:
    """True when ``status.ApplianceModes`` has any bit in ``flags`` set."""
    if status is None or not flags:
        return False
    modes = getattr(status, "ApplianceModes", None)
    if modes is None:
        return False
    try:
        return bool(int(modes) & flags)
    except (TypeError, ValueError):
        return False


NAME = "Dimplex Hub"
DOMAIN = "dimplex"
VERSION = "4.7.0-pr.375.65fb1e4"  # x-release-please-version
DOCS_URL = "https://github.com/kroperuk/dimplex-controller-hass"
ISSUE_URL = "https://github.com/kroperuk/dimplex-controller-hass/issues"

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.DATETIME,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.WATER_HEATER,
]

CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_AUTH_CODE = "auth_code"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_ACCESS_TOKEN = "access_token"
CONF_EXPIRES_AT = "expires_at"

CONF_STATUS_INTERVAL = "status_interval"
CONF_ENERGY_INTERVAL = "energy_interval"
CONF_BOOST_DURATION = "boost_duration"
DEFAULT_BOOST_DURATION = 60

# How many coordinator updates a just-written value keeps being shown for before the
# cloud's own state is accepted instead.
#
# ``async_request_refresh`` is debounced and the appliance takes time to reflect a
# write, so the poll that follows a write usually still carries the *old* value: the
# UI snapped back and then corrected itself a poll later, which is what "my change
# didn't take" looked like (#198, #210). The bound matters too — if the cloud
# silently reduced or ignored the write, the entity must eventually show what the
# appliance actually reports.
OPTIMISTIC_UPDATES = 3

# Status (temps, modes) — cloud polling, relatively light.
DEFAULT_STATUS_INTERVAL = timedelta(seconds=30)
# Timer schedules change rarely and cost one API call per appliance, so they
# are refreshed on a slow cadence rather than on every status poll.
DEFAULT_SCHEDULE_INTERVAL = timedelta(minutes=15)
# Energy history rarely changes more than hourly; full history is heavy.
DEFAULT_ENERGY_INTERVAL = timedelta(minutes=30)
# After this many consecutive empty-but-successful energy polls, back off.
ENERGY_EMPTY_BACKOFF_THRESHOLD = 3
# Cap for adaptive energy polling when history is empty (e.g. summer).
DEFAULT_ENERGY_BACKOFF_INTERVAL = timedelta(hours=3)

COORDINATOR_UPDATE_INTERVAL = DEFAULT_STATUS_INTERVAL  # backwards-compatible alias

# Energy monitoring — POST /Reports/GetTsiEnergyReportDataForHub.
# Fetch with IncludePreviousPeriod so idle heaters still return history;
# daily / lifetime totals are computed client-side.
# How far back the energy report request asks for. **It does not bound the response.**
# With `IncludePreviousPeriod` set (which the adapter always sets, so idle appliances still
# return their history) the cloud returns the appliance's full available daily history and
# ignores this — the library's `get_tsi_energy_report` docstring says as much and tells callers
# to filter client-side. The integration deliberately does not filter: the cumulative sensors
# are meant to total everything the cloud holds.
#
# The old name was `ENERGY_REPORT_DAYS` and it was read — by two reporters, by the docs, and by
# the author of this file — as "the sensors cover 30 days". They never did (#227).
ENERGY_REQUEST_DAYS = 30
ENERGY_REPORT_INTERVAL = "00:10:00"

STARTUP_MESSAGE = f"""
-------------------------------------------------------------------
{NAME}
Version: {VERSION}
This is a custom integration!
If you have any issues with this you need to open an issue here:
{ISSUE_URL}
-------------------------------------------------------------------
"""
