"""Firmware update platform for Teltonika RutOS Manager (stable channel by default)."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Callable

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import RutOSApiError
from .const import CONF_FIRMWARE_CHANNEL, DEFAULT_FIRMWARE_CHANNEL, DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import build_device_info, get_device_prefix

_LOGGER = logging.getLogger(__name__)
_VERSION_PART = re.compile(r"\d+(?:\.\d+)+")
_DONE_STATES = frozenset({"succeeded", "success", "done", "finished", "completed", "ready"})
_FAIL_STATES = frozenset({"failed", "error", "aborted", "cancelled"})


def _extract_installed_version(data: dict[str, Any] | None) -> str | None:
    """Extract the currently installed RutOS firmware version from slow coordinator data."""
    if not isinstance(data, dict):
        return None
    fw_dev = data.get("firmware_device") or {}
    if isinstance(fw_dev, dict) and fw_dev.get("version"):
        return str(fw_dev["version"]).strip()
    dev = data.get("device_status") or {}
    if isinstance(dev, dict):
        static = dev.get("static") if isinstance(dev.get("static"), dict) else {}
        ver = static.get("fw_version") or dev.get("fw_version")
        if ver:
            return str(ver).strip()
    return None


async def async_perform_firmware_update(
    runtime: RutOSRuntimeData,
    channel: str = "stable",
    progress_cb: Callable[[bool, int | None], None] | None = None,
) -> None:
    """Full one-click RutOS firmware update: Download -> Wait 100% -> Verify -> Upgrade."""
    def _notify(in_prog: bool, pct: int | None = None) -> None:
        runtime.fw_update_in_progress = in_prog
        runtime.fw_update_percentage = pct
        if progress_cb is not None:
            progress_cb(in_prog, pct)
        elif callable(runtime.fw_progress_cb):
            runtime.fw_progress_cb(in_prog, pct)

    old_installed = _extract_installed_version(runtime.slow.data)
    _notify(True, 0)
    upgrade_triggered = False
    try:
        # 1. Start FOTA download on the router
        await runtime.client.download_firmware(channel=channel)
        # Give RutOS a moment to reset any previous progress state and start downloading
        await asyncio.sleep(4.0)

        # 2. Poll download progress until 100% / succeeded (up to 3 minutes)
        download_ok = False
        saw_active = False
        for attempt in range(60):
            prog = await runtime.client.get_firmware_progress()
            if isinstance(runtime.slow.data, dict):
                runtime.slow.data["firmware_progress"] = prog
                runtime.slow.async_set_updated_data(runtime.slow.data)

            proc = str(prog.get("process") or "").strip().lower()
            raw_pct = prog.get("percents") if prog.get("percents") is not None else prog.get("percent")
            pct_val: int | None = None
            if raw_pct is not None:
                try:
                    pct_val = max(0, min(100, int(float(raw_pct))))
                except (ValueError, TypeError):
                    pass

            if proc in _FAIL_STATES:
                raise HomeAssistantError(f"Firmware download failed on router: {proc}")

            if proc and proc not in _DONE_STATES:
                saw_active = True

            if pct_val is not None:
                # Map download 0-100% into overall 0-85% so verify/install progress is clear
                _notify(True, int(pct_val * 0.85))

            if proc in _DONE_STATES and (saw_active or attempt >= 2 or pct_val == 100):
                download_ok = True
                break

            await asyncio.sleep(3.0)

        if not download_ok:
            raise HomeAssistantError("Timed out waiting for router firmware download to finish.")

        # 3. Verify the downloaded firmware image (required by RutOS before upgrade)
        _notify(True, 90)
        verify_err: Exception | None = None
        for _ in range(2):
            try:
                await runtime.client.verify_firmware()
                verify_err = None
                break
            except RutOSApiError as err:
                verify_err = err
                await asyncio.sleep(3.0)
        if verify_err is not None:
            raise HomeAssistantError(f"Firmware verification failed: {verify_err}") from verify_err

        # 4. Trigger upgrade keeping settings (router will reboot and drop connection)
        _notify(True, 95)
        runtime.slow._last_fw_poll = 0.0
        try:
            await runtime.client.install_firmware(keep_settings=True)
        except RutOSApiError as err:
            # Connection drop while router begins rebooting is normal
            if "cannot connect" not in str(err).lower() and "timed out" not in str(err).lower():
                raise HomeAssistantError(f"Firmware upgrade failed: {err}") from err
            _LOGGER.info("Router %s dropped connection as firmware reboot started", runtime.client.host)

        # Keep Update entity in_progress (98%) while the router flashes & reboots so HA's
        # Updates UI doesn't flash "Update available" again during the ~3-minute reboot.
        upgrade_triggered = True
        _notify(True, 98)

        if runtime._fw_reboot_task and not runtime._fw_reboot_task.done():
            runtime._fw_reboot_task.cancel()

        async def _post_reboot_refresh() -> None:
            try:
                # Wait for flash & reboot, then poll every 15s (up to ~6 min total)
                await asyncio.sleep(45.0)
                for _attempt in range(20):
                    runtime.slow._last_fw_poll = 0.0
                    try:
                        await runtime.slow.async_request_refresh()
                    except Exception:
                        await asyncio.sleep(15.0)
                        continue

                    new_installed = _extract_installed_version(runtime.slow.data)
                    if new_installed and new_installed != old_installed:
                        # Update HA Device Registry sw_version immediately
                        if runtime.slow.entry_id:
                            dev_reg = dr.async_get(runtime.slow.hass)
                            for dev in dr.async_entries_for_config_entry(
                                dev_reg, runtime.slow.entry_id
                            ):
                                dev_reg.async_update_device(dev.id, sw_version=new_installed)
                        break
                    await asyncio.sleep(15.0)
            except asyncio.CancelledError:
                return
            finally:
                _notify(False, None)

        runtime._fw_reboot_task = runtime.slow.hass.async_create_task(_post_reboot_refresh())
    finally:
        if not upgrade_triggered:
            _notify(False, None)


def firmware_version_tuple(text: str | None) -> tuple[int, ...] | None:
    """Convert 'RUTM_R_00.07.14.2' or '7.14.2' into comparable tuple (7, 14, 2)."""
    if not text:
        return None
    parts = _VERSION_PART.findall(str(text))
    if not parts:
        return None
    nums = tuple(int(p) for p in parts[-1].split("."))
    if len(nums) > 2 and nums[0] == 0:
        nums = nums[1:]
    return nums


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RutOS Firmware Update entity when FOTA data is available."""
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    slow_data = runtime.slow.data or {}
    if not slow_data.get("firmware_updates") and not slow_data.get("firmware_device"):
        return

    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    async_add_entities([RutOSFirmwareUpdateEntity(runtime, entry, dev_info, prefix)])


