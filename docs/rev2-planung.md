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
| Versorgung | Komplett aus dem PC-Netzteil, 12 V und 5 V über einen 4-Pin-Peripheriestecker (Molex) |
| Display | TFT mit NV3007, 142×428 Pixel, 4-Draht-SPI, kein Touch |
| Bedienung | Drehgeber (EC11-Typ) mit Taster |
| WLAN | Nicht vorgesehen, Verlauf nur auf dem Display |

## Ausgänge

| Kanal | Last | Ansteuerung |
|---|---|---|
| PWM 1 | Pumpe 1 (12 V, bürstenlos, ohne PWM-Eingang) | Abwärtswandler mit Low-side-FET |
| PWM 2 | Pumpe 2 (12 V, bürstenlos, ohne PWM-Eingang) | Abwärtswandler mit Low-side-FET |
| PWM 3 | 12 Lüfter am Radiator (Arctic P12, 3-Pin) | Abwärtswandler mit Low-side-FET |
| PWM 4 | 10 PC-Lüfter (Lian Li, 4-Pin) über PWM-Hub | Open-Drain-Treiber |
| Schalter | 12 V zum PWM-Hub | High-side, P-FET mit BSS138 als Pegelwandler |

- PWM-Frequenzen bei 150 MHz Systemtakt:
  - PWM 1 bis 3 (Abwärtswandler): 100 kHz, `wrap = 1499` (1500 Stufen).
  - PWM 4 (PC-Lüfter): 25 kHz nach Intel-Spezifikation für 4-Pin-Lüfter,
    `wrap = 5999` (6000 Stufen).
  - Die beiden Kanäle A und B eines PWM-Slice teilen sich den Zähler und
    damit die Frequenz. Bei der Pinbelegung kommen PWM 1 bis 3 auf Slices
    mit 100 kHz, PWM 4 auf einen eigenen Slice. Die Hintergrundbeleuchtung
    kann den Slice von PWM 4 mitbenutzen.
- Leistungsstufen PWM 1 bis 3: IRLZ44N aus rev1, davor Gate-Treiber
  UCC27524 (zwei Kanäle, SOIC-8). Zwei Treiber-ICs für drei Kanäle, ein Kanal
  bleibt frei.
  - Die IRLZ44N sind bei 3,3 V Gate-Spannung nicht spezifiziert und haben
    rund 48 nC Gate-Ladung. Direkt am GPIO wären die Flanken bei 25 kHz zu
    langsam.
  - Der UCC27524 wird aus 12 V versorgt und legt damit 12 V an die Gates
    (V<sub>GS</sub> max. ±16 V). Seine Eingänge erkennen 3,3-V-Pegel
    unabhängig von der Versorgung.
  - Abblockung pro Treiber-IC: 100 nF (X7R, 0603 oder 0805) direkt zwischen
    Pin 6 (VDD) und Pin 3 (GND), daneben 1 µF/25 V. Der 100 nF sitzt näher
    am IC, Leiterbahnen von höchstens wenigen Millimetern, Masseseite per
    Via direkt auf die Massefläche.
  - Die Treiber sitzen zwischen Pico und FETs, nahe an den FETs. Kurze
    Gate-Leitungen, der Gate-Strom fließt über die Source zurück zur
    Treibermasse.
  - ENA und ENB (Pin 1 und 8) haben interne Pull-ups und bleiben offen oder
    gehen an VDD.
  - Kleiner Gate-Widerstand (etwa 10 Ω) zwischen Treiberausgang und Gate.
- 10 kΩ Pull-down an jedem Treibereingang, damit die FETs beim Booten und
  Flashen sperren. Die Eingänge des UCC27524 haben zusätzlich interne
  Pull-downs.
- Die Pumpen sind bürstenlos mit eingebauter Kommutierungselektronik und
  haben keinen PWM-Eingang. An zerhackter Versorgung geht ihre Elektronik in
  jeder Aus-Phase in die Unterspannung. In rev1 ist deshalb nachträglich ein
  Kondensator parallel zu den Pumpen eingebaut. Ohne Spule davor lädt der FET
  ihn in jeder Ein-Phase mit Stromspitzen nach, die nur R<sub>DS(on)</sub>
  und ESR begrenzen.
