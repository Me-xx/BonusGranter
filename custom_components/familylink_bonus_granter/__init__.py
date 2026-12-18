"""familylink_bonus_granter: gewährt Family-Link-Bonuszeit bei Sensor-Deltas.

Pro Config-Eintrag (Instanz) wird ein Granter angelegt, der einen konfigurierten Sensor
(z. B. sensor.tool1_max_vokabeln_heute) überwacht und bei der konfigurierten
Delta-Überschreitung eine Bonusmenge auf dem konfigurierten Bonusgerät gewährt —
in den Vorrat vorgemerkt, bis das Tageslimit des Geräts erreicht ist oder die
Bonus-Sperre aktiv ist.

Entities pro Instanz: Sensoren "Bonus heute", "Bonus gesamt", "Bonus im Vorrat",
"Letzte Bonusgewährung", Switch "Bonus sperre" sowie Number "Bonusmenge" (am Gerät
änderbar). Service reset_granted_total setzt "Bonus gesamt" zurück.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_BONUS_DEVICE, DOMAIN, SERVICE_RESET_TOTAL
from .granter import FamilyLinkBonusGranter

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor", "switch", "number"]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Domain-Service einmalig registrieren: Bonus-gesamt-Zähler zurücksetzen."""

    async def _handle_reset_total(call) -> None:
        device = call.data.get(CONF_BONUS_DEVICE)
        for granter in hass.data.get(DOMAIN, {}).values():
            if device is None or granter.bonus_device.lower() == str(device).lower():
                granter.reset_total()

    hass.services.async_register(DOMAIN, SERVICE_RESET_TOTAL, _handle_reset_total)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    granter = FamilyLinkBonusGranter(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = granter

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        granter = hass.data[DOMAIN].pop(entry.entry_id)
        await granter.async_stop()
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_RESET_TOTAL)
    return unload_ok