class RutOSFirmwareUpdateEntity(CoordinatorEntity, UpdateEntity):
    """Reports available RutOS firmware updates (stable channel by default; configurable)."""

    _attr_has_entity_name = True
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_icon = "mdi:package-up"
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        entry: ConfigEntry,
        dev_info: DeviceInfo,
        prefix: str,
    ) -> None:
        super().__init__(runtime.slow)
        self._runtime = runtime
        self._entry = entry
        self._attr_device_info = dev_info
        self._attr_name = "System Firmware"
        self._attr_unique_id = f"{prefix}_update_system_firmware"
        self._runtime.fw_progress_cb = self._on_progress

    def _on_progress(self, in_prog: bool, pct: int | None) -> None:
        self.async_write_ha_state()

    @property
    def in_progress(self) -> bool:
        return self._runtime.fw_update_in_progress

    @property
    def update_percentage(self) -> int | None:
        return self._runtime.fw_update_percentage

    def _channel(self) -> str:
        ch = str(self._entry.options.get(CONF_FIRMWARE_CHANNEL, DEFAULT_FIRMWARE_CHANNEL) or "stable").strip().lower()
        return "latest" if ch == "latest" else "stable"

    def _update_device_block(self) -> dict[str, Any]:
        raw = (self.coordinator.data or {}).get("firmware_updates") or {}
        if isinstance(raw, dict) and isinstance(raw.get("device"), dict):
            return raw["device"]
        return raw if isinstance(raw, dict) else {}

    @property
    def installed_version(self) -> str | None:
        data = self.coordinator.data or {}
        fw_dev = data.get("firmware_device") or {}
        if isinstance(fw_dev, dict) and fw_dev.get("version"):
            return str(fw_dev["version"]).strip()
        dev = data.get("device_status") or {}
        if isinstance(dev, dict):
            static = dev.get("static") if isinstance(dev.get("static"), dict) else {}
            ver = static.get("fw_version") or dev.get("fw_version")
            if ver:
                return str(ver).strip()
        return None

    def _offered_version(self) -> str | None:
        blk = self._update_device_block()
        if not blk:
            return None
        stable = str(blk.get("stable_version") or "").strip()
        newest = str(blk.get("version") or "").strip()
        if self._channel() == "latest":
            return newest or stable or None
        # Stable channel: only offer if stable_version is a real version string
        if firmware_version_tuple(stable) is not None:
            return stable
        return None

    @property
    def latest_version(self) -> str | None:
        offered = self._offered_version()
        installed = self.installed_version
        if offered is None:
            return installed
        have = firmware_version_tuple(installed)
        cand = firmware_version_tuple(offered)
        if have is not None and cand is not None:
            return offered if cand > have else installed
        return installed

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        have = firmware_version_tuple(installed_version)
        cand = firmware_version_tuple(latest_version)
        if have is None or cand is None:
            return False
        return cand > have

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        blk = self._update_device_block()
        attrs: dict[str, Any] = {"channel": self._channel()}
        if blk.get("stable_version"):
            attrs["stable_version"] = str(blk["stable_version"]).strip()
        if blk.get("version"):
            attrs["latest_version_available"] = str(blk["version"]).strip()
        date_key = "stable_date" if self._channel() == "stable" else "date"
        if blk.get(date_key):
            attrs["release_date"] = str(blk[date_key]).strip()
        prog = (self.coordinator.data or {}).get("firmware_progress")
        if isinstance(prog, dict):
            if prog.get("process") is not None:
                attrs["download_status"] = prog["process"]
            pct = prog.get("percents") if prog.get("percents") is not None else prog.get("percent")
            if pct is not None:
                attrs["download_percent"] = pct
        return attrs

    async def async_install(
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        """Download, verify, and install the selected firmware channel keeping settings."""
        await async_perform_firmware_update(
            self._runtime, channel=self._channel(), progress_cb=self._on_progress
        )
