"""Gemeinsame Basisklasse der Granter-Entities (Device + Listener)."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN
from .granter import FamilyLinkBonusGranter


class GranterEntity:
    """Hängt die Entity an das Gerät der Instanz und an Granter-Updates."""

    def __init__(self, granter: FamilyLinkBonusGranter, entry) -> None:
        self.granter = granter
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Bonus Granter {granter.bonus_device}",
            manufacturer="Google Family Link",
        )

    @callback
    def _on_update(self) -> None:
        self.async_write_ha_state()

    async def _async_added(self) -> None:
        self.granter.add_listener(self._on_update)
        self.async_on_remove(lambda: self.granter.remove_listener(self._on_update))