- rev2 baut PWM 1 bis 3 deshalb als Abwärtswandler mit Low-side-Schalter
  auf. Die Last sieht Gleichspannung U = Tastverhältnis × 12 V.
  - Reihenfolge: +12 V, Last mit 220 µF/25 V (low ESR) parallel, Spule,
    Drain des IRLZ44N.
  - Ströme: Pumpe 0,92 A (Herstellerangabe), Radiator 12 × 0,16 A = 1,92 A.
  - Spule 100 µH, geschirmte SMD-Leistungsspule mit Ferritkern,
    Sättigungsstrom mindestens 3 A, Nennstrom (Erwärmung) mindestens 2,5 A.
    Bemessen für den Radiatorkanal, dieselbe Spule auch für die Pumpen.
  - Rippelstrom bei 100 kHz höchstens
    12 V · 0,25 / (100 µH · 100 kHz) = 0,3 A (bei 50 %). Spitzenstrom am
    Radiator damit etwa 2,1 A, die Reserve bis 3 A deckt den Anlauf ab.
  - Anlauf der 12 Radiatorlüfter: Das Tastverhältnis wird in der Firmware
    über einige hundert Millisekunden hochgefahren, statt sofort auf den
    Zielwert zu springen. Das begrenzt den Einschaltstrom ohne zusätzliche
    Bauteile.
  - Restwelligkeit am Ausgangselko
    0,3 A / (8 · 100 kHz · 220 µF) ≈ 2 mV.
  - SS34 liegt über Last und Spule zusammen (Kathode an +12 V) und führt den
    Spulenstrom in der Aus-Phase.
  - Verluste bei 100 kHz, je Kanal mit Pumpe:
    - Schaltverluste IRLZ44N mit Flanken um 25 ns:
      0,5 · 12 V · 0,92 A · 50 ns · 100 kHz ≈ 30 mW.
    - Gate-Ladung im Treiber: 48 nC · 12 V · 100 kHz ≈ 60 mW pro Kanal,
      rund 0,12 W pro UCC27524 im SOIC-8.
    - SS34: Sie leitet in der Aus-Phase, also mit dem Anteil (1 − D). Der
      Laststrom sinkt mit der Spannung, das Maximum liegt bei D ≈ 0,5. Am
      Radiator etwa 0,96 A · 0,5 V · 0,5 ≈ 0,25 W, bei den Pumpen weniger.
      Schottky-Dioden haben keine Sperrverzögerung, die Frequenz spielt
      dafür keine Rolle.
    - Radiatorkanal: Schaltverluste etwa 60 mW, Leitverluste des IRLZ44N
      (1,92 A)² · 25 mΩ ≈ 0,1 W.
    - Snubber, falls bestückt: 2,2 nF · (12 V)² · 100 kHz ≈ 32 mW.
  - Gegenüber 25 kHz wird die Spule etwa halb so groß. Bei 25 kHz wären
    220 µH nötig.
  - Bürstenlose Pumpen haben eine Mindestspannung zum Anlaufen, oft 6 bis
    7 V. Der Kickstart aus rev1 bleibt.
- Schaltbild einer Stufe: [leistungsstufe.png](schaltbilder/leistungsstufe.png),
  erzeugt mit [zeichnen.py](schaltbilder/zeichnen.py).
- Pufferung der 12 V an den Leistungsstufen: ein Elko 470 µF (low ESR, 25 V)
  für alle drei Stufen und je 100 nF Keramik direkt zwischen Lastanschluss
  (+12 V) und Source des jeweiligen FET. Die Elkos liefern die Stromspitzen
  der PWM, sonst laufen sie über die Zuleitung vom Netzteil.
- Snubber über Drain-Source (10 Ω in Reihe mit 2,2 nF) als Bestückungsoption.
  Wird nur bestückt, wenn das Oszilloskop beim Abschalten Überschwinger zeigt.
  Verlust bei 25 kHz und 12 V etwa 8 mW.
