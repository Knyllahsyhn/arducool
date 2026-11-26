# Planung Hardware-Revision 2

Stand: 2026-11-26. Sammelt die Entscheidungen und offenen Punkte für rev2.
rev1 ist der Stand auf `main` (Arduino Nano, Commit `460c341`).

## Anlass

- Für den Winterbetrieb sollen zusätzlich die 10 Lüfter im PC geregelt werden,
  damit die Abwärme bis zu einer Schwelltemperatur in den Raum geht.
- Der ATmega328P hat keinen freien 25-kHz-Kanal mehr. Timer1 (D9, D10) treibt
  die Pumpen, Timer2 nutzt OCR2A als TOP und hat damit nur D3 frei.
- Tacho-Auswertung, ein größeres Display und ein Drehgeber sind mit dem Nano
  nur mit Einschränkungen umsetzbar.

## Entscheidungen

| Thema | Festlegung |
|---|---|
| Controller | Raspberry Pi Pico 2 (RP2350) ohne WLAN, als Modul aufgelötet |
| Firmware | Pico SDK direkt, kein Arduino-Core |
| Grafik | LVGL mit eigenem SPI-/DMA-Transfer |
| Versorgung | Komplett aus dem PC-Netzteil, 12 V und 5 V über SATA |
| Display | TFT mit NV3007, 142×428 Pixel, 4-Draht-SPI, kein Touch |
| Bedienung | Drehgeber (EC11-Typ) mit Taster |
| WLAN | Nicht vorgesehen, Verlauf nur auf dem Display |

## Ausgänge

| Kanal | Last | Ansteuerung |
|---|---|---|
| PWM 1 | Pumpe 1 (12 V, DC) | Low-side-FET, Freilaufdiode |
| PWM 2 | Pumpe 2 (12 V, DC) | Low-side-FET, Freilaufdiode |
| PWM 3 | Lüfter am Radiator (3-Pin, nicht PWM-fähig) | Low-side-FET, Freilaufdiode |
| PWM 4 | 10 PC-Lüfter (4-Pin) über PWM-Hub | Open-Drain-Treiber |
| Schalter | 12 V zum PWM-Hub | High-side, P-FET mit N-FET als Pegelwandler |

- PWM-Frequenz 25 kHz. Der RP2350 läuft standardmäßig mit 150 MHz, daraus
  ergibt sich `wrap = 5999` (6000 Stufen).
- Die IRLZ44N aus rev1 sind bei 3,3 V Gate-Spannung nicht spezifiziert und
  haben rund 48 nC Gate-Ladung. Entweder Gate-Treiber (z. B. UCC27517,
  MCP1416) vor den vorhandenen FETs oder kleinere FETs mit R<sub>DS(on)</sub>
  bei 2,5 V spezifiziert. Bei 12 V genügt eine Sperrspannung von 30 V.
- 10 kΩ Pull-down an jedem Gate, damit die FETs beim Booten und Flashen sperren.
- Freilaufdioden SS34 aus rev1 werden übernommen.
- PC-Lüfter: Ihre PWM-Eingänge ziehen intern auf bis zu 5,25 V hoch. Zehn
  davon parallel würden über die Schutzdiode des GPIO in die 3,3-V-Schiene
  speisen. Deshalb Open-Drain-Treiber, 74LVC1G07 (nicht invertierend) oder
  2N7002 (invertierend).
- Viele 4-Pin-Lüfter laufen bei 0 % PWM mit Mindestdrehzahl weiter. Für den
  Sommerbetrieb wird deshalb die 12-V-Leitung zum Hub geschaltet. Die Masse
  der 4-Pin-Lüfter wird nicht unterbrochen, weil sonst PWM- und Tacho-Leitung
  als Rückweg dienen.
- RC-Glied am Gate des P-FET, damit der Einschaltstrom in Hub und Lüfter
  begrenzt bleibt.

## Eingänge

| Signal | Anzahl | Bemerkung |
|---|---|---|
| NTC 10 kΩ, B = 3950 | 2 (bis 3) | Teiler 10k/10k an 3,3 V, ratiometrisch zu ADC_VREF |
| Tacho Lüfter am Radiator | 1 | Nur während der Ein-Phase der PWM gültig, Auswertung per PIO |
| Tacho PC-Lüfter | 1 | Über Anschluss 1 des Hubs, optional Multiplexer (CD4051) für alle 10 |
| Tacho Pumpen | 0 bis 2 | Abhängig davon, ob die Pumpen einen Tacho-Ausgang haben |
| Durchflusssensor | 0 bis 1 | Optional, Hall-Impulsausgang |
| Drehgeber A, B | 2 | Auswertung per PIO (`quadrature_encoder` aus `pico-examples`) |
| Drehgeber-Taster | 1 | Entprellung in Software |
| Raumsensor (DHT22) | 1 | Temperatur und Luftfeuchte für die Umschaltung Winter/Sommer, siehe unten |

