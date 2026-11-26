"""Schaltplanentwurf rev2, vier Blätter, verbunden über Netznamen.

Aufruf aus dem Repo-Wurzelverzeichnis:
    uv run --with schemdraw --with matplotlib python docs/schaltbilder/entwurf.py docs/schaltbilder
"""
import sys

import schemdraw
import schemdraw.elements as elm
from schemdraw import logic

schemdraw.use("matplotlib")
OUT = sys.argv[1]
schemdraw.config(fontsize=10)
NET = dict(fontsize=9, color="#1f5fbf")


def netlabel(pt, name, side="right"):
    """Netzname am Punkt pt, ohne zusätzliche Leitung."""
    loc = "right" if side == "right" else "left"
    halign = "left" if side == "right" else "right"
    elm.Label().at(pt).label(name, loc=loc, halign=halign, **NET)


def stub(pt, name, direction="left", length=1.0):
    """Kurze Leitung von pt mit Netzname am Ende."""
    line = elm.Line().at(pt).length(length)
    getattr(line, direction)()
    end = line.end
    netlabel(end, name, side="left" if direction == "left" else "right")
    return end


def title(d, text, at):
    elm.Label().at(at).label(text, fontsize=13, halign="left")


# ======================================================================
# Blatt 1: Versorgung und Pico 2
# ======================================================================
with schemdraw.Drawing(file=f"{OUT}/entwurf-1-versorgung-pico.png", show=False, dpi=130) as d:
    d.config(unit=2)
    title(d, "Blatt 1: Versorgung und Pico 2", (-2, 16))

    # J1 Molex
    j1 = elm.Ic(pins=[
        elm.IcPin(name="P12", pin="1", side="right"),
        elm.IcPin(name="G1", pin="2", side="right"),
        elm.IcPin(name="G2", pin="3", side="right"),
        elm.IcPin(name="P5", pin="4", side="right"),
    ], pinspacing=1.0, edgepadH=0.5, label="J1\nMolex\n4-Pin", lblsize=10).at((0, 10))
    d.add(j1)
    # Pin 1 +12V, 2/3 GND, 4 +5V (Peripheriestecker)
    elm.Line().at(j1.P12).right(2)
    p12 = d.here
    elm.Line().right(1)
    elm.Dot()
    c = elm.Capacitor(polar=True).down().length(2).label("C1\n470 µF\n25 V", loc="bottom")
    elm.Ground()
    elm.Line().at(c.start).right(1.5)
    elm.Dot()
    elm.Capacitor().down().length(2).label("C2\n100 nF", loc="bottom")
    elm.Ground()
    elm.Line().at((p12[0] + 2.5, p12[1])).right(2.5)
    netlabel(d.here, "+12V")

    elm.Line().at(j1.G1).right(0.8)
    elm.Ground()
    elm.Line().at(j1.G2).right(0.8)
    elm.Ground()

    elm.Line().at(j1.P5).right(2)
    elm.Dot()
    p5 = d.here
    elm.Capacitor().down().length(1.6).label("C3\n10 µF", loc="bottom")
    elm.Ground()
    elm.Schottky().at(p5).right().length(2.5).label("D1\nB5819W", loc="top")
    elm.Dot()
    vs = d.here
    elm.Capacitor().down().length(1.6).label("C4\n100 nF", loc="bottom")
    elm.Ground()
    elm.Line().at(vs).right(1.5)
    netlabel(d.here, "VSYS")

    elm.Label().at((-1, 3.4)).label(
        "D1 trennt die 5 V des Netzteils von VBUS, wenn der Pico zum Flashen am USB hängt.\n"
        "Der Pico erzeugt 3V3 selbst (Schaltregler auf dem Modul, bis etwa 300 mA entnehmbar).",
        halign="left", fontsize=9)

    # Pico 2
    left = [("GP0", "1"), ("GP1", "2"), ("GP2", "4"), ("GP3", "5"), ("GP4", "6"),
            ("GP5", "7"), ("GP6", "9"), ("GP7", "10"), ("GP8", "11"), ("GP9", "12"),
            ("GP10", "14"), ("GP11", "15"), ("GP12", "16"), ("GP13", "17"),
            ("GP14", "19"), ("GP15", "20")]
    right = [("GP16", "21"), ("GP17", "22"), ("GP18", "24"), ("GP19", "25"),
             ("GP20", "26"), ("GP21", "27"), ("GP22", "29"), ("GP26", "31"),
             ("GP27", "32"), ("AGND", "33"), ("GP28", "34"), ("ADCVREF", "35"),
             ("V3V3", "36"), ("VSYS", "39"), ("VBUS", "40"), ("GND", "38")]
    pins = [elm.IcPin(name=n, pin=p, side="left") for n, p in reversed(left)]
    pins += [elm.IcPin(name=n, pin=p, side="right") for n, p in reversed(right)]
    u = elm.Ic(pins=pins, pinspacing=0.75, edgepadH=0.6, edgepadW=4,
               label="U3\nRaspberry Pi\nPico 2", lblsize=11).at((22, 1))
    d.add(u)
    lnets = {"GP0": "PWM1", "GP1": "PWM2", "GP2": "PWM3", "GP3": "(frei, MUX S0)",
             "GP4": "PWM4", "GP5": "BL_PWM", "GP6": "HUB_EN", "GP7": "TACHO_HUB",
             "GP8": "FLOW (opt.)", "GP9": "HAUPTSCHALTER (opt.)", "GP10": "ENC_A",
             "GP11": "ENC_B", "GP12": "ENC_SW", "GP13": "DHT", "GP14": "SDA (opt.)",
             "GP15": "SCL (opt.)"}
    rnets = {"GP16": "(frei, MUX S1)", "GP17": "LCD_CS", "GP18": "LCD_SCK",
             "GP19": "LCD_MOSI", "GP20": "LCD_DC", "GP21": "LCD_RST",
             "GP22": "(frei, MUX S2)", "GP26": "NTC1", "GP27": "NTC2",
             "GP28": "NTC3 (opt.)", "ADCVREF": "ADC_VREF", "V3V3": "+3V3",
             "VSYS": "VSYS", "VBUS": "(VBUS, nur USB)"}
    for n, net in lnets.items():
        stub(getattr(u, n), net, "left", 1.2)
    for n, net in rnets.items():
        stub(getattr(u, n), net, "right", 1.2)
    elm.Line().at(u.GND).right(0.8)
    elm.Ground()
    elm.Line().at(u.AGND).right(0.8)
    elm.Ground().label("AGND", loc="right", fontsize=9)
    elm.Label().at((14, -0.6)).label(
        "Nur verwendete Pins gezeichnet. Übrige GND-Pins (3, 8, 13, 18, 23, 28) an die Massefläche.\n"
        "ADC_VREF ist auf dem Modul über 200 Ω aus 3V3 gespeist, die NTC-Teiler hängen daran (ratiometrisch).\n"
        "AGND (Pin 33) ist auf dem Modul mit GND verbunden. Auf der Platine nur die NTC-Masse daran, eigene Leitung.",
        halign="left", fontsize=9)