- Ein Kondensator parallel zur Last nur mit Spule davor, wie oben
  beschrieben. Ohne Spule würde der FET ihn bei jedem Einschalten
  kurzschließen.
- Zwischen GPIO und Treibereingang kein RC-Filter, weil er die Flanken
  verschleift. Optional 33 Ω in Reihe gegen Überschwinger auf der Leitung.
- PC-Lüfter: Ihre PWM-Eingänge ziehen intern auf bis zu 5,25 V hoch. Zehn
  davon parallel würden über die Schutzdiode des GPIO in die 3,3-V-Schiene
  speisen. Deshalb Open-Drain-Stufe mit BSS138, 10 kΩ
  Pull-down am Gate.
  - Die Stufe invertiert. Die Firmware setzt dafür die Ausgangspolarität des
    PWM-Kanals um (`pwm_set_output_polarity`).
  - Ohne Firmware sperrt der FET, die Lüfter ziehen die Leitung hoch und
    laufen mit 100 %.
  - Der 74LVC1G07 wäre nicht invertierend, ist aber schlecht erhältlich.
- Viele 4-Pin-Lüfter laufen bei 0 % PWM mit Mindestdrehzahl weiter. Für den
  Sommerbetrieb wird deshalb die 12-V-Leitung zum Hub geschaltet. Die Masse
  der 4-Pin-Lüfter wird nicht unterbrochen, weil sonst PWM- und Tacho-Leitung
  als Rückweg dienen.
- P-FET für den Hub: IRF9540N (TO-220, −100 V, R<sub>DS(on)</sub> 117 mΩ
  bei −10 V). Elektrisch überdimensioniert, gewählt wegen Preis und gleicher
  Bauform wie die IRLZ44N. Für die 10 Lian-Li-Lüfter am Hub liegen keine
  genauen Daten vor, angenommen werden 0,2 A je Lüfter, zusammen 2 A. Am
  FET fallen damit etwa 0,5 W an.
  - 100 kΩ von Gate nach Source (12 V). Der BSS138 zieht das Gate über
    10 kΩ in Reihe nach GND. V<sub>GS</sub> liegt damit bei
    −12 V · 100/110 ≈ −10,9 V, zulässig sind ±20 V.
  - Das Verhältnis der beiden Widerstände muss so bleiben. Ein kleiner
    Pull-up mit großem Reihenwiderstand bildet einen Spannungsteiler, und
    der FET schaltet nicht durch.
- Sanftanlauf über 100 nF von Gate nach Drain. Während des Miller-Plateaus
  fließen etwa 0,8 mA durch die 10 kΩ, die Ausgangsspannung steigt mit rund
  8 V/ms und erreicht 12 V nach etwa 1,5 ms. Das begrenzt den Einschaltstrom
  in Hub und Lüfter. Das Abschalten über 100 kΩ dauert entsprechend länger
  (einige Millisekunden) und ist für einen selten betätigten Schalter
  unkritisch.
- Schaltbild: [hub-schalter.png](schaltbilder/hub-schalter.png).
- Alle vier TO-220 sitzen in einer Reihe auf einem gemeinsamen Kühlkörper.
  - Die Kühlfahne ist bei TO-220 der Drain. Die vier Drains liegen auf vier
    verschiedenen Potenzialen (drei Lastausgänge, 12 V zum Hub). Jeder FET
    braucht deshalb eine Isolierscheibe und eine Isolierbuchse für die
    Schraube. Ohne Isolierung schließt der Kühlkörper die Ausgänge kurz.
  - Nach der Montage mit dem Ohmmeter zwischen Kühlkörper und jeder
    Kühlfahne prüfen.
  - Rechnerisch reicht die Verlustleistung (IRLZ44N bei 2 A und 12 V am Gate
    rund 0,1 W plus Schaltverluste) auch ohne Kühlkörper. Er gibt Reserve
    für höhere Ströme und warme Umgebung im Gehäuse.

## Eingänge

