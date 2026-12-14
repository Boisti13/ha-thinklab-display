"""Binary sensors: host link problem, fan running and stalled, disks spinning."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ThinkLabConfigEntry
from .entity import ThinkLabEntity


@dataclass(frozen=True, kw_only=True)
class ThinkLabBinaryDescription(BinarySensorEntityDescription):
    """How to read one binary sensor from status.json."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS: tuple[ThinkLabBinaryDescription, ...] = (
    ThinkLabBinaryDescription(
        key="host_link_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d.get("host_stale"),
    ),
    ThinkLabBinaryDescription(
        key="fan_stalled",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d.get("fan_stalled"),
    ),
    ThinkLabBinaryDescription(
        key="fan_running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda d: d.get("fan_on"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThinkLabConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(ThinkLabBinarySensor(coordinator, d) for d in BINARY_SENSORS)

    # One sensor per disk the host reports (firmware 0.3.6+); disks that show
    # up later (hot-plug, host answering after a restart) are added then.
    known: set[str] = set()

    @callback
    def _add_new_disks() -> None:
        new = [n for n in disk_names(coordinator.data) if n not in known]
        if new:
            known.update(new)
            async_add_entities(ThinkLabDiskSensor(coordinator, n) for n in new)

    _add_new_disks()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_disks))


def disk_names(data: dict[str, Any]) -> list[str]:
    """Names of the disks in status.json (none with older firmware)."""
    disks = data.get("disks")
    if not isinstance(disks, list):
        return []
    return [
        d["name"]
        for d in disks
        if isinstance(d, dict) and isinstance(d.get("name"), str) and d["name"]
    ]


class ThinkLabBinarySensor(ThinkLabEntity, BinarySensorEntity):
    """A flag from status.json."""

    entity_description: ThinkLabBinaryDescription

    def __init__(self, coordinator, description: ThinkLabBinaryDescription) -> None:
        """Remember what to read."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Current state."""
        return self.entity_description.value_fn(self.data)


class ThinkLabDiskSensor(ThinkLabEntity, BinarySensorEntity):
    """A disk of the host: on while it spins (NVMe always counts as on)."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator, name: str) -> None:
        """One per disk name (sda, nvme0n1, ...)."""
        super().__init__(coordinator, f"disk_{name}")
        self._attr_translation_key = "disk"
        self._attr_translation_placeholders = {"disk": name}
        self._disk = name

    def _entry(self) -> dict[str, Any] | None:
        for disk in self.data.get("disks") or []:
            if isinstance(disk, dict) and disk.get("name") == self._disk:
                return disk
        return None

    @property
    def available(self) -> bool:
        """Only while the host answers and still reports this disk."""
        return super().available and not self.data.get("host_stale") and self._entry() is not None

    @property
    def is_on(self) -> bool | None:
        """Spinning (active) or asleep."""
        disk = self._entry()
        active = disk.get("active") if disk else None
        return active if isinstance(active, bool) else None