# ======================================================================
# Blatt 2: Leistungsstufen PWM 1 bis 3
# ======================================================================
def stage(d, x0, name, net_in, drv, load_lbl, ref):
    """Low-side-Abwärtswandler, x0 = linke Kante der Stufe."""
    TOP, GND = 12, 0
    A, B, D = (x0 + 6, TOP), (x0 + 6, 8.5), (x0 + 6, 5)
    elm.Dot().at(A)
    elm.Motor().at(A).to(B).label(load_lbl, loc="top", ofst=0.25)
    elm.Dot().at((x0 + 7.5, TOP))
    elm.Capacitor(polar=True).at((x0 + 7.5, TOP)).to((x0 + 7.5, 8.5)).label(
        f"C{ref[0]}\n220 µF", loc="bottom", ofst=0.2)
    elm.Line().at((x0 + 7.5, 8.5)).to(B)
    elm.Dot().at(B)
    elm.Inductor2(loops=4).at(B).to(D).label(f"L{ref[1]}\n100 µH", loc="top", ofst=0.25)
    elm.Dot().at(D)
    elm.Line().at(D).to((x0 + 9, 5))
    elm.Schottky().at((x0 + 9, 5)).to((x0 + 9, TOP)).label(f"D{ref[2]}\nSS34", loc="bottom", ofst=0.2)
    elm.Dot().at((x0 + 9, TOP))
    elm.Dot().at((x0 + 10.2, TOP))
    elm.Capacitor().at((x0 + 10.2, TOP)).to((x0 + 10.2, GND)).label(
        f"C{ref[3]}\n100 nF", loc="bottom", ofst=0.2)
    elm.Dot().at((x0 + 10.2, GND))

    q = elm.NFet(bulk=True).anchor("drain").at(D).theta(0).reverse()
    d.add(q)
    elm.Label().at((D[0] + 0.25, q.gate[1] - 0.6)).label(f"Q{ref[4]}\nIRLZ44N", halign="left", fontsize=9)
    elm.Line().at(q.source).to((q.source[0], GND))
    elm.Dot().at((q.source[0], GND))

    g = q.gate
    elm.Resistor().at(g).to((g[0] - 2, g[1])).label(f"R{ref[5]}\n10 Ω", loc="top")
    b = logic.Buf().at((g[0] - 2, g[1])).right().anchor("out")
    b.label(drv, loc="bottom", ofst=0.35)
    d.add(b)
    elm.Line().at(b.in1).left(0.6)
    elm.Dot()
    n = d.here
    elm.Line().left(0.6)
    netlabel(d.here, net_in, side="left")
    elm.Resistor().at(n).down().to((n[0], GND)).label(f"R{ref[6]}\n10 kΩ", loc="bottom")
    elm.Dot().at((n[0], GND))
    elm.Label().at((x0 + 4, -1)).label(name, fontsize=11)


