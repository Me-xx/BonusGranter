"""Konstanten für familylink_bonus_granter."""

DOMAIN = "familylink_bonus_granter"

CONF_SENSOR = "sensor"
CONF_DELTA = "delta"
CONF_BONUS_MINUTES = "bonus_minutes"
CONF_BONUS_DEVICE = "bonus_device"        # legacy: Freitext (ältere Config-Einträge)
CONF_BONUS_DEVICE_ID = "bonus_device_id"  # device_id aus dem Device-Registry (Family Link)

# Integration, deren Geräte im Config Flow als Bonusgerät wählbar sind
FAMILYLINK_INTEGRATION = "familylink"

DEFAULT_DELTA = 30
DEFAULT_BONUS_MINUTES = 15
DEFAULT_BONUS_DEVICE = "SM-A176B"

SENSOR_NAME_TODAY = "Bonus heute"
SENSOR_NAME_TOTAL = "Bonus gesamt"
SENSOR_NAME_PENDING = "Bonus im Vorrat"
SENSOR_NAME_LAST_GRANT = "Letzte Bonusgewährung"
SWITCH_NAME_LOCK = "Bonus sperre"
NUMBER_NAME_BONUS = "Bonusmenge"

# Eigenschaften (Attribute) des Sensors "Bonus heute" pro Instanz
ATTR_PENDING = "vorgemerkter_bonus"
ATTR_GRANTED = "gewaehrter_bonus"
ATTR_TOTAL = "gewaehrter_bonus_gesamt"
ATTR_BONUS_MINUTES = "bonusmenge"
ATTR_BONUS_DEVICE = "bonus_geraet"
ATTR_LAST_SENSOR_VALUE = "sensorwert_bei_bonus"
ATTR_LOCK = "bonus_sperre"
ATTR_LAST_GRANT = "letzte_bonusgewaehrung"

SERVICE_RESET_TOTAL = "reset_granted_total"
