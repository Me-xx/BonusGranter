"""Config-Flow: Sensor, Delta, Bonusmenge und Bonusgerät pro Instanz.

Das Bonusgerät wird per Device-Selector aus den Geräten der Family-Link-Integration
gewählt (kein Freitext); gespeichert wird die device_id, der Gerätename wird zur
Laufzeit aus dem Device-Registry aufgelöst.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.selector import (DeviceSelector, DeviceSelectorConfig,
                                              EntitySelector, EntitySelectorConfig)

from .const import (CONF_BONUS_DEVICE_ID, CONF_BONUS_MINUTES, CONF_DELTA, CONF_SENSOR,
                    DEFAULT_BONUS_MINUTES, DEFAULT_DELTA, FAMILYLINK_INTEGRATION, DOMAIN)

STEP_USER_SCHEMA = vol.Schema({
    vol.Required(CONF_SENSOR): EntitySelector(EntitySelectorConfig(domain="sensor")),
    vol.Required(CONF_DELTA, default=DEFAULT_DELTA):
        vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Required(CONF_BONUS_MINUTES, default=DEFAULT_BONUS_MINUTES):
        vol.All(vol.Coerce(int), vol.Range(min=1)),
    vol.Required(CONF_BONUS_DEVICE_ID): DeviceSelector(
        DeviceSelectorConfig(integration=FAMILYLINK_INTEGRATION)),
})


class FamilylinkBonusGranterConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Nimmt Sensor, Delta, Bonusmenge und Bonusgerät (Family Link) entgegen."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> Any:
        errors: dict[str, str] = {}
        if user_input is not None:
            sensor = user_input.get(CONF_SENSOR) or ""
            device_id = user_input.get(CONF_BONUS_DEVICE_ID) or ""
            device = dr.async_get(self.hass).async_get(device_id) if device_id else None
            if not sensor.startswith("sensor."):
                errors[CONF_SENSOR] = "invalid_sensor"
            elif device is None:
                errors[CONF_BONUS_DEVICE_ID] = "invalid_device"
            else:
                await self.async_set_unique_id(sensor)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Bonus Granter ({sensor})",
                    data=user_input,
                )
        return self.async_show_form(step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors)