with schemdraw.Drawing(file=f"{OUT}/entwurf-2-leistungsstufen.png", show=False, dpi=130) as d:
    d.config(unit=2)
    title(d, "Blatt 2: Leistungsstufen PWM 1 bis 3 (Low-side-Abwärtswandler, 100 kHz)", (-4, 14.5))
    TOP, GND = 12, 0
    elm.Line().at((-4, TOP)).to((37, TOP))
    netlabel((-4, TOP), "+12V", side="left")
    elm.Line().at((-4, GND)).to((37, GND))
    netlabel((-4, GND), "GND", side="left")

    # Refs: (C_out, L, D, C_hf, Q, R_gate, R_pd)
    stage(d, 0, "PWM 1: Pumpe 1 (J2)", "PWM1", "U1A", "J2\nPumpe 1", (10, 1, 2, 11, 1, 1, 2))
    stage(d, 12.5, "PWM 2: Pumpe 2 (J3)", "PWM2", "U1B", "J3\nPumpe 2", (12, 2, 3, 13, 2, 3, 4))
    stage(d, 25, "PWM 3: Radiator, 12 × P12 (J4)", "PWM3", "U2A", "J4\nRadiator", (14, 3, 4, 15, 3, 5, 6))

    # Treiber-ICs mit Abblockung
    conn = {
        "U1": {"INA": "PWM1", "INB": "PWM2", "OUTA": "zu R1 (Q1)", "OUTB": "zu R3 (Q2)"},
        "U2": {"INA": "PWM3", "OUTA": "zu R5 (Q3)", "OUTB": "offen"},
    }
    for x, ref in [(3, "U1"), (17, "U2")]:
        y = -9
        drv = elm.Ic(pins=[
            elm.IcPin(name="INB", pin="4", side="left"),
            elm.IcPin(name="GND", pin="3", side="left"),
            elm.IcPin(name="INA", pin="2", side="left"),
            elm.IcPin(name="ENA", pin="1", side="left"),
            elm.IcPin(name="OUTB", pin="5", side="right"),
            elm.IcPin(name="VDD", pin="6", side="right"),
            elm.IcPin(name="OUTA", pin="7", side="right"),
            elm.IcPin(name="ENB", pin="8", side="right"),
        ], pinspacing=1.0, edgepadH=0.5, edgepadW=1.6,
            label=f"{ref}\nUCC27524", lblsize=10).theta(0).at((x, y))
        d.add(drv)
        for pin, net in conn[ref].items():
            side = "left" if pin.startswith("IN") else "right"
            stub(getattr(drv, pin), net, side, 1.0 if side == "left" else 0.8)
        elm.Line().at(drv.VDD).right(4.5)
        elm.Dot()
        v = d.here
        elm.Line().up(1.2)
        netlabel(d.here, "+12V")
        elm.Line().at(v).right(1.2)
        elm.Dot()
        v2 = d.here
        elm.Capacitor().down().length(2.2).label("100 nF", loc="bottom")
        elm.Ground()
        elm.Line().at(v2).right(1.4)
        elm.Capacitor().down().length(2.2).label("1 µF", loc="bottom")
        elm.Ground()
        elm.Line().at(drv.GND).left(1.0)
        elm.Ground()
        if ref == "U2":
            elm.Line().at(drv.INB).left(1.0)
            elm.Ground()
    elm.Label().at((31, -6)).label(
        "Pinbelegung UCC27524 (SOIC-8): 1 ENA, 2 INA, 3 GND, 4 INB,\n"
        "5 OUTB, 6 VDD, 7 OUTA, 8 ENB. ENA/ENB offen (interne Pull-ups).\n"
        "100 nF direkt an Pin 6/3, 1 µF daneben.\n\n"
        "Optional je Stufe: Snubber 10 Ω + 2,2 nF über Drain-Source.\n"
        "Eingangspuffer C1 (470 µF) sitzt auf Blatt 1 am Molex-Stecker,\n"
        "räumlich direkt neben den Leistungsstufen.\n"
        "Q1 bis Q3 und Q5 isoliert auf gemeinsamem Kühlkörper.",
        halign="left", fontsize=9)


