"""Schaltbilder für docs/rev2-planung.md.

Aufruf aus dem Repo-Wurzelverzeichnis:
    uv run --with schemdraw --with matplotlib python docs/schaltbilder/zeichnen.py docs/schaltbilder
"""
import sys
import schemdraw
import schemdraw.elements as elm
from schemdraw import logic

schemdraw.use("matplotlib")
out = sys.argv[1]
schemdraw.config(fontsize=11)

# ---------- Leistungsstufe (eine von drei) ----------
with schemdraw.Drawing(file=f"{out}/leistungsstufe.png", show=False, dpi=150) as d:
    d.config(unit=2)
    TOP, GND = 12, 0
    L, R = -6, 15

    # Schienen
    elm.Line().at((L, TOP)).to((R, TOP))
    elm.Label().at((L, TOP)).label("+12 V (Molex)", loc="left", halign="right")
    elm.Line().at((L, GND)).to((R, GND))
    elm.Label().at((L, GND)).label("GND", loc="left", halign="right")

    # Eingangspuffer, gemeinsam
    elm.Dot().at((L + 1, TOP))
    elm.Capacitor(polar=True).at((L + 1, TOP)).to((L + 1, GND)).label(
        "470 µF / 25 V\nlow ESR\n1× gemeinsam\nfür alle Stufen", loc="bottom", ofst=0.3)
    elm.Dot().at((L + 1, GND))

    # Last mit Ausgangskondensator
    A, B, D = (8, TOP), (8, 8), (8, 5)
    elm.Dot().at(A)
    elm.Motor().at(A).to(B).label("Pumpe /\nLüfter", loc="top", ofst=0.3)
    elm.Dot().at((10, TOP))
    elm.Capacitor(polar=True).at((10, TOP)).to((10, 8)).label("220 µF\n25 V", loc="bottom", ofst=0.3)
    elm.Line().at((10, 8)).to(B)
    elm.Dot().at(B)
    elm.Inductor2(loops=4).at(B).to(D).label("100 µH\nIsat ≥ 3 A", loc="top", ofst=0.3)
    elm.Dot().at(D)

    # Freilaufdiode über Last + Spule
    elm.Line().at(D).to((12, 5))
    elm.Schottky().at((12, 5)).to((12, TOP)).label("SS34", loc="bottom", ofst=0.3)
    elm.Dot().at((12, TOP))

    # Snubber optional, rechts vom FET
    elm.Dot().at((10.8, 5))
    elm.Resistor().at((10.8, 5)).to((10.8, 3)).label("10 Ω", loc="bottom").linestyle("--")
    elm.Capacitor().at((10.8, 3)).to((10.8, 1.2)).label("2,2 nF", loc="bottom").linestyle("--")
    elm.Line().at((10.8, 1.2)).to((10.8, GND)).linestyle("--")
    elm.Label().at((11.1, 0.6)).label("Snubber, optional", loc="right", halign="left", fontsize=9)
    elm.Dot().at((10.8, GND))

    # Keramik direkt an der Stufe
    elm.Dot().at((14, TOP))
    elm.Capacitor().at((14, TOP)).to((14, GND)).label("100 nF\nan der Stufe", loc="bottom", ofst=0.3)
    elm.Dot().at((14, GND))

    # FET
    q = elm.NFet(bulk=True).anchor("drain").at(D).theta(0).reverse()
    pass
    d.add(q)
    elm.Label().at((q.drain[0] + 0.3, q.gate[1])).label("IRLZ44N", loc="right", halign="left")
    elm.Line().at(q.source).to((q.source[0], GND))
    elm.Dot().at((q.source[0], GND))

    # Gate-Ansteuerung
    g = q.gate
    elm.Resistor().at(g).to((g[0] - 2.5, g[1])).label("10 Ω", loc="top")
    drv = logic.Buf().at((g[0] - 2.5, g[1])).right().anchor("out")
    drv.label("½ UCC27524\nVDD 12 V", loc="bottom", ofst=0.5)
    d.add(drv)
    elm.Resistor().endpoints(drv.in1, (drv.in1[0] - 2.5, drv.in1[1])).label("33 Ω (opt.)", loc="top")
    gp = elm.Dot()
    d.add(gp)
    elm.Line().left().length(1.2)
    elm.Label().label("GPIO (PWM)", loc="left", halign="right")
    elm.Resistor().at(gp.center).down().to((gp.center[0], GND)).label("10 kΩ", loc="bottom")
    elm.Dot().at((gp.center[0], GND))

    elm.Label().at((3.5, -1.4)).label(
        "Gezeichnet ist eine Stufe, sie ist dreimal vorhanden (Pumpe 1, Pumpe 2, Radiator).\n"
        "Der 470-µF-Elko ist nur einmal vorhanden. Nicht gezeichnet: je Treiber-IC 1 µF + 100 nF an VDD.",
        fontsize=10)

# ---------- Hub-Schalter ----------
with schemdraw.Drawing(file=f"{out}/hub-schalter.png", show=False, dpi=150) as d:
    d.config(unit=2)
    TOP = 10
    elm.Line().at((0, TOP)).to((7, TOP))
    elm.Label().at((0, TOP)).label("+12 V", loc="left", halign="right")
    elm.Dot().at((7, TOP))
    elm.Line().at((7, TOP)).to((7, TOP - 1.5))

    p = elm.PFet(bulk=True).anchor("source").at((7, TOP - 1.5)).theta(0).reverse()
    pass
    d.add(p)
    dx = p.drain[0]
    elm.Label().at((dx + 0.3, p.gate[1])).label("IRF9540N", loc="right", halign="left")
    elm.Line().at(p.drain).to((dx, 3))
    elm.Dot().at((dx, 3))
    elm.Line().at((dx, 3)).to((dx + 2.5, 3))
    elm.Label().at((dx + 2.5, 3)).label("+12 V zum Hub", loc="right", halign="left")

    gx, gy = p.gate
    G = 4
    elm.Dot().at((G, TOP))
    elm.Resistor().at((G, TOP)).to((G, gy)).label("100 kΩ", loc="top")
    elm.Dot().at((G, gy))
    elm.Line().at((G, gy)).to(p.gate)
    # Sanftanlauf Gate-Drain
    elm.Line().at((G, gy)).to((G, 5))
    elm.Dot().at((G, 5))
    elm.Capacitor().at((G, 5)).to((dx, 5)).label("100 nF\n(Sanftanlauf)", loc="bottom")
    elm.Dot().at((dx, 5))
    # Reihenwiderstand zum BSS138
    elm.Resistor().at((G, 5)).to((G, 2.5)).label("10 kΩ", loc="top")
    n = elm.NFet().anchor("drain").at((G, 2.5)).theta(0).reverse()
    pass
    d.add(n)
    elm.Label().at((n.drain[0] + 0.3, n.gate[1])).label("BSS138", loc="right", halign="left")
    elm.Ground().at(n.source)
    elm.Line().at(n.gate).left().length(1.5)
    gp = elm.Dot()
    d.add(gp)
    elm.Line().left().length(1)
    elm.Label().label("GPIO", loc="left", halign="right")
    elm.Resistor().at(gp.center).down().length(2).label("10 kΩ", loc="bottom")
    elm.Ground()
