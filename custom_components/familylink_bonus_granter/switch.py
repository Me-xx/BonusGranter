"""Switch pro Bonus-Granter-Instanz: Bonus-Sperre.

Ist die Sperre aktiv, wird bei Delta-Überschreitung nichts ausgezahlt, sondern der
Bonus nur in den Vorrat gelegt. Beim Aufheben der Sperre wird ein offener Vorrat
sofort geprüft (ausgezahlt, sofern das Tageslimit erreicht ist).
"""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant

from .const import DOMAIN, SWITCH_NAME_LOCK
from .entity import GranterEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    granter = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BonusLockSwitch(granter, entry)])


class BonusLockSwitch(GranterEntity, SwitchEntity):
    """Bonus-Sperre der Instanz (Eigenschaft bonus_sperre der Sensoren)."""

    _attr_has_entity_name = True
    _attr_name = SWITCH_NAME_LOCK
    _attr_icon = "mdi:lock-outline"

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonus_sperre"

    @property
    def is_on(self) -> bool:
        return self.granter.locked

    async def async_turn_on(self, **kwargs) -> None:
        await self.granter.async_set_locked(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.granter.async_set_locked(False)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()