- GPIOs des RP2350 vertragen keine 5 V. Tacho-Pull-ups auf 3,3 V, dazu etwa
  1 kΩ in Reihe und eine Klemmdiode.
- Drehgeber: 10 kΩ Pull-up auf 3,3 V, 10 kΩ in Reihe, 10 nF gegen GND. Mit
  externen Pull-ups ist das Erratum E9 des RP2350 (interne Pull-downs) ohne
  Bedeutung.
- Auf dem Pico sind nur GPIO26 bis 28 als ADC nutzbar. Bei mehr als 3 Fühlern
  einen ADS1115 an den I²C-Bus.

## Raumsensor

- Vorgesehen ist ein DHT22: Eindrahtprotokoll, ab 3,3 V, Pull-up 4,7 bis
  10 kΩ an der Datenleitung. Auswertung per PIO, weil das Protokoll
  zeitkritisch ist.
- Messintervall mindestens 2 s. Genauigkeit ±0,5 °C und ±2 bis 5 % Luftfeuchte,
  die Feuchtemessung driftet über die Jahre.
- Alternative: SHT40 oder SHT45 am I²C-Bus, genauer und mit weniger Drift,
  belegt aber 2 GPIOs und ist nur für kurze Leitungen geeignet. Der DHT22
  verträgt ein längeres Kabel.
- Position: mit Abstand zum PC im Raum, außerhalb des Abluftstroms. Am Gehäuse
  misst der Fühler im Winterbetrieb die Abwärme, und die Regelung schaltet die
  PC-Lüfter ab, bevor der Raum warm ist.
- Umschaltung Winter/Sommer mit einer Hysterese von einigen Kelvin und
  Mittelung über mehrere Minuten. Manuelle Übersteuerung über den Drehgeber.

## GPIO-Budget

Der Pico 2 hat 26 nutzbare GPIOs (GP0 bis 22, GP26 bis 28).

| Gruppe | Mindestens | Höchstens |
|---|---|---|
| PWM-Ausgänge (2 Pumpen, Radiator, PC-Lüfter) | 4 | 4 |
| High-side-Schalter für den Hub | 1 | 1 |
| NTCs (ADC, GP26 bis 28) | 2 | 3 |
| Tacho und Durchfluss | 2 | 5 |
| Drehgeber und Taster | 3 | 3 |
| Display | 6 | 6 |
| Raumsensor (DHT22) | 1 | 1 |
| I²C (ADS1115 oder SHT4x) | 0 | 2 |
| Hauptschalter, Status-LED | 0 | 2 |
| **Summe** | **19** | **27** |

- Im üblichen Ausbau sind es etwa 21 GPIOs.
- Alle optionalen Funktionen zusammen überschreiten das Budget um einen GPIO.
- Der Multiplexer für alle 10 Tachos (3 Auswahlleitungen zusätzlich) ist nur
  möglich, wenn auf andere optionale Funktionen verzichtet wird.

## Versorgung und Masse

- 12 V für alle Lasten und 5 V für den Pico aus dem PC-Netzteil. Der Controller
  läuft damit nur, wenn der PC läuft.
- 5 V über eine Schottky-Diode an VSYS, damit beim Flashen über USB die beiden
  5-V-Quellen nicht gegeneinander speisen.
- Ein SATA-Stecker ist mit 1,5 A pro Kontakt auf 4,5 A bei 12 V begrenzt. Für
  Pumpen, Radiator und Hub zusammen reicht das voraussichtlich nicht. Optionen:
  zwei Eingänge oder PCIe 6-Pin bzw. Molex als Haupteinspeisung.
- Massefläche auf der Unterseite durchgehend. Leistungsteil (FETs, Dioden,
  Lastanschlüsse) am Eingangsstecker, Pico und NTC-Teiler am anderen Ende der
  Platine.
- Lastströme fließen auf kürzestem Weg zu den Massekontakten des
  Eingangssteckers und nicht unter Pico und NTC-Teilern hindurch. Zur Größe:
  30 mV Masseversatz entsprechen beim NTC-Teiler um 25 °C etwa 0,8 K.
- Falls die Massefläche geteilt wird: Verbindung an einer Stelle, und alle
  Signale zwischen den Bereichen laufen über diese Verbindung.
- Abblockkondensatoren direkt an den Versorgungspins.

## Display

