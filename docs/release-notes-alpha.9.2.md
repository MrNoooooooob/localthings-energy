# LocalThings Energy 0.1.0-alpha.9.2 — draft release notes

**Experimental community alpha.** Publish only after the mandatory pre-publication gates have been completed and the project owner expressly approves public visibility. Run the public HACS gate before wider promotion. This is not a stable version or a calibrated energy-meter solution.

## Highlights

- Automatic discovery of eligible, already-configured LocalThings TVs; one Energy config entry per TV.
- Native-first power selection, with optional experimental interval-average power derived from reported Wh.
- Provisional accumulated energy, explicit missing/stale readings, timestamps, quality and transport diagnostics.
- German and English configuration, illustrated setup and anonymized compatibility feedback forms.
- LocalThings remains responsible for authorization; no new SmartThings credentials are required by the Energy extension.

## Evidence

95 isolated tests. An actual clean HA Core 2026.12.4 installation with a synthetic LocalThings adapter passed device selection, consent, native/energy sensor creation, duplicate prevention, simulated reconnect, unload/reload and stable entity identity. A setup-state enum bug was fixed in this candidate. Initial Alpha 9.1 post-restart observation on two TVs: 17 accepted reports, 910–911-second observed spacing, 0 duplicates/rejected/dropped and 0 reconnects or failed subscriptions. Follow-up snapshot: 23 accepted reports, both Push channels receiving. On HA 2026.12.4 / LocalThings 0.45.0. No native watts were observed. The live test did not simulate a real interruption or a clean first-time HACS installation.

## Installation and known limitations

Install LocalThings and configure the TV first. Then add this repository in HACS as an integration and select the explicitly marked alpha version. Follow the [setup guide](setup.md), read the [compatibility matrix](compatibility.md), back up your installation and check configuration before restarting. These steps are not yet verified end-to-end through HACS.

Experimental Push and Direct may affect SmartThings Energy. Only one observer per appliance; prefer passive Bridge where available. Average watts are conditional calculations, not instantaneous readings. Confirmed energy-statistics gate is locked pending independent validation; do not use provisional outputs for billing. No cost tariff by default. TVs only, not all Samsung appliances. More model, adapter, reconnect and clean installation evidence is needed.

Please submit voluntary **sanitized** reports using the issue forms. Never share keys, certificates, identifiers, network addresses, raw measurements, full diagnostics, private names or backups.

## Deutsch

Experimentelle Community-Alpha mit automatischer Erkennung vorhandener LocalThings-Fernseher, optionaler vorläufiger Wattberechnung, Wh-/kWh-Anzeigen und Diagnose. 95 isolierte Tests und separate HA-Neuinstallation mit simulierten Geräten bestanden; in Alpha 9.1 zuvor zunächst 17, beim späteren Statuscheck 23 gültige Meldungen, beide Push-Kanäle aktiv. Native Leistung und unabhängige Messgenauigkeit sind nicht bestätigt. Keine Abrechnungsdaten; noch keine verifizierte HACS-Neuinstallation. [Deutsche Anleitung](README-de.md). Die Veröffentlichung erfolgt erst nach ausdrücklicher Freigabe und den Vorab-Prüfungen; erst nach dem tatsächlichen HACS-Installationstest folgt die breitere Bekanntgabe.