| Signal | Anzahl | Bemerkung |
|---|---|---|
| NTC 10 kΩ, B = 3950 | 2 (bis 3) | Teiler 10k/10k an 3,3 V, ratiometrisch zu ADC_VREF |
| Tacho PC-Lüfter | 1 | Über Anschluss 1 des Hubs, optional Multiplexer (CD4051) für alle 10 |
| Durchflusssensor | 0 bis 1 | Optional, Hall-Impulsausgang |
| Drehgeber A, B | 2 | Auswertung per PIO (`quadrature_encoder` aus `pico-examples`) |
| Drehgeber-Taster | 1 | Entprellung in Software |
| Raumsensor (DHT22) | 1 | Temperatur und Luftfeuchte für die Umschaltung Winter/Sommer, siehe unten |

- Kein Tacho an Pumpen und Radiator. Die Pumpen haben keinen Tacho-Ausgang.
  Beim Low-side-Abwärtswandler liegt der Minuspol der Radiatorlüfter auf
  etwa 12 V · (1 − D), ihr Tachosignal ist ohne Pegelwandlung nicht
  auswertbar und wird nicht gebraucht.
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
| Tacho Hub und Durchfluss | 1 | 2 |
| Drehgeber und Taster | 3 | 3 |
| Display | 6 | 6 |
| Raumsensor (DHT22) | 1 | 1 |
| I²C (ADS1115 oder SHT4x) | 0 | 2 |
| Hauptschalter, Status-LED | 0 | 2 |
| **Summe** | **18** | **24** |

- Alle optionalen Funktionen zusammen belegen 24 der 26 GPIOs.
- Der Multiplexer für alle 10 Tachos braucht 3 Auswahlleitungen zusätzlich.
  Mit ihm sind alle 26 GPIOs belegt, wenn der Hauptschalter entfällt oder die
  Status-LED auf der Platine des Pico (GP25) genutzt wird.

## Schaltplanentwurf

Erzeugt mit [entwurf.py](schaltbilder/entwurf.py), die Blätter sind über
Netznamen verbunden. Grundlage für den Schaltplan in KiCad.

1. [Versorgung und Pico 2](schaltbilder/entwurf-1-versorgung-pico.png)
2. [Leistungsstufen PWM 1 bis 3](schaltbilder/entwurf-2-leistungsstufen.png)
3. [PC-Lüfter über Hub](schaltbilder/entwurf-3-hub.png)
4. [Sensoren, Bedienung, Display](schaltbilder/entwurf-4-sensoren-bedienung-display.png)

## Pinbelegung (Entwurf)

| GPIO | Pin | Funktion | Peripherie |
|---|---|---|---|
| GP0 | 1 | PWM 1, Pumpe 1 | PWM-Slice 0 A, 100 kHz |
| GP1 | 2 | PWM 2, Pumpe 2 | PWM-Slice 0 B, 100 kHz |
| GP2 | 4 | PWM 3, Radiator | PWM-Slice 1 A, 100 kHz |
| GP3 | 5 | frei (Reserve Multiplexer S0) | |
| GP4 | 6 | PWM 4, PC-Lüfter | PWM-Slice 2 A, 25 kHz |
| GP5 | 7 | Hintergrundbeleuchtung | PWM-Slice 2 B, 25 kHz |
| GP6 | 9 | Hub ein | SIO |
| GP7 | 10 | Tacho Hub | PIO |
| GP8 | 11 | Durchfluss (optional) | PIO |
| GP9 | 12 | Hauptschalter (optional) | SIO |
| GP10 | 14 | Drehgeber A | PIO |
| GP11 | 15 | Drehgeber B | PIO, muss auf A + 1 liegen |
| GP12 | 16 | Drehgeber-Taster | SIO |
| GP13 | 17 | DHT22 | PIO |
| GP14 | 19 | I²C1 SDA (optional) | I²C1 |
| GP15 | 20 | I²C1 SCL (optional) | I²C1 |
| GP16 | 21 | frei (Reserve Multiplexer S1) | |
| GP17 | 22 | Display CS | SPI0 CSn |
| GP18 | 24 | Display SCK | SPI0 SCK |
| GP19 | 25 | Display MOSI | SPI0 TX |
| GP20 | 26 | Display DC | SIO |
| GP21 | 27 | Display RST | SIO |
| GP22 | 29 | frei (Reserve Multiplexer S2) | |
| GP26 | 31 | NTC 1 | ADC0 |
| GP27 | 32 | NTC 2 | ADC1 |
| GP28 | 34 | NTC 3 (optional) | ADC2 |

