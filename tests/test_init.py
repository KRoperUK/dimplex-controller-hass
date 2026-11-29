"""Test dimplex_controller setup process."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dimplex import (
    DimplexEnergyCoordinator,
    DimplexRuntimeData,
    DimplexStatusCoordinator,
    _persist_tokens,
    async_unload_entry,
)
from custom_components.dimplex.api import CannotConnect, InvalidAuth
from custom_components.dimplex.const import (
    DOMAIN,
)

from .const import MOCK_ENTRY_DATA

pytestmark = pytest.mark.asyncio


async def test_setup_unload_and_reload_entry(hass, bypass_get_data):
    """Test entry setup and unload.

    Runtime lives on ``entry.runtime_data``; there is no ``hass.data`` mirror to
    keep in step with it (#198).
    """
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    assert isinstance(config_entry.runtime_data, DimplexRuntimeData)
    assert DOMAIN not in hass.data

    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert isinstance(config_entry.runtime_data, DimplexRuntimeData)

    # Unload through Home Assistant so its own cleanup runs too — it is what
    # deletes runtime_data once async_unload_entry has reported success.
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert getattr(config_entry, "runtime_data", None) is None


async def test_setup_entry_exception(hass, error_on_get_data):
    """Test setup fails when status coordinator cannot refresh."""
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_entry_invalid_auth(hass, invalid_auth_on_init):
    """Test setup raises ConfigEntryAuthFailed so HA auto-starts reauth.

    See dimplex-controller-hass#114: the integration no longer creates a
    custom repair issue for reauthentication. Instead, ``async_setup_entry``
    raises ``ConfigEntryAuthFailed`` from the HA core exceptions module,
    which causes Home Assistant to mark the entry as ``SETUP_ERROR`` and
    surface the built-in reauth flow automatically.
    """
    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    # HA core catches ConfigEntryAuthFailed and marks the entry as
    # SETUP_ERROR with a reauth flow attached; the exception itself does
    # not propagate to the caller of async_setup.
    assert not await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR


async def test_remove_config_entry_device_blocks_only_present_devices(hass):
    """A device the snapshot no longer reports can be deleted; a present one cannot.

    Without ``async_remove_config_entry_device`` a removed appliance left a device
    in the registry the user could not delete, and a newly added one needed a
    reload to appear. The manifest declares quality scale ``silver``, whose
    ``stale-devices`` rule requires this hook (#198).
    """
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, patch

    from homeassistant.helpers import device_registry as dr

    from custom_components.dimplex import async_remove_config_entry_device

    hub = SimpleNamespace(HubId="hub-1")
    zone = SimpleNamespace(ZoneId="z-1", ZoneName="Living", ZoneType="Heating")
    appliance = SimpleNamespace(
        ApplianceId="app-1",
        FriendlyName="Heater",
        ApplianceModel="QM100RF",
        ApplianceType="Quantum",
        FirmwareVersion="6",
        SeriesIdentifier="G12",
    )
    row = {"hub": hub, "zone": zone, "appliance": appliance, "status": None}
    payload = {"appliances": [row], "hubs": [hub]}

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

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
            return_value=None,
        ),
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

        registry = dr.async_get(hass)
        present = registry.async_get_or_create(
            config_entry_id=config_entry.entry_id,
            identifiers={(DOMAIN, "app-1")},
        )
        departed = registry.async_get_or_create(
            config_entry_id=config_entry.entry_id,
            identifiers={(DOMAIN, "app-gone")},
        )
        zone_device = registry.async_get_or_create(
            config_entry_id=config_entry.entry_id,
            identifiers={(DOMAIN, "zone_z-1")},
        )

        assert await async_remove_config_entry_device(hass, config_entry, present) is False
        assert await async_remove_config_entry_device(hass, config_entry, zone_device) is False
        assert await async_remove_config_entry_device(hass, config_entry, departed) is True


async def test_remove_config_entry_device_when_not_loaded(hass):
    """The hook stays permissive if the entry has no runtime attached.

    Home Assistant deletes ``runtime_data`` on unload, so the hook cannot assume
    it is there — and refusing would make an already-orphaned device undeletable.
    """
    from homeassistant.helpers import device_registry as dr

    from custom_components.dimplex import async_remove_config_entry_device

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, "app-1")},
    )

    assert await async_remove_config_entry_device(hass, config_entry, device) is True


async def test_status_coordinator_raises_auth_failed_on_invalid_auth(hass, bypass_get_data):
    """Status coordinator surfaces reauth via ConfigEntryAuthFailed.

    Regression for dimplex-controller-hass#114. When the underlying API
    raises ``InvalidAuth`` during a status refresh, the coordinator must
    raise ``ConfigEntryAuthFailed`` so Home Assistant attaches the
    reauth flow to this config entry, not the bespoke
    ``async_create_reauth_issue`` + ``async_start_reauth`` pair.
    """
    from unittest.mock import patch

    from homeassistant.exceptions import ConfigEntryAuthFailed

    from custom_components.dimplex import DimplexStatusCoordinator
    from custom_components.dimplex.api import InvalidAuth

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)

    runtime = config_entry.runtime_data
    coordinator: DimplexStatusCoordinator = runtime.status

    with (
        patch.object(coordinator.api, "async_get_status_data", side_effect=InvalidAuth),
        pytest.raises(ConfigEntryAuthFailed),
    ):
        # _async_update_data must let ConfigEntryAuthFailed propagate so
        # the DataUpdateCoordinator machinery can attach the reauth flow.
        await coordinator._async_update_data()  # noqa: SLF001

    assert await async_unload_entry(hass, config_entry)


@pytest.mark.parametrize(
    ("api_error", "expected"),
    [
        # Transient: the credential is untouched, so keep polling.
        (CannotConnect("503 on the token endpoint"), UpdateFailed),
        # The one signal that means reauth.
        (InvalidAuth("invalid_grant"), ConfigEntryAuthFailed),
    ],
)
async def test_both_coordinators_make_the_same_auth_decision(hass, bypass_get_data, api_error, expected):
    """Reads and writes obey one rule: only InvalidAuth becomes ConfigEntryAuthFailed.

    That distinction is what keeps a flaky cloud from opening a reauth flow the user
    has to complete (#276). Both coordinators go through the same translation, so
    the energy poll cannot disagree with the status poll.
    """
    from unittest.mock import patch

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)

    runtime = config_entry.runtime_data
    status: DimplexStatusCoordinator = runtime.status
    energy: DimplexEnergyCoordinator = runtime.energy

    with (
        patch.object(status.api, "async_get_status_data", side_effect=api_error),
        pytest.raises(expected),
    ):
        await status._async_update_data()  # noqa: SLF001

    with (
        patch.object(energy.api, "async_get_energy_for_hubs", side_effect=api_error),
        pytest.raises(expected),
    ):
        await energy._async_update_data()  # noqa: SLF001

    assert await async_unload_entry(hass, config_entry)


async def test_a_refresh_is_persisted_even_when_the_poll_fails(hass):
    """A rotated refresh token survives a failed poll (#277).

    Cold start with an expired access token: the refresh succeeds and rotates the
    refresh token, then the status call returns 504. Setup fails, but the entry must
    already hold the new pair — otherwise the retry presents a refresh token the
    cloud has already invalidated, and a transient outage costs the user a re-login.
    """
    from unittest.mock import AsyncMock, patch

    from dimplex_controller import DimplexApiError, DimplexControl
    from dimplex_controller.auth import AuthManager

    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            **MOCK_ENTRY_DATA,
            "refresh_token": "old-refresh",
            "access_token": "old-access",
            "expires_at": 1,
        },
        entry_id="test",
    )
    config_entry.add_to_hass(hass)

    async def _refresh(self):
        """Stand in for POST /token, keeping the library's own token-update path.

        ``_update_tokens`` is what the library calls after a successful refresh: it
        stores the pair and invokes the token-update hook, so the integration sees
        the rotation exactly as it would on a real 200.
        """
        await self._update_tokens({"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600})

    with (
        patch.object(AuthManager, "refresh_tokens", new=_refresh),
        patch.object(
            DimplexControl,
            "get_hubs",
            new=AsyncMock(side_effect=DimplexApiError(504, "Gateway Timeout")),
        ),
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    entry = hass.config_entries.async_get_entry(config_entry.entry_id)
    assert entry.data["refresh_token"] == "new-refresh"
    assert entry.data["access_token"] == "new-access"


async def test_token_expiry_drift_is_persisted(hass):
    """Expiry derived from the access token's JWT is written back to the entry.

    Regression for dimplex-controller-hass#198: the change check compared only
    the tokens, so an entry stored with ``expires_at: 0`` had its expiry
    re-derived from the JWT on every restart and never persisted.
    """
    from unittest.mock import MagicMock

    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={**MOCK_ENTRY_DATA, "expires_at": 0},
        entry_id="test",
    )
    config_entry.add_to_hass(hass)

    client = MagicMock()
    client.token_data = {
        "refresh_token": "refresh_token",
        "access_token": "access_token",
        "expires_at": 1234567890,
    }

    _persist_tokens(hass, config_entry, client)

    entry = hass.config_entries.async_get_entry(config_entry.entry_id)
    assert entry.data["expires_at"] == 1234567890
    # The tokens themselves are unchanged, so nothing else was disturbed.
    assert entry.data["refresh_token"] == "refresh_token"


# ---------------------------------------------------------------------------
# Remaining setup, helper and reload branches
# ---------------------------------------------------------------------------


async def test_preload_platforms_with_nothing_to_import():
    """An empty platform list returns without scheduling an import job."""
    from custom_components.dimplex import _preload_platforms

    assert await _preload_platforms([]) is None


async def test_interval_from_options_ignores_unusable_values():
    """A missing, malformed or too-short interval falls back to the default."""
    from datetime import timedelta

    from custom_components.dimplex import _interval_from_options
    from custom_components.dimplex.const import DEFAULT_STATUS_INTERVAL

    default = DEFAULT_STATUS_INTERVAL
    assert _interval_from_options({}, "status_interval", default) == default
    assert _interval_from_options({"status_interval": None}, "status_interval", default) == default
    assert _interval_from_options({"status_interval": "soon"}, "status_interval", default) == default
    assert _interval_from_options({"status_interval": []}, "status_interval", default) == default
    assert _interval_from_options({"status_interval": 5}, "status_interval", default) == default
    assert _interval_from_options({"status_interval": 60}, "status_interval", default) == timedelta(seconds=60)


async def test_ensure_parent_devices_skips_rows_without_a_zone_and_duplicate_zones(hass):
    """A zone-less row is skipped and a repeated zone is registered only once."""
    from types import SimpleNamespace

    from homeassistant.helpers import device_registry as dr

    from custom_components.dimplex import _ensure_parent_devices

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    hub = SimpleNamespace(HubId="hub-1", HubName="Hub")
    zone = SimpleNamespace(ZoneId="z-1", ZoneName="Living", ZoneType="Heating")
    rows = [
        {"hub": hub, "zone": None, "appliance": SimpleNamespace(ApplianceId="app-1")},
        {"hub": hub, "zone": zone, "appliance": SimpleNamespace(ApplianceId="app-2")},
        {"hub": hub, "zone": zone, "appliance": SimpleNamespace(ApplianceId="app-3")},
    ]

    _ensure_parent_devices(hass, config_entry, {"appliances": rows})

    registry = dr.async_get(hass)
    assert registry.async_get_device_by_identifier((DOMAIN, "hub-1"), config_entry.entry_id) is not None
    assert registry.async_get_device_by_identifier((DOMAIN, "zone_z-1"), config_entry.entry_id) is not None


async def test_setup_entry_cannot_connect(hass):
    """A connectivity failure during initialization retries instead of failing auth."""
    from unittest.mock import patch

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    with (
        patch("custom_components.dimplex.DimplexApiClient.async_initialize", side_effect=CannotConnect),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_get_status_data",
            return_value={"appliances": [], "hubs": []},
        ),
        patch(
            "custom_components.dimplex.DimplexApiClient.async_get_energy_for_hubs",
            return_value={"energy": {}},
        ),
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_entry_retries_when_the_first_poll_reports_failure(hass):
    """A first refresh that fails without raising still retries setup."""
    from unittest.mock import patch

    from custom_components.dimplex import DimplexStatusCoordinator

    config_entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test")
    config_entry.add_to_hass(hass)

    async def _mark_failed(coordinator):
        coordinator.last_update_success = False

    with (
        patch("custom_components.dimplex.DimplexApiClient.async_initialize"),
        patch.object(DimplexStatusCoordinator, "async_config_entry_first_refresh", _mark_failed),
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_reload_entry_is_a_no_op_when_only_tokens_changed(hass):
    """A token write that leaves options untouched does not reload the entry."""
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, patch

    from custom_components.dimplex import async_reload_entry

    config_entry = SimpleNamespace(
        entry_id="test",
        options={},
        runtime_data=SimpleNamespace(options_snapshot={}),
    )

    with patch.object(hass.config_entries, "async_reload", AsyncMock()) as reload:
        await async_reload_entry(hass, config_entry)

    reload.assert_not_awaited()

    config_entry.options = {"status_interval": 60}
    with patch.object(hass.config_entries, "async_reload", AsyncMock()) as reload:
        await async_reload_entry(hass, config_entry)

    reload.assert_awaited_once_with("test")


async def test_reload_entry_without_runtime_still_reloads(hass):
    """An entry that lost its runtime (unloaded) reloads unconditionally."""
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, patch

    from custom_components.dimplex import async_reload_entry

    config_entry = SimpleNamespace(entry_id="test", options={}, runtime_data=None)

    with patch.object(hass.config_entries, "async_reload", AsyncMock()) as reload:
        await async_reload_entry(hass, config_entry)

    reload.assert_awaited_once_with("test")


async def test_migration_re_enables_last_telemetry_disabled_by_the_integration(hass):
    """1.1 → 1.2 re-enables Last telemetry only where the integration disabled it (#345)."""
    from homeassistant.helpers import entity_registry as er

    from custom_components.dimplex import async_migrate_entry

    entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test", version=1, minor_version=1)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    def _register(unique_id, disabled_by):
        return registry.async_get_or_create(
            "sensor", DOMAIN, unique_id, config_entry=entry, disabled_by=disabled_by
        ).entity_id

    by_integration = _register("test_a1_last_telem", er.RegistryEntryDisabler.INTEGRATION)
    by_user = _register("test_a2_last_telem", er.RegistryEntryDisabler.USER)
    other = _register("test_a1_rated_power", er.RegistryEntryDisabler.INTEGRATION)

    assert await async_migrate_entry(hass, entry) is True

    assert registry.async_get(by_integration).disabled_by is None
    assert registry.async_get(by_user).disabled_by is er.RegistryEntryDisabler.USER
    assert registry.async_get(other).disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert (entry.version, entry.minor_version) == (1, 2)


async def test_migration_refuses_a_newer_major_version(hass):
    """An entry from a future major version is not downgraded."""
    from custom_components.dimplex import async_migrate_entry

    entry = MockConfigEntry(domain=DOMAIN, data=MOCK_ENTRY_DATA, entry_id="test", version=2)
    entry.add_to_hass(hass)

    assert await async_migrate_entry(hass, entry) is False
