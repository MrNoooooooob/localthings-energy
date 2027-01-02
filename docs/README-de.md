# LocalThings Energy – deutsche Anleitung

![LocalThings Energy – eigenes Logo](media/brand-header.png)

LocalThings Energy ist eine eigenständige, experimentelle Erweiterung für bereits in LocalThings eingerichtete Samsung-Fernseher – kein offizielles Produkt von LocalThings oder Samsung.

## Versionsschema und Entwicklungsstand

Mit [LocalThings 2027.1.0](https://github.com/mbillow/localthings/releases/tag/2027.1.0) wurde auf kalenderbasierte Versionsnummern (`YYYY.M.RELEASE`: Jahr, Monat, Release/Patch) umgestellt. LocalThings Energy übernimmt dieses Schema mit einem zusätzlichen Alpha-Suffix für Vorabversionen.

| LocalThings Energy | Status | LocalThings-Kompatibilität |
|---|---|---|
| [2027.1.0-alpha.1](https://github.com/MrNoooooooob/localthings-energy/releases/tag/2027.1.0-alpha.1) | Experimentelle Vorabversion | 2027.1.0: CI bestanden; beide vorhandenen TV-Einträge empfangen neue Energiewerte und erhalten ihre Messhistorie. Längerer Stabilitätstest noch offen. |
| [0.1.0-alpha.9.2](https://github.com/MrNoooooooob/localthings-energy/releases/tag/0.1.0-alpha.9.2) | Vorherige experimentelle Vorabversion | Ältere Adapterprofile 0.44.0 / 0.45.0; **nicht mit 2027.1.0 für Push/Direktabfrage kompatibel**. |

Künftig wird die Kompatibilität für jede unterstützte LocalThings-Version einzeln geprüft. Die tatsächliche Neuinstallation über HACS und unabhängige Messvalidierung bleiben noch zu testen.

## So funktioniert die automatische Einrichtung

![Einrichtungsablauf: vorhandene LocalThings-Autorisierung, Energy-Assistent, lokale Energiesensoren](media/setup-de.png)

1. Installiere [LocalThings](https://github.com/mbillow/localthings) zuerst und richte deinen Fernseher dort ein. Falls LocalThings eine Autorisierung benötigt, erfolgt diese ausschließlich im ursprünglichen Einrichtungsprozess.
2. Installiere danach **LocalThings Energy**.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → LocalThings Energy.
4. Der Assistent sucht vorhandene, geeignete LocalThings-Fernseher in Home Assistant. Einen passenden TV wählt er voraus; bei mehreren wählst du einen aus und wiederholst den Vorgang für die übrigen.
5. Übernimm die empfohlene Datenquelle und aktiviere auf Wunsch die experimentelle Wattberechnung. Push und Direktabfrage benötigen deine ausdrückliche Bestätigung.

**Es werden keine Schlüssel ein weiteres Mal benötigt oder automatisch aus Backups ausgelesen.** HACS installiert nur die Integrationen. LocalThings koppelt das Gerät; LocalThings Energy ergänzt die Energieentitäten. Die Erkennung umfasst derzeit ausschließlich Fernseher – keine Waschmaschinen, Kühlschränke oder anderen SmartThings-Geräte.

![Animierter Einrichtungsablauf, schematisch und nicht live aufgezeichnet](media/setup-walkthrough-de.gif)

## Installation

1. Home Assistant ab 2026.12.4 (konservative Mindestversion; diese Version wurde real getestet), eingerichtet mit LocalThings. Wähle die zu deiner LocalThings-Version passende Energy-Vorabversion gemäß obiger Tabelle. Mit LocalThings 2027.1.0 die experimentelle Vorabversion `2027.1.0-alpha.1` auswählen. [Kompatibilität](compatibility.md).
2. In HACS bei benutzerdefinierten Repositorys die Adresse `https://github.com/MrNoooooooob/localthings-energy` als **Integration** hinzufügen.
3. Die als Vorabversion gekennzeichnete Alpha auswählen (ggf. Testversionen aktivieren) und herunterladen. Konfiguration prüfen und neu starten.
4. Über den Einrichtungsassistenten die Fernseher einzeln ergänzen. Neue Einträge benötigen mehrere Meldungen, um das Intervall zu lernen.

Alternativ nur den Ordner `custom_components/localthings_energy` aus dem Quellcodearchiv in den gleichnamigen HA-Konfigurationsordner kopieren. Vorher sichern; keine alten und neuen Dateien mischen. Die bestehende Journalhistorie nicht löschen. Nach der Konfigurationsprüfung neu starten.

## Messwerte

![Beispiel-Dashboard mit ausdrücklich synthetischen Messwerten](media/dashboard-demo-de.png)

Die Grafik ist eine Illustration, kein echtes Home-Assistant-Dashboard oder Messnachweis.

- **Native Leistung:** nur vom Gerät gemeldete Wattwerte mit passender Einheit.
- **Berechneter Mittelwert:** Wh × 3600 / Sekunden. Kein momentaner oder geeichter Wattwert, solange die Messsemantik ungeprüft ist.
- **Leistung nach Priorität:** native Leistung zuerst, sonst optional berechneter Mittelwert.
- **Vorläufige Energie:** lokal erfasste Intervallwerte; nicht als bestätigte Stromkosten- oder Abrechnungsdaten nutzen.
- **Diagnose:** Mess-/Empfangszeit, Intervall, Quelle, Datenqualität und Fehlerzähler.
- Ein historischer Leistungswert wird nicht erneut als Live-Messung verbucht; fehlende Werte werden nicht durch 0 W ersetzt.

Bei den beiden getesteten Modellen kamen Meldungen ungefähr alle 15 Minuten und etwa 15 Minuten verzögert. Andere Geräte können sich anders verhalten. Neue Einträge benötigen häufig etwa eine Stunde bis zum ersten berechneten Mittelwert. Native Wattwerte wurden im bisherigen Live-Test nicht beobachtet.

## Datenschutz

Nur der Programmquellcode, Dokumentation, die öffentlichen Modellbezeichnungen und anonymisierte technische Prüfergebnisse sollen veröffentlicht werden. IP/MAC-Adressen, Geräte-UUIDs, Schlüssel, Tokens, Zertifikate, Backups, private Gerätenamen, Energiejournale und Haushaltshistorie bleiben privat. Der lokale CSV-Export ist nicht zur unredigierten Weitergabe gedacht.

## Stand und Rückmeldungen

![Alpha 9.1: 17 gültige Meldungen von zwei Fernsehern, beobachtete Messabstände von 910–911 Sekunden, keine protokollierten Transport- oder Verarbeitungsfehler im Testzeitraum](media/evidence-de.png)

Die Diagramme zeigen historische Testergebnisse mit LocalThings 0.45.0 und Alpha 9.1 – anonymisierte technische Kennzahlen, keine privaten Verbrauchsverläufe oder geeichten Wattmessungen.

**2027.1.0-alpha.1:** 101 isolierte Tests, die separate HA-Core-Testinstanz mit simulierten Adapterprofilen sowie HACS und Hassfest bestanden. Nach dem Upgrade haben sich zwei vorhandene TV-Einträge erfolgreich für Push angemeldet; ihre bisherige Messhistorie blieb erhalten. Beide Einträge haben je eine neue Energiemeldung angenommen; ein nicht belastbarer Leistungsmittelwert wurde wegen der Update-Lücke korrekt unterdrückt. Langzeitstabilität, echte Wiederverbindung und unabhängige Messgenauigkeit bleiben offen.

95 isolierte Tests bestanden (94 bisherige und ein neuer Regressionstest); der zweistündige Live-Lauf nach Upgrade/Neustart bezog sich auf Alpha 9.1. Eine spätere reine Statusabfrage bestätigte 23 gültige Meldungen seit dem Start, zwei empfangende Push-Kanäle und weiterhin null gemeldete Fehler. Eine Neuinstallation und der Assistent wurden im echten, separaten HA-Core mit simulierten LocalThings-Geräten erfolgreich geprüft. Erstkopplung eines echten TV, HACS-Download, echte Wiederverbindung nach Unterbrechung und unabhängige Messvalidierung bleiben offen. Andere Modellfamilien und Softwareversionen sind nicht garantiert. Bitte später nur anonymisierte Fehlerberichte oder freiwillige Modell-Kompatibilitätsberichte verwenden.

[MIT-Lizenz](../LICENSE) · [Technische Einrichtung](setup-de.md) · [Kompatibilität](compatibility.md) · [Testergebnisse](test-results.md) · [Datenschutz](../SECURITY.md)
