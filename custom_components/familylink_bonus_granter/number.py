"""Number-Entity pro Bonus-Granter-Instanz: Bonusmenge (am Gerät änderbar).

Wird in den Geräte-Eigenschaften (Device-Seite) angezeigt und kann dort verstellt
werden; der Granter übernimmt den Wert sofort. RestoreEntity merkt sich den Wert
über HA-Neustarts.
"""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN, NUMBER_NAME_BONUS
from .entity import GranterEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    granter = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BonusAmountNumber(granter, entry)])


class BonusAmountNumber(GranterEntity, RestoreEntity, NumberEntity):
    """Bonusmenge pro Grant in Minuten — direkt am Gerät einstellbar."""

    _attr_has_entity_name = True
    _attr_name = NUMBER_NAME_BONUS
    _attr_icon = "mdi:timer-cog-outline"
    _attr_native_min_value = 1
    _attr_native_max_value = 240
    _attr_native_step = 5
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_mode = NumberMode.BOX

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonusmenge"

    @property
    def native_value(self) -> float:
        return float(self.granter.bonus_minutes)

    async def async_set_native_value(self, value: float) -> None:
        self.granter.set_bonus_minutes(int(value))

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()
        last = await self.async_get_last_state()
        if last is not None and last.state not in ("unknown", "unavailable"):
            try:
                self.granter.set_bonus_minutes(int(float(last.state)))
            except (TypeError, ValueError):
                pass