- Die beiden Kanäle eines PWM-Slice teilen sich die Frequenz. Slice 0 und 1
  laufen mit 100 kHz, Slice 2 mit 25 kHz. GP3 (Slice 1 B) wird deshalb nicht
  als PWM genutzt.
- Der Display-Anschluss liegt mit GP17 bis 21 zusammenhängend auf einer
  Seite des Moduls.
- Status-LED: die LED auf dem Pico-Modul (GP25).

## Versorgung und Masse

- 12 V für alle Lasten und 5 V für den Pico aus dem PC-Netzteil. Der Controller
  läuft damit nur, wenn der PC läuft.
- 5 V über eine Schottky-Diode an VSYS, damit beim Flashen über USB die beiden
  5-V-Quellen nicht gegeneinander speisen.
- Ein SATA-Stecker ist mit 1,5 A pro Kontakt auf 4,5 A bei 12 V begrenzt.
  Ströme bei 12 V: Pumpen 2 × 0,92 A, Radiator 12 × 0,16 A = 1,92 A, Hub
  etwa 2 A. PC-Lüfter (Winter) und Radiator (Sommer) laufen nicht
  gleichzeitig, die Firmware schaltet sie gegeneinander. Im Betrieb sind
  es damit höchstens etwa 3,9 A ohne Anlaufströme. SATA wäre damit am
  Limit.
- Einspeisung über einen 4-Pin-Peripheriestecker (Molex) vom Netzteil. Er
  führt 12 V und 5 V und ist pro Kontakt deutlich höher belastbar als SATA.
### Layout und Masseführung

Zweilagige Platine: Unterseite durchgehende Massefläche, Oberseite Signale,
Leistungsbahnen und die AGND-Leitung.

- **Aufteilung:** Leistungsteil (Molex, C1, FETs, Spulen, SS34,
  Lastanschlüsse) am Eingangsstecker, Pico und NTC-Teiler am anderen Ende
  der Platine.
- **Lastströme:** Die Rückströme der Stufen (zusammen bis etwa 3,9 A)
  fließen auf kürzestem Weg zu den Massekontakten des Molex und nicht unter
  Pico und NTC-Teilern hindurch. Im Leistungsbereich dafür eine breite
  Massefläche, die nahe am Molex an einer Stelle in die übrige Fläche
  übergeht. Zur Größe: 30 mV Masseversatz entsprechen beim NTC-Teiler um
  25 °C etwa 0,8 K.
- **Schaltschleifen:** FET-Source, 100 nF der Stufe und C1 liegen dicht
  beieinander. Über diese Schleife laufen die Stromflanken bei 100 kHz.
  Ebenso SS34, Spule und 220 µF eng an der Stufe.
- **Treiber:** Pin 3 (GND) von U1 und U2 so nah wie möglich an die Sources
  der IRLZ44N, 100 nF direkt an Pin 6 und Pin 3. Der Gate-Ladestrom fließt
  über diese Masse zurück.
- **AGND (Pin 33):** Die Masse der NTC-Teiler (NTC-Fußpunkte, 100-nF-Filter,
  Rückleiter von J6 bis J8) läuft als eigene Leiterbahn direkt zu Pin 33,
  ohne Via und ohne Verbindung zur Massefläche. AGND ist auf dem Modul mit
  GND verbunden; eine zweite Verbindung auf der Platine ergäbe eine
  Masseschleife, über die wieder Laststrom fließt. Die Ströme sind klein
  (etwa 0,17 mA je Teiler), eine dünne Bahn genügt.