# ======================================================================
# Blatt 3: PC-Lüfter über Hub
# ======================================================================
with schemdraw.Drawing(file=f"{OUT}/entwurf-3-hub.png", show=False, dpi=130) as d:
    d.config(unit=2)
    title(d, "Blatt 3: PC-Lüfter über PWM-Hub (Winterbetrieb)", (-3, 13))
    TOP = 11

    # Hub-Schalter
    elm.Line().at((-1, TOP)).to((7, TOP))
    netlabel((-1, TOP), "+12V", side="left")
    elm.Dot().at((7, TOP))
    elm.Line().at((7, TOP)).to((7, TOP - 1.5))
    p = elm.PFet(bulk=True).anchor("source").at((7, TOP - 1.5)).theta(0).reverse()
    d.add(p)
    dx = p.drain[0]
    elm.Label().at((dx + 0.3, p.gate[1])).label("Q5\nIRF9540N", halign="left", fontsize=9)
    G = 4
    elm.Dot().at((G, TOP))
    elm.Resistor().at((G, TOP)).to((G, p.gate[1])).label("R7\n100 kΩ", loc="top")
    elm.Dot().at((G, p.gate[1]))
    elm.Line().at((G, p.gate[1])).to(p.gate)
    elm.Line().at((G, p.gate[1])).to((G, 5.5))
    elm.Dot().at((G, 5.5))
    elm.Capacitor().at((G, 5.5)).to((dx, 5.5)).label("C16 100 nF", loc="bottom")
    elm.Dot().at((dx, 5.5))
    elm.Resistor().at((G, 5.5)).to((G, 3)).label("R8\n10 kΩ", loc="top")
    n = elm.NFet().anchor("drain").at((G, 3)).theta(0).reverse()
    d.add(n)
    elm.Label().at((G + 0.9, n.gate[1])).label("Q6\nBSS138", halign="left", fontsize=9)
    elm.Ground().at(n.source)
    elm.Line().at(n.gate).left(1.2)
    elm.Dot()
    gp = d.here
    elm.Line().left(0.8)
    netlabel(d.here, "HUB_EN", side="left")
    elm.Resistor().at(gp).down().length(1.8).label("R9\n10 kΩ", loc="bottom")
    elm.Ground()
    elm.Line().at(p.drain).to((dx, 1))
    hub12 = (dx, 1)

    # J5 Hub-Eingang (4-Pin-Lüfterbuchse). Reihenfolge im Bild: oben +12V, unten PWM.
    j5 = elm.Ic(pins=[
        elm.IcPin(name="P4", pin="4 PWM", side="left"),
        elm.IcPin(name="P3", pin="3 Tacho", side="left"),
        elm.IcPin(name="P1", pin="1 GND", side="left"),
        elm.IcPin(name="P2", pin="2 +12V", side="left"),
    ], pinspacing=1.6, edgepadH=0.5, edgepadW=1.5,
        label="J5\nPWM-Hub\n4-Pin\n47053-1000", lblsize=9).theta(0).at((22, -1)).anchor("P2")
    d.add(j5)
    elm.Line().at(hub12).to((hub12[0], j5.P2[1]))
    elm.Line().at((hub12[0], j5.P2[1])).to(j5.P2)
    elm.Line().at(j5.P1).left(0.7)
    elm.Ground()

    # Tacho
    elm.Line().at(j5.P3).left(3.5)
    elm.Dot()
    t = d.here
    elm.Resistor().up().length(2.2).label("R11\n10 kΩ", loc="bottom")
    netlabel(d.here, "+3V3")
    elm.Resistor().at(t).left().length(2.2).label("R12\n1 kΩ", loc="top")
    elm.Dot()
    tt = d.here
    elm.Line().left(1.2)
    netlabel(d.here, "TACHO_HUB", side="left")
    elm.Schottky().at(tt).up().length(1.8).label("D5a", loc="bottom")
    netlabel(d.here, "+3V3")
    elm.Schottky().at(tt).down().length(1.6).reverse().label("D5b", loc="bottom")
    elm.Ground()
    elm.Label().at((tt[0] - 4.5, tt[1] + 2.2)).label("D5 = BAT54S\n(Doppeldiode)", halign="left", fontsize=9)

    # PWM-Stufe
    elm.Line().at(j5.P4).left(1.2)
    pw = d.here
    q7 = elm.NFet().anchor("drain").at(pw).theta(0).reverse()
    d.add(q7)
    elm.Label().at((pw[0] + 0.3, q7.gate[1] - 0.9)).label("Q7\nBSS138", halign="left", fontsize=9)
    elm.Ground().at(q7.source)
    elm.Line().at(q7.gate).left(1.2)
    elm.Dot()
    g7 = d.here
    elm.Line().left(0.8)
    netlabel(d.here, "PWM4", side="left")
    elm.Resistor().at(g7).down().length(1.8).label("R10\n10 kΩ", loc="bottom")
    elm.Ground()

    elm.Label().at((-2, -7)).label(
        "Hub-Schalter: V_GS = −12 V · 100/110 ≈ −10,9 V. C16 begrenzt den Anstieg auf ca. 8 V/ms (Sanftanlauf).\n"
        "PWM-Stufe invertiert: Firmware setzt pwm_set_output_polarity. Ohne Firmware sperrt Q7, die Lüfter laufen mit 100 %,\n"
        "solange der Hub 12 V hat. Ohne Firmware ist Q5 aber aus (R9 hält Q6 gesperrt), der Hub also stromlos.\n"
        "Tacho: Open-Collector der Lüfter, Pull-up auf 3,3 V, 1 kΩ in Reihe, BAT54S klemmt auf 3,3 V und GND.",
        halign="left", fontsize=9)


