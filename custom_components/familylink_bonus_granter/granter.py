"""Bonus-Logik des familylink_bonus_granter.

Pro Config-Eintrag (Instanz/Gerät) eine Granter-Instanz: reagiert auf Änderungen des
konfigurierten Sensors, gewährt bei jeder Delta-Überschreitung eine Bonusmenge auf dem
konfigurierten Bonusgerät — oder legt sie in den Vorrat (vorgemerkt), solange das
Tageslimit des Geräts nicht erreicht ist bzw. die Bonus-Sperre aktiv ist. Beim Gewähren
merkt sich der Granter den Sensorwert, sodass erst eine erneute Schwellenüberschreitung
den nächsten Bonus auslöst.

Zähler: gewährter Bonus heute (Tagesreset), gewährter Bonus gesamt (nie automatisch
zurückgesetzt, per Service reset_granted_total), Bonus im Vorrat, letzte Bonusgewährung.
"""

from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (CONF_BONUS_DEVICE, CONF_BONUS_DEVICE_ID, CONF_BONUS_MINUTES, CONF_DELTA,
                    CONF_SENSOR, DEFAULT_BONUS_DEVICE, DEFAULT_BONUS_MINUTES, DEFAULT_DELTA)

_LOGGER = logging.getLogger(__name__)


