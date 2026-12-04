"""
Reconstructia figurii din poza (coperta manualului de matematica, clasa a 5-a):

Un cub 3x3x3 din care s-a pastrat doar "scheletul" (cele 20 de cuburi
mici de pe muchii), iar din schelet mai lipsesc 3 cuburi de la mijlocul
a trei muchii, fiecare pe alta axa. Astfel fiecare fata vizibila capata
forma din poza: sus o rama cu crestatura, stanga un "C", dreapta un "U"
intors. Cubul pluteste deasupra unei plase ondulate, pe fond galben.

Butonul "Roteste" porneste / opreste rotirea automata a figurii.

Rulare:   python cub.py          (fereastra interactiva cu buton)
          python cub.py --save   (salveaza doar o imagine cub.png)
"""
import itertools
import math
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.widgets import Button

N = 3                       # 3x3x3 cuburi mici
CENTRU = np.array([N / 2, N / 2, N / 2])
ELEVATIE = math.radians(24)  # cat de "de sus" privim
FUNDAL = "#d9cf1f"

# ---------------------------------------------------------------- model 3D
def pe_muchie(x, y, z):
    """Un cub mic e pe o muchie daca are cel putin 2 coordonate la margine."""
    return sum(c in (0, N - 1) for c in (x, y, z)) >= 2

voxeli = {p for p in itertools.product(range(N), repeat=3) if pe_muchie(*p)}

# cuburile scoase (golurile din poza)
voxeli -= {
    (2, 1, 2),  # crestatura ramei de sus
    (0, 2, 1),  # deschiderea "C"-ului de pe fata stanga
    (1, 0, 0),  # deschiderea "U"-ului de pe fata dreapta
}

# culoare de baza pentru fiecare orientare de fata
CULORI = {
    (0, 0, 1): "#2a9d96",    # sus        - turcoaz
    (0, 0, -1): "#1b5f5a",   # jos
    (-1, 0, 0): "#6e1f35",   # visiniu
    (1, 0, 0): "#6e1f35",
    (0, -1, 0): "#bcd94c",   # verde
    (0, 1, 0): "#bcd94c",
}


def aduna(a, b):
    return tuple(i + j for i, j in zip(a, b))


def construieste_fete():
    """Toate fetele exterioare + muchiile care trebuie conturate."""
    fete = []
    for v in voxeli:
        for n, culoare in CULORI.items():
            if aduna(v, n) in voxeli:
                continue  # lipita de alt cub
            ax = next(i for i in range(3) if n[i])
            u, w = [i for i in range(3) if i != ax]
            pts = []
            for a, b in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                p = list(v)
                p[ax] += 1 if n[ax] > 0 else 0
                p[u] += a
                p[w] += b
                pts.append(p)
            # conturam o muchie doar daca suprafata NU continua in acelasi plan
            muchii = []
            for k in range(4):
                a, b = pts[k], pts[(k + 1) % 4]
                d = [0, 0, 0]
                for i in (u, w):
                    m = (a[i] + b[i]) / 2 - (v[i] + 0.5)
                    d[i] = 1 if m > 0.25 else (-1 if m < -0.25 else 0)
                vecin = aduna(v, d)
                if not (vecin in voxeli and aduna(vecin, n) not in voxeli):
                    muchii.append((a, b))
            fete.append(dict(pts=np.array(pts, float), n=np.array(n, float),
                             culoare=culoare, muchii=np.array(muchii, float)))
    return fete

FETE = construieste_fete()

# ------------------------------------------------------ proiectie ortografica
def camera(azimut):
    """Vectorii camerei: W spre privitor, R dreapta pe ecran, U sus pe ecran."""
    W = np.array([-math.cos(ELEVATIE) * math.cos(azimut),
                  -math.cos(ELEVATIE) * math.sin(azimut),
                  math.sin(ELEVATIE)])
    R = np.array([math.sin(azimut), -math.cos(azimut), 0.0])
    U = np.cross(R, W)
    if U[2] < 0:
        U = -U
    return W, R, U


def proiecteaza(p, R, U):
    """p: (..., 3) puncte 3D -> (..., 2) puncte pe ecran (centrate pe cub)."""
    q = p - CENTRU
    return np.stack([q @ R, q @ U], axis=-1)

