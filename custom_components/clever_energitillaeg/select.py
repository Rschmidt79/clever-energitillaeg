"""Month picker for the "valgt måned" sensor, so one dashboard card can browse the months."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change

from .coordinator import CleverCoordinator
from .entity import CleverEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([MonthSelect(entry.runtime_data)])


class MonthSelect(CleverEntity, SelectEntity):
    """Options are months (YYYY-MM), oldest first, so "next" is the newer month.

    Not restored: after a restart, and when the newest month is chosen, it follows the calendar.
    """

    _platform = "select"
    _attr_icon = "mdi:calendar-month"

    def __init__(self, coordinator: CleverCoordinator) -> None:
        super().__init__(coordinator, "month")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        coordinator = self.coordinator
        for subscribe in (
            coordinator.async_add_selection_listener,
            coordinator.public.async_add_listener,
            coordinator.archive.async_add_listener,
        ):
            self.async_on_remove(subscribe(self.async_write_ha_state))
        self.async_on_remove(async_track_time_change(self.hass, self._tick, minute=0, second=1))

    @callback
    def _tick(self, _now: Any) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return True  # independent of Energinet fetches

    @property
    def options(self) -> list[str]:
        return self.coordinator.months()

    @property
    def current_option(self) -> str:
        return self.coordinator.selected_month

    async def async_select_option(self, option: str) -> None:
        self.coordinator.async_select_month(option)