class FamilyLinkBonusGranter:
    """Überwacht einen Sensor und gewährt Family-Link-Bonuszeit bei Delta-Überschreitung."""

    def __init__(self, hass: HomeAssistant, entry) -> None:
        self.hass = hass
        self.entry = entry
        self.sensor = entry.data[CONF_SENSOR]
        self.delta = int(entry.data.get(CONF_DELTA, DEFAULT_DELTA))
        self.bonus_minutes = int(entry.data.get(CONF_BONUS_MINUTES, DEFAULT_BONUS_MINUTES))
        self.bonus_device = self._resolve_bonus_device(entry)

        self.granted_today = 0          # gewährte Bonusminuten heute
        self.granted_total = 0          # gewährte Bonusminuten insgesamt (nie Tagesreset)
        self.pending = 0                # Bonus im Vorrat (noch nicht ausgezahlt)
        self.last_granted_value = 0     # Sensorwert bei der letzten Bonusgewährung
        self.last_grant: datetime | None = None  # Zeitstempel der letzten Bonusgewährung
        self.locked = False             # Bonus-Sperre: nur in den Vorrat legen, nicht auszahlen
        self._last_seen: int | None = None
        self._listeners: list = []
        self._unsub = None

    def _resolve_bonus_device(self, entry) -> str:
        """Gerätename aus dem Device-Registry (device_id) oder legacy-Freitext."""
        device_id = entry.data.get(CONF_BONUS_DEVICE_ID)
        if device_id:
            device = dr.async_get(self.hass).async_get(device_id)
            if device is not None and device.name:
                return device.name
            _LOGGER.warning("Bonusgerät mit device_id %s nicht im Registry gefunden — "
                            "Fallback auf Default", device_id)
        return entry.data.get(CONF_BONUS_DEVICE, DEFAULT_BONUS_DEVICE)

    @property
    def device_slug(self) -> str:
        return self.bonus_device.lower().replace("-", "_")

    @property
    def limit_entity(self) -> str:
        return f"binary_sensor.{self.device_slug}_daily_limit_reached"

    @property
    def button_entity(self) -> str:
        return f"button.{self.device_slug}_{self.bonus_minutes}min"

    def add_listener(self, update_cb) -> None:
        self._listeners.append(update_cb)

    def remove_listener(self, update_cb) -> None:
        if update_cb in self._listeners:
            self._listeners.remove(update_cb)

    def _notify(self) -> None:
        for cb in list(self._listeners):
            cb()

    def restore(self, granted_today: int, pending: int, last_granted_value: int,
                granted_total: int = 0, last_grant: datetime | None = None) -> None:
        """RestoreEntity-Werte nach einem HA-Neustart übernehmen."""
        self.granted_today = granted_today
        self.pending = pending
        self.last_granted_value = last_granted_value
        self.granted_total = granted_total
        self.last_grant = last_grant

    def reset_total(self) -> None:
        """Bonus-gesamt-Zähler auf 0 zurücksetzen (Service reset_granted_total)."""
        self.granted_total = 0
        _LOGGER.info("Bonus gesamt auf 0 zurückgesetzt (%s)", self.bonus_device)
        self._notify()

    def set_bonus_minutes(self, value: int) -> None:
        """Bonusmenge ändern (number-Entity 'Bonusmenge' am Gerät)."""
        self.bonus_minutes = int(value)
        _LOGGER.info("Bonusmenge geändert: %d min (%s)", self.bonus_minutes,
                     self.bonus_device)
        self._notify()

    async def async_set_locked(self, locked: bool) -> None:
        """Bonus-Sperre setzen; beim Entsperren offenes Vorrat sofort prüfen."""
        self.locked = locked
        _LOGGER.info("Bonus-Sperre %s (%s)", "aktiv" if locked else "aufgehoben",
                     self.bonus_device)
        self._notify()
        if not locked:
            await self._async_flush_pending()

    async def async_start(self) -> None:
        self._unsub = async_track_state_change_event(
            self.hass, [self.sensor, self.limit_entity], self._async_state_changed)

    async def async_stop(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None

    async def _async_state_changed(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        new_state = event.data.get("new_state")
        if new_state is None or new_state.state in ("unknown", "unavailable"):
            return
        if entity_id == self.sensor:
            try:
                value = int(float(new_state.state))
            except (TypeError, ValueError):
                return
            await self._async_sensor_value(value)
        elif entity_id == self.limit_entity and new_state.state == "on":
            await self._async_flush_pending()

    async def _async_sensor_value(self, value: int) -> None:
        if self._last_seen is not None and value < self._last_seen:
            # Zähler wurde zurückgesetzt (neuer Tag) -> Tageswerte zurücksetzen
            # (gesamt + letzter Zeitstempel bleiben erhalten)
            _LOGGER.info("%s: Sensorwert gefallen (%s -> %s) — Tageswerte zurückgesetzt",
                         self.sensor, self._last_seen, value)
            self.granted_today = 0
            self.pending = 0
            self.last_granted_value = 0
        self._last_seen = value
        if value - self.last_granted_value >= self.delta:
            self.pending += self.bonus_minutes
            _LOGGER.info("%s: Delta %d überschritten (Basis %s, jetzt %s) — %d min im Vorrat",
                         self.sensor, self.delta, self.last_granted_value, value,
                         self.pending)
            await self._async_flush_pending()
        self._notify()

    async def _async_flush_pending(self) -> None:
        """Zahlt den Vorrat aus, sobald Tageslimit erreicht und Bonus-Sperre inaktiv."""
        if self.locked:
            if self.pending:
                _LOGGER.info("Bonus-Sperre aktiv (%s) — %d min bleiben im Vorrat",
                             self.bonus_device, self.pending)
            return
        limit = await self.hass.states.async_get(self.limit_entity)
        if not limit or limit.state != "on":
            if self.pending:
                _LOGGER.info("Tageslimit auf %s nicht erreicht — %d min bleiben im Vorrat",
                             self.bonus_device, self.pending)
            return
        while self.pending >= self.bonus_minutes:
            await self.hass.services.async_call(
                "button", "press", {"entity_id": self.button_entity}, blocking=True)
            self.pending -= self.bonus_minutes
            self.granted_today += self.bonus_minutes
            self.granted_total += self.bonus_minutes
            self.last_grant = dt_util.now()
            # Sensorwert bei Bonusgewährung merken
            if self._last_seen is not None:
                self.last_granted_value = self._last_seen
            _LOGGER.info("Bonus gewährt: %s (+%d min) — heute: %d min, gesamt: %d min, "
                         "Vorrat: %d min",
                         self.button_entity, self.bonus_minutes, self.granted_today,
                         self.granted_total, self.pending)
        self._notify()