# ------------------------------------------------------------------ teren
H = -1.6  # inaltimea plasei, sub cub

def teren(x, y):
    r = np.hypot(x - 1.5, y - 1.5)
    unde = 0.9 * np.sin(0.55 * x + 0.3) * np.cos(0.45 * y) * np.clip((r - 2.5) / 3, 0, 1)
    return H + unde

_lin = np.linspace(-7.5, 10.5, 30)
_fin = np.linspace(-7.5, 10.5, 90)
LINII_TEREN = []
for c in _lin:
    for xs, ys in ((np.full_like(_fin, c), _fin), (_fin, np.full_like(_fin, c))):
        LINII_TEREN.append(np.stack([xs, ys, teren(xs, ys)], axis=-1))
LINII_TEREN = np.array(LINII_TEREN)

UMBRA = np.array([[x, y, H] for x, y in [(0.6, 0.6), (3.4, 0.6), (3.4, 3.4), (0.6, 3.4)]])

# ------------------------------------------------------------------- desen
fig, ax = plt.subplots(figsize=(8, 9))
fig.patch.set_facecolor(FUNDAL)
ax.set_facecolor(FUNDAL)
ax.set_aspect("equal")
ax.set_xlim(-4.0, 4.0)
ax.set_ylim(-4.6, 4.0)
ax.axis("off")
fig.subplots_adjust(left=0, right=1, top=1, bottom=0.08)

col_teren = LineCollection([], colors="#1a1a1a", linewidths=0.7, zorder=1)
col_umbra = PolyCollection([], facecolors="#4a4a2a", alpha=0.45,
                           edgecolors="none", zorder=2)
col_fete = PolyCollection([], linewidths=0.6, zorder=3)
for c in (col_teren, col_umbra, col_fete):
    ax.add_collection(c)
ax.text(3.2, 0.4, "5", fontsize=60, fontweight="bold", color="#e8a07a",
        ha="center", va="center", zorder=5)


def deseneaza(azimut):
    W, R, U = camera(azimut)
    col_teren.set_segments(proiecteaza(LINII_TEREN, R, U))
    col_umbra.set_verts([proiecteaza(UMBRA, R, U)])

    vizibile = [f for f in FETE if f["n"] @ W > 1e-9]
    # departe -> aproape (W arata spre privitor)
    vizibile.sort(key=lambda f: f["pts"].mean(axis=0) @ W)

    # Un singur PolyCollection: fiecare fata e urmata de muchiile ei,
    # desenate ca poligoane degenerate (linii) cu contur negru.
    verts, fc, ec, lw = [], [], [], []
    for f in vizibile:
        verts.append(proiecteaza(f["pts"], R, U))
        fc.append(f["culoare"])
        ec.append(f["culoare"])
        lw.append(0.6)
        for m in f["muchii"]:
            verts.append(proiecteaza(m, R, U))
            fc.append("none")
            ec.append("#111111")
            lw.append(2.0)
    col_fete.set_verts(verts)
    col_fete.set_facecolors(fc)
    col_fete.set_edgecolors(ec)
    col_fete.set_linewidths(lw)


# ---------------------------------------------------------------- rotire
stare = {"azimut": math.radians(38), "ruleaza": False}
PAS = math.radians(2)  # grade pe cadru


def cadru(_):
    if stare["ruleaza"]:
        stare["azimut"] += PAS
        deseneaza(stare["azimut"])
    return (col_teren, col_umbra, col_fete)


ax_buton = fig.add_axes([0.38, 0.015, 0.24, 0.055])
buton = Button(ax_buton, "Roteste", color="#2a9d96", hovercolor="#3cc0b8")
buton.label.set_fontsize(13)
buton.label.set_color("white")


def apasa(_event):
    stare["ruleaza"] = not stare["ruleaza"]
    buton.label.set_text("Opreste" if stare["ruleaza"] else "Roteste")
    fig.canvas.draw_idle()


buton.on_clicked(apasa)
deseneaza(stare["azimut"])

if __name__ == "__main__":
    if "--save" in sys.argv:
        ax_buton.set_visible(False)
        plt.savefig("cub.png", dpi=110, facecolor=FUNDAL)
    else:
        anim = FuncAnimation(fig, cadru, interval=30, blit=False,
                             cache_frame_data=False)
        plt.show()
