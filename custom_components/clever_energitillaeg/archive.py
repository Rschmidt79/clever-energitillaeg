"""Closed months kept for browsing: rate, daily series and home charging per month.

Energinet data is only fetched for this and last month, and a utility meter only remembers one
earlier period, so last month's figures are copied here while they are available. Public charges
are not copied; they are read from PublicCharging, so later corrections still count.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .public import KEEP_MONTHS

STORAGE_VERSION = 1
SAVE_DELAY = 1  # seconds


class MonthArchive:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.maaneder"
        )
        self.months: dict[str, dict[str, Any]] = {}
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        raw = await self._store.async_load() or {}
        months = raw.get("maaneder")
        self.months = {
            str(month): dict(record)
            for month, record in (months.items() if isinstance(months, dict) else [])
            if isinstance(record, dict)
        }

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def async_put(self, month: str, record: dict[str, Any]) -> bool:
        """Store a month; a missing home cost never replaces one already stored."""
        old = self.months.get(month)
        if old and record.get("hjemmeladning_pris") is None:
            record = record | {
                "hjemmeladning_pris": old.get("hjemmeladning_pris"),
                "hjemmeladning_kilde": old.get("hjemmeladning_kilde"),
            }
        if old == record:
            return False
        self.months[month] = record
        for stale in sorted(self.months)[:-KEEP_MONTHS]:
            del self.months[stale]
        self._store.async_delay_save(lambda: {"maaneder": self.months}, SAVE_DELAY)
        for listener in list(self._listeners):
            listener()
        return True