# ======================================================================
# Blatt 4: Sensoren, Bedienung, Display
# ======================================================================
with schemdraw.Drawing(file=f"{OUT}/entwurf-4-sensoren-bedienung-display.png", show=False, dpi=130) as d:
    d.config(unit=2)
    title(d, "Blatt 4: Sensoren, Bedienung, Display", (-2, 15))

    # NTC-Teiler
    for i, x in enumerate([0, 4, 8]):
        nr = i + 1
        top = (x, 12)
        netlabel((x - 0.1, 12.4), "ADC_VREF", side="right")
        elm.Resistor().at(top).down().length(2.2).label(f"R{20 + nr}\n10 kΩ\n0,1 %", loc="bottom")
        elm.Dot()
        m = d.here
        elm.Thermistor().down().length(2.2).label(f"NTC{nr}\nJ{5 + nr}", loc="bottom")
        elm.Ground().label("AGND", loc="right", fontsize=8)
        elm.Line().at(m).left(1.2)
        elm.Dot()
        mm = d.here
        elm.Capacitor().down().length(1.6).label("100 nF", loc="top")
        elm.Ground().label("AGND", loc="right", fontsize=8)
        elm.Line().at(mm).up(1.2)
        netlabel(d.here, f"NTC{nr}" + (" (opt.)" if nr == 3 else ""), side="left")

    # DHT22
    dht = elm.Ic(pins=[
        elm.IcPin(name="GND", pin="4 GND", side="left"),
        elm.IcPin(name="NC", pin="3 NC", side="left"),
        elm.IcPin(name="DATA", pin="2 DATA", side="left"),
        elm.IcPin(name="VDD", pin="1 VDD", side="right"),
    ], pinspacing=1.0, edgepadH=0.5, edgepadW=1.5,
        label="J9\nDHT22", lblsize=9).theta(0).at((20, 8)).anchor("DATA")
    d.add(dht)
    elm.Line().at(dht.GND).left(0.8)
    elm.Ground()
    elm.Line().at(dht.DATA).left(1.5)
    elm.Dot()
    dd = d.here
    elm.Resistor().up().length(1.6).label("R24\n4,7 kΩ", loc="bottom")
    netlabel(d.here, "+3V3")
    elm.Line().at(dd).left(1.5)
    netlabel(d.here, "DHT", side="left")
    elm.Line().at(dht.VDD).right(1.2)
    elm.Dot()
    vv = d.here
    elm.Line().right(1.0)
    netlabel(d.here, "+3V3")
    elm.Capacitor().at(vv).down().length(1.6).label("100 nF", loc="bottom")
    elm.Ground()

    # Drehgeber
    y0 = 2
    for k, (sig, net) in enumerate([("A", "ENC_A"), ("B", "ENC_B"), ("SW", "ENC_SW")]):
        x = k * 4.5
        elm.Dot().at((x, y0))
        elm.Resistor().at((x, y0)).up().length(1.6).label("10 kΩ", loc="bottom")
        netlabel(d.here, "+3V3")
        elm.Resistor().at((x, y0)).right().length(2).label("10 kΩ", loc="top")
        elm.Dot()
        e = d.here
        elm.Capacitor().down().length(1.4).label("10 nF", loc="bottom")
        elm.Ground()
        elm.Line().at(e).right(0.6)
        netlabel(d.here, net)
        elm.Line().at((x, y0)).down(1.2)
        elm.Label().at((x - 0.2, y0 - 1.6)).label(f"SW1-{sig}", halign="right", fontsize=9)
    elm.Label().at((0, y0 - 2.6)).label(
        "SW1: Drehgeber EC11 mit Taster. A, B und Taster schalten gegen GND (gemeinsamer Pin C bzw. Tasterpin an GND).",
        halign="left", fontsize=9)

    # Display
    lcd = elm.Ic(pins=[
        elm.IcPin(name="BLK", pin="LEDK", side="left"),
        elm.IcPin(name="BLA", pin="LEDA", side="left"),
        elm.IcPin(name="RST", pin="RST", side="left"),
        elm.IcPin(name="DC", pin="DC", side="left"),
        elm.IcPin(name="CS", pin="CS", side="left"),
        elm.IcPin(name="MOSI", pin="SDA", side="left"),
        elm.IcPin(name="SCK", pin="SCL", side="left"),
        elm.IcPin(name="GND", pin="GND", side="left"),
        elm.IcPin(name="VCC", pin="VCC", side="left"),
    ], pinspacing=1.0, edgepadH=0.5, edgepadW=2.0,
        label="J10\nTFT 2,79\"\nNV3007\n142×428", lblsize=9).theta(0).at((36, 8)).anchor("CS")
    d.add(lcd)
    for pin, net in [("VCC", "+3V3"), ("SCK", "LCD_SCK"), ("MOSI", "LCD_MOSI"),
                     ("CS", "LCD_CS"), ("DC", "LCD_DC"), ("RST", "LCD_RST")]:
        stub(getattr(lcd, pin), net, "left", 1.5)
    stub(lcd.GND, "GND", "left", 1.5)
    elm.Resistor().at(lcd.BLA).left().length(2.5).label("R25 (Datenblatt)", loc="bottom", fontsize=8)
    netlabel(d.here, "+3V3", side="left")
    elm.Line().at(lcd.BLK).left(1.0)
    bk = d.here
    q8 = elm.NFet().anchor("drain").at(bk).theta(0).reverse()
    d.add(q8)
    elm.Label().at((bk[0] + 0.3, q8.gate[1] - 0.9)).label("Q8\nBSS138", halign="left", fontsize=9)
    elm.Ground().at(q8.source)
    elm.Line().at(q8.gate).left(1.2)
    elm.Dot()
    g8 = d.here
    elm.Line().left(0.6)
    netlabel(d.here, "BL_PWM", side="left")
    elm.Resistor().at(g8).down().length(1.6).label("10 kΩ", loc="bottom")
    elm.Ground()

    elm.Label().at((14, -3.5)).label(
        "Optional, nicht gezeichnet: Durchflusssensor an FLOW (Beschaltung wie Tacho, Blatt 3),\n"
        "I²C (SDA/SCL, je 4,7 kΩ an +3V3) für ADS1115 oder SHT4x, Hauptschalter an GP9 gegen GND mit Pull-up.\n"
        "Anschlussbelegung des Displaymoduls und Vorwiderstand der Hintergrundbeleuchtung nach Datenblatt prüfen.",
        halign="left", fontsize=9)
