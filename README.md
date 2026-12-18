# Family Link Bonus Granter

Home-Assistant-Integration (HACS / custom component), die Family-Link-Bonuszeit
(z. B. auf einem Kind-Gerät wie `SM-A176B`) anhand eines beliebigen Sensors
automatisch gewährt — z. B. `sensor.phase6_<mitglied>_vokabeln_heute` aus der
phase6-Integration.

## Funktionsweise

Pro Config-Eintrag (Instanz = ein Bonusgerät) wird ein Sensor (z. B. „Vokabeln
gelernt") überwacht. Bei jeder **Delta-Überschreitung** (konfigurierter Schwellenwert
gegenüber dem zuletzt gemerkten Sensorwert) wird die konfigurierte **Bonusmenge**
auf dem gewählten **Bonusgerät** gewährt (`button.<gerät>_<n>min`) — oder in den
**Vorrat** gelegt, solange das Tageslimit des Geräts nicht erreicht ist
(`binary_sensor.<gerät>_daily_limit_reached != on`) bzw. die **Bonus-Sperre** aktiv
ist. Beim Erreichen des Tageslimits bzw. Aufheben der Sperre wird ein offener Vorrat
sofort nachgewährt. Der Sensorwert wird bei jeder Bonusgewährung gemerkt, sodass erst
eine erneute Schwellenüberschreitung den nächsten Bonus auslöst. Fällt der Sensorwert
(z. B. Tagesreset um 00:00), werden die Tageszähler zurückgesetzt.

## Installation (HACS)

1. Dieses Repo in HACS als benutzerdefiniertes Repository hinzufügen
   (Kategorie: **Integration**).
2. „Family Link Bonus Granter" installieren und Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → **„Family Link Bonus Granter"**.

Manuelle Installation: `custom_components/familylink_bonus_granter/` nach
`/config/custom_components/familylink_bonus_granter/` kopieren, HA neu starten.

## Einrichtung (Config Flow)

| Feld | Bedeutung |
| --- | --- |
| Sensor | zu überwachender Sensor (z. B. `sensor.tool1_max_vokabeln_heute`) |
| Delta | Schwellenwert pro Grant (Default 30) |
| Bonusmenge | Minuten pro Grant (Default 15) — später am Gerät änderbar |
| Bonusgerät | Device-Selector: Geräte der Family-Link-Integration |

## Entities pro Instanz (Gerät)

- **Bonus heute** (`..._bonus_heute`) — gewährte Minuten heute; Eigenschaften:
  `vorgemerkter_bonus`, `gewaehrter_bonus`, `gewaehrter_bonus_gesamt`, `bonusmenge`,
  `bonus_geraet`, `bonus_sperre`, `letzte_bonusgewaehrung`, `sensorwert_bei_bonus`
- **Bonus gesamt** (`..._bonus_gesamt`) — zählt immer weiter (`total_increasing`),
  zurücksetzbar per Service `familylink_bonus_granter.reset_granted_total`
- **Bonus im Vorrat** (`..._bonus_im_vorrat`)
- **Letzte Bonusgewährung** (`..._letzte_bonusgewaehrung`) — Zeitstempel
- **Bonus sperre** (`..._bonus_sperre`, Switch) — Sperre aktiv: keine Auszahlung,
  nur Vorrat
- **Bonusmenge** (`..._bonusmenge`, Number) — Bonusmenge direkt am Gerät änderbar

## Services

- `familylink_bonus_granter.reset_granted_total` — setzt „Bonus gesamt" auf 0
  (optional mit Feld `bonus_device` auf eine Instanz eingeschränkt)

## Voraussetzungen

- Die Family-Link-Integration (z. B. HAFamilyLink) muss eingerichtet sein; das
  Bonusgerät benötigt `button.<gerät>_<n>min` und
  `binary_sensor.<gerät>_daily_limit_reached`.
- Bonus wirkt nur bei erreichtem Tageslimit des Geräts.

## Lizenz

MIT — siehe [LICENSE](LICENSE).
