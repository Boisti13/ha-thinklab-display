"""Polls the board's status.json."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ThinkLabAuthError, ThinkLabClient, ThinkLabError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

# After a fan command the board ramps to the new duty at 10 %/s (100 % → 0 in
# about 10 s), so the read right after the command still shows the old duty.
FOLLOW_UP_DELAY = 12  # seconds

type ThinkLabConfigEntry = ConfigEntry[ThinkLabCoordinator]


class ThinkLabCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One board, one poll."""

    config_entry: ThinkLabConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ThinkLabConfigEntry, client: ThinkLabClient):
        """Set the poll interval from the options."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.client = client
        self._follow_up: CALLBACK_TYPE | None = None

    @callback
    def async_schedule_follow_up(self) -> None:
        """Read the status once more when the fan has settled after a command."""
        self.async_cancel_follow_up()

        @callback
        def _refresh(_now) -> None:
            self._follow_up = None
            self.config_entry.async_create_background_task(
                self.hass, self.async_request_refresh(), "thinklab_display follow-up"
            )

        self._follow_up = async_call_later(self.hass, FOLLOW_UP_DELAY, _refresh)

    @callback
    def async_cancel_follow_up(self) -> None:
        """Drop a pending follow-up read (unload)."""
        if self._follow_up is not None:
            self._follow_up()
            self._follow_up = None

    async def async_shutdown(self) -> None:
        """Stop polling and the follow-up read."""
        self.async_cancel_follow_up()
        await super().async_shutdown()

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.status()
        except ThinkLabAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ThinkLabError as err:
            raise UpdateFailed(f"Board not reachable: {err}") from err