- NV3007, Module mit 142×428 Pixeln (z. B. 2,79" IPS). Der Treiber kann bis
  168 Spalten, das Panel nutzt 142. Der Versatz (im LVGL-Beispiel 14) muss
  gesetzt werden.
- Framebuffer 142 × 428 × 2 Byte, rund 120 KB.
- Bei 40 bis 60 MHz SPI dauert ein volles Bild 16 bis 24 ms. Quad-SPI ist nicht
  nötig.
- Quer eingebaut entspricht ein Pixel einem Messwert. Bei einem Wert alle 10 s
  zeigt die volle Breite gut 70 Minuten Verlauf.
- 6 GPIOs: SCK, MOSI, CS, DC, RST, Hintergrundbeleuchtung.
- Hintergrundbeleuchtung über einen kleinen N-FET per PWM.
- Kurzes Flachbandkabel mit Masseader neben dem Takt.

## Bedienung

- Drehgeber mit Taster ersetzt den Benchmark-Taster aus rev1.
- Drehen wechselt Ansicht oder Wert, Druck bestätigt, langer Druck geht zurück.
- Betriebsarten (Normal, Benchmark, Winter, Sommer) werden über das Menü
  gewählt.

## Nutzung der PIO

| Aufgabe | Grund |
|---|---|
| Drehgeber | Keine verlorenen Schritte unabhängig von der CPU-Last |
| Tacho Radiator | Messung synchronisiert zur PWM, Störimpulse in der Aus-Phase ausgeblendet |
| Tacho allgemein | Periodenmessung statt Zählung, genaue Werte auch bei niedriger Drehzahl |
| Durchfluss | Wie Tacho |
| Raumsensor (DHT22) | Zeitkritisches Eindrahtprotokoll ohne Busy-Waiting in der CPU |

PWM-Ausgänge und Display-SPI laufen über die Hardware-Peripherie.

## Firmware

- Hardware-Watchdog aktiv. Nach einem Neustart gelten die Grundzustände der
  Hardware, bis die Firmware übernimmt.
- Grundzustände ohne Firmware: Pumpen aus, Lüfter am Radiator aus, Hub ohne
  12 V. Die PWM-Leitung der PC-Lüfter steht bei inaktivem Open-Drain-Ausgang
  auf 100 %.
- Regelung aus rev1 wird übernommen: zwei Hysterese- und Kennliniensätze,
  Kickstart der Pumpen, EMA-Glättung der NTC-Werte.

## Offene Punkte

- [ ] Ströme von Pumpen und Lüftern am Radiator messen bzw. aus den Datenblättern
      entnehmen
- [ ] Danach: FET-Auswahl oder Gate-Treiber, Eingangsstecker
- [ ] Sollen die Pumpen während eines Watchdog-Neustarts aus bleiben?
- [ ] Anzahl der NTCs festlegen
- [ ] Durchflusssensor ja oder nein
- [ ] Tacho-Ausgang an den Pumpen vorhanden?
- [ ] Multiplexer für alle 10 PC-Lüfter oder nur Tacho über den Hub
- [ ] Maximalen SPI-Takt und Strom der Hintergrundbeleuchtung im Datenblatt des
      Displaymoduls prüfen
- [ ] Rastung des Drehgebers (voller oder halber Quadraturzyklus pro Raste)
- [ ] Bleibt der Hauptschalter?
- [ ] Raumsensor: DHT22 oder SHT4x, abhängig von Kabellänge und Einbauort
- [ ] Schwellen und Hysterese für die Umschaltung Winter/Sommer festlegen
- [ ] Pinbelegung für den Pico 2 aufstellen

## Bekannte Abweichungen in rev1

Werden mit rev2 hinfällig, hier nur zur Dokumentation:

- `Timers.cpp`: Phase Correct mit Prescaler 1 und TOP 250 ergibt 32 kHz,
  Kommentar und README nennen 25 kHz.
- `setPWM_25kHz()`: `map(value, 0, 100, 0, 255)` überschreitet TOP 250, ab etwa
  98 % ist der Ausgang dauerhaft High.
- Displaygröße: Schaltplan 0,91" (128×32), `DisplayManager.h` 128×40,
  README 128×64.

## Quellen

- [NV3007 Datenblatt (BuyDisplay)](https://buydisplay.com/download/ic/NV3007.pdf)
- [2.79" 142x428 IPS TFT, NV3007 (BuyDisplay)](https://www.buydisplay.com/2-79-inch-142x428-resolution-ips-tft-lcd-display-nv3007-4-wire-spi)
- [LVGL: NV3007 LCD Controller Driver](https://docs.lvgl.io/9.5/integration/external_display_controllers/nv3007.html)
