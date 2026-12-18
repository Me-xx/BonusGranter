"""Sensoren pro Bonus-Granter-Instanz (Gerät):

- "Bonus heute" (RestoreEntity: stellt alle Zähler nach HA-Neustart wieder her,
  Eigenschaften u. a. vorgemerkter Bonus, gewährter Bonus, Bonusmenge, Bonusgerät,
  Bonus-Sperre, letzte Bonusgewährung)
- "Bonus gesamt" (zählt immer weiter, per Service reset_granted_total zurücksetzbar)
- "Bonus im Vorrat" (vorgemerkter Bonus, falls Tageslimit/Sperre noch nicht greifen)
- "Letzte Bonusgewährung" (Zeitstempel)
"""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant

from homeassistant.helpers.restore_state import RestoreEntity

from .const import (ATTR_BONUS_DEVICE, ATTR_BONUS_MINUTES, ATTR_GRANTED, ATTR_LAST_GRANT,
                    ATTR_LAST_SENSOR_VALUE, ATTR_LOCK, ATTR_PENDING, ATTR_TOTAL, DOMAIN,
                    SENSOR_NAME_LAST_GRANT, SENSOR_NAME_PENDING, SENSOR_NAME_TODAY,
                    SENSOR_NAME_TOTAL)
from .entity import GranterEntity


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    granter = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        BonusTodaySensor(granter, entry),
        BonusTotalSensor(granter, entry),
        BonusPendingSensor(granter, entry),
        BonusLastGrantSensor(granter, entry),
    ])


class BonusTodaySensor(GranterEntity, RestoreEntity, SensorEntity):
    """Gewährte Bonusminuten heute; alle Bonus-Daten als Eigenschaften."""

    _attr_has_entity_name = True
    _attr_name = SENSOR_NAME_TODAY
    _attr_icon = "mdi:clock-plus-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.TOTAL
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonus_today"

    @property
    def native_value(self) -> int:
        return self.granter.granted_today

    @property
    def extra_state_attributes(self) -> dict:
        g = self.granter
        return {
            ATTR_PENDING: g.pending,
            ATTR_GRANTED: g.granted_today,
            ATTR_TOTAL: g.granted_total,
            ATTR_BONUS_MINUTES: g.bonus_minutes,
            ATTR_BONUS_DEVICE: g.bonus_device,
            ATTR_LOCK: g.locked,
            ATTR_LAST_GRANT: g.last_grant.isoformat() if g.last_grant else None,
            "sensor": g.sensor,
            "delta": g.delta,
            ATTR_LAST_SENSOR_VALUE: g.last_granted_value,
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()
        last = await self.async_get_last_state()
        if last is not None:
            last_grant = None
            raw_ts = last.attributes.get(ATTR_LAST_GRANT)
            if raw_ts:
                try:
                    last_grant = datetime.fromisoformat(raw_ts)
                except (TypeError, ValueError):
                    last_grant = None
            self.granter.restore(
                int(last.attributes.get(ATTR_GRANTED) or 0),
                int(last.attributes.get(ATTR_PENDING) or 0),
                int(last.attributes.get(ATTR_LAST_SENSOR_VALUE) or 0),
                int(last.attributes.get(ATTR_TOTAL) or 0),
                last_grant,
            )
        await self.granter.async_start()


class BonusTotalSensor(GranterEntity, SensorEntity):
    """Gewährte Bonusminuten insgesamt — zählt immer weiter, nie Tagesreset."""

    _attr_has_entity_name = True
    _attr_name = SENSOR_NAME_TOTAL
    _attr_icon = "mdi:counter"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonus_total"

    @property
    def native_value(self) -> int:
        return self.granter.granted_total

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()


class BonusPendingSensor(GranterEntity, SensorEntity):
    """Bonus im Vorrat — vorgemerkt, bis Tageslimit erreicht und Sperre inaktiv."""

    _attr_has_entity_name = True
    _attr_name = SENSOR_NAME_PENDING
    _attr_icon = "mdi:wallet-outline"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonus_pending"

    @property
    def native_value(self) -> int:
        return self.granter.pending

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()


class BonusLastGrantSensor(GranterEntity, SensorEntity):
    """Zeitstempel der letzten Bonusgewährung."""

    _attr_has_entity_name = True
    _attr_name = SENSOR_NAME_LAST_GRANT
    _attr_icon = "mdi:clock-check-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, granter, entry) -> None:
        GranterEntity.__init__(self, granter, entry)
        self._attr_unique_id = f"{entry.entry_id}_bonus_last_grant"

    @property
    def native_value(self) -> datetime | None:
        return self.granter.last_grant

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._async_added()