- **Übrige Signale:** DHT22, Drehgeber, Display und Hub-Tacho bleiben an
  GND. Leitungen vom Pico zum Leistungsteil (PWM1 bis 3) kreuzen die
  Bereichsgrenze an der Übergangsstelle der Masseflächen.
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
- Hintergrundbeleuchtung über einen BSS138 per PWM.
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

### Sprache und Aufbau

- C++ mit dem Pico SDK und CMake. Gründe:
  - LVGL ist eine C-Bibliothek. Unter MicroPython wäre eine selbst gebaute
    Firmware (`lv_micropython`) nötig, deren Bindings der LVGL-Version
    hinterherlaufen, dazu ein C-Modul für den DMA-Transfer zum Display.
  - Der Framebuffer (rund 120 KB) wird statisch angelegt. Unter MicroPython
    teilt er sich den Speicher mit GC-Heap und LVGL-Objekten und kann zur
    Laufzeit an der Fragmentierung scheitern.
  - Die Firmware schaltet Pumpen. GC-Pausen und Laufzeitfehler in selten
    durchlaufenen Zweigen sind unter MicroPython schwer auszuschließen.
  - Die PIO-Programme für Drehgeber, Tacho und DHT22 liegen in
    `pico-examples` in C vor.
  - Die Klassen `Actuator`, `Pump`, `Fan` und `Sensor` aus rev1 sind C++ und
    lassen sich weitgehend übernehmen. Neu geschrieben werden `Timers.*` und
    der Hardwarezugriff.
- MicroPython bleibt für die Inbetriebnahme der Platine nützlich: FETs
  schalten, Tacho und NTCs über die REPL prüfen, ohne Flash-Zyklus.
- Zwei Schichten: eine dünne Hardware-Schicht (PWM, PIO, ADC, SPI/DMA) und
  darüber Regel- und Bedienlogik ohne Aufrufe des SDK.
- Die Regellogik (Hysterese, Kennlinien, Kickstart, Umschaltung
  Winter/Sommer) wird als zweites CMake-Ziel auf dem PC gebaut und dort mit
  einem Test-Framework (GoogleTest oder Catch2) geprüft.
- Kompiliert mit `-fno-exceptions -fno-rtti`. Keine dynamische Allokation
  nach der Initialisierung.
- Zunächst ein Kern. Später kann Kern 1 LVGL und das Display übernehmen,
  damit die Regelung auf Kern 0 ungestört läuft.

## Offene Punkte

- [x] Pumpen haben keinen PWM-Eingang, Ansteuerung als Abwärtswandler
- [x] PWM 1 bis 3 mit 100 kHz
- [ ] Spule auswählen: 100 µH, Sättigungsstrom ≥ 3 A, Nennstrom ≥ 2,5 A
- [x] Pumpenstrom: 0,92 A bei 12 V (Herstellerangabe)
- [x] Radiator: 12 × Arctic P12, 0,16 A bei 12 V
- [ ] PC-Lüfter (Lian Li): Strom nachsehen, angenommen 0,2 A je Lüfter
- [x] Leistungsstufen: IRLZ44N mit Gate-Treiber UCC27524
- [x] Eingangsstecker: Molex (4-Pin-Peripherie)
- [ ] Sollen die Pumpen während eines Watchdog-Neustarts aus bleiben?
- [ ] Anzahl der NTCs festlegen
- [ ] Durchflusssensor ja oder nein
- [x] Kein Tacho an Pumpen (nicht vorhanden) und Radiator (nicht benötigt)
- [ ] Multiplexer für alle 10 PC-Lüfter oder nur Tacho über den Hub
- [ ] Maximalen SPI-Takt und Strom der Hintergrundbeleuchtung im Datenblatt des
      Displaymoduls prüfen
- [ ] Rastung des Drehgebers (voller oder halber Quadraturzyklus pro Raste)
- [ ] Bleibt der Hauptschalter?
- [ ] Raumsensor: DHT22 oder SHT4x, abhängig von Kabellänge und Einbauort
- [ ] Schwellen und Hysterese für die Umschaltung Winter/Sommer festlegen
- [ ] Pinbelegung für den Pico 2 prüfen (Entwurf steht)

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
