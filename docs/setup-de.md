# Automatischer Einrichtungsassistent – Alpha 9.2

Voraussetzung ist ein bereits in LocalThings eingebundener und autorisierter Samsung-Fernseher. LocalThings Energy fordert keine Zugangsdaten an.

1. Einstellungen → Geräte & Dienste → Integration hinzufügen → LocalThings Energy.
2. Bei mehreren geeigneten Fernsehern einen auswählen; ein einzelner wird vorausgewählt.
3. Die empfohlene Quelle übernehmen. Optional die vorläufige Wattberechnung aktivieren.
4. Für Push oder Direktabfrage den experimentellen Lesezugriff ausdrücklich bestätigen.
5. Messwerte und Diagnose prüfen. Neue Einträge lernen das Messintervall aus mehreren Meldungen; dabei kann die erste Wattberechnung etwa eine Stunde dauern.

Bridge hat Vorrang, wenn alle benötigten LocalThings-Energie- und Zeitstempelsensoren vorhanden und aktiviert sind. Ohne diese prüft der Assistent bereits vorhandene Ressourcen und die Verbindung aus bekannten LocalThings-Versionen. Er scannt das Netzwerk nicht, liest keine Schlüssel aus und richtet keine zusätzliche Samsung-Verbindung ein. Die aktive Erfassung beginnt erst nach deiner Bestätigung. Sie kann SmartThings Energy beeinflussen.

Weitere Fernseher werden einzeln hinzugefügt, damit die eigenständigen Konfigurationseinträge und Messjournale erhalten bleiben. Bereits eingerichtete Geräte werden nicht erneut angeboten. Bestehende Geräte, Sensor-IDs, Tarife und Messhistorie bleiben beim Update unverändert. Die Kostenberechnung, physische Messvalidierung und bestätigte Energiestatistik werden dadurch nicht freigeschaltet.

Schalte einen noch nicht erreichbaren TV ein und prüfe LocalThings. Bei unbekannten Adaptern, fehlenden Ressourcen oder Mehrdeutigkeit stoppt die Einrichtung sicher. Der Assistent erfasst keine anderen Gerätetypen.


Alpha 9.1: Die Diagnose zählt Meldungen ohne Energieinhalt, Wiederanmeldungen und Anmeldefehler separat. Der zuletzt gültige Leistungswert bleibt während der laufenden Integration mit ursprünglichem Zeitstempel als historischer Diagnosewert erhalten. Er ist kein aktueller Messwert, wird nicht erneut verbucht und wird nach einem Neustart nicht als Live-Leistung wiederhergestellt.

Installation und bekannte Einschränkungen: [deutsche Anleitung](README-de.md). Bereits geprüfte Modelle: [Kompatibilitätsliste](compatibility.md).
