"""
Reconstructia figurii din poza (coperta manualului de matematica, clasa a 5-a)
- versiunea statica, fara buton de rotire.

Un cub 3x3x3 din care s-a pastrat doar "scheletul" (cele 20 de cuburi
mici de pe muchii), iar din schelet mai lipsesc 3 cuburi de la mijlocul
a trei muchii, fiecare pe alta axa. Cubul pluteste deasupra unei plase
ondulate, pe fond galben.

Desenul e facut in proiectie ortografica, cu "algoritmul pictorului"
(fetele se deseneaza de la cea mai departata la cea mai apropiata).

Culori dupa orientarea fetei:
  sus            -> turcoaz
  stanga-fata    -> visiniu / mov
  dreapta-fata   -> verde deschis

Rulare:   python cub_static.py          (fereastra)
          python cub_static.py --save   (salveaza cub_static.png)
"""
import itertools
import math
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

N = 3  # 3x3x3 cuburi mici

# ---------------------------------------------------------------- model 3D
def pe_muchie(x, y, z):
    """Un cub mic e pe o muchie daca are cel putin 2 coordonate la margine."""
    return sum(c in (0, N - 1) for c in (x, y, z)) >= 2

voxeli = {p for p in itertools.product(range(N), repeat=3) if pe_muchie(*p)}

# golurile din poza
voxeli -= {
    (2, 1, 2),  # crestatura pe muchia din spate-dreapta a fetei de sus
    (0, 2, 1),  # golul de pe muchia verticala din stanga (fata visinie)
    (1, 0, 0),  # crestatura de jos a fetei verzi
}

CULORI = {
    (0, 0, 1): "#2a9d96",    # sus
    (-1, 0, 0): "#6e1f35",   # fata stanga (visiniu)
    (0, -1, 0): "#bcd94c",   # fata dreapta (verde)
    (1, 0, 0): "#bcd94c",    # interioare, vizibile prin goluri
    (0, 1, 0): "#6e1f35",
    (0, 0, -1): "#1b5f5a",
}
CONTUR = "#111111"

# ------------------------------------------------------ proiectie ortografica
# (nu izometrica pura: pe diagonala exacta golurile s-ar suprapune cu barele
#  din spate si cubul ar parea plin)
ELEVATIE = math.radians(24)   # cat de "de sus" privim
AZIMUT = math.radians(38)     # rotatia in jurul axei verticale

W = np.array([-math.cos(ELEVATIE) * math.cos(AZIMUT),
              -math.cos(ELEVATIE) * math.sin(AZIMUT),
              math.sin(ELEVATIE)])            # directia spre privitor
R = np.array([math.sin(AZIMUT), -math.cos(AZIMUT), 0.0])   # dreapta pe ecran
U = np.cross(R, W)                                          # sus pe ecran
if U[2] < 0:
    U = -U

def proiectie(x, y, z):
    p = np.array([x, y, z], dtype=float)
    return (float(p @ R), float(p @ U))

def adancime(p):
    # mai mare = mai departe de privitor
    return -float(np.dot(p, W))

# ------------------------------------------------------------- fetele cubului
def colturi_fata(v, n):
    ax = next(i for i in range(3) if n[i])
    u, w = [i for i in range(3) if i != ax]
    rez = []
    for a, b in [(0, 0), (1, 0), (1, 1), (0, 1)]:
        p = list(v)
        p[ax] += 1 if n[ax] > 0 else 0
        p[u] += a
        p[w] += b
        rez.append(tuple(p))
    return rez, u, w

def aduna(a, b):
    return tuple(i + j for i, j in zip(a, b))

fete = []
for v in voxeli:
    for n, culoare in CULORI.items():
        if aduna(v, n) in voxeli:
            continue  # fata lipita de alt cub -> nu se vede
        # doar fetele orientate spre privitor
        if np.dot(n, W) <= 0:
            continue
        pts, u, w = colturi_fata(v, n)
        # muchiile fetei: o desenam doar daca NU continua in aceeasi
        # suprafata plana (ca barele sa para dintr-o bucata)
        muchii = []
        for k in range(4):
            a, b = pts[k], pts[(k + 1) % 4]
            mijloc = [(a[i] + b[i]) / 2 for i in range(3)]
            centru = [v[i] + 0.5 for i in range(3)]
            d = [0, 0, 0]
            for i in (u, w):
                if mijloc[i] - centru[i] > 0.25:
                    d[i] = 1
                elif mijloc[i] - centru[i] < -0.25:
                    d[i] = -1
            vecin = aduna(v, d)
            continua = vecin in voxeli and aduna(vecin, n) not in voxeli
            if not continua:
                muchii.append((a, b))
        centru_fata = [sum(p[i] for p in pts) / 4 for i in range(3)]
        fete.append((adancime(centru_fata), pts, culoare, muchii))

fete.sort(key=lambda f: -f[0])  # departe -> aproape

# ------------------------------------------------------------------- desen
fig, ax = plt.subplots(figsize=(8, 10))
fig.patch.set_facecolor("#d9cf1f")
ax.set_facecolor("#d9cf1f")

# plasa ondulata de sub cub
H = -1.6
def teren(x, y):
    r = np.hypot(x - 1.5, y - 1.5)
    unde = 0.9 * np.sin(0.55 * x + 0.3) * np.cos(0.45 * y) * np.clip((r - 2.5) / 3, 0, 1)
    return H + unde

lin = np.linspace(-9, 12, 36)
fin = np.linspace(-9, 12, 200)
for c in lin:
    for xs, ys in ((np.full_like(fin, c), fin), (fin, np.full_like(fin, c))):
        P = [proiectie(x, y, teren(x, y)) for x, y in zip(xs, ys)]
        ax.plot(*zip(*P), color="#1a1a1a", lw=0.7, zorder=1)

# umbra pe "podea"
umbra = [proiectie(x + 0.8, y + 0.8, H) for x, y in [(0, 0), (3, 0), (3, 3), (0, 3)]]
ax.add_patch(Polygon(umbra, closed=True, fc="#4a4a2a", alpha=0.45, ec="none", zorder=2))

# cubul
z = 3
for _, pts, culoare, muchii in fete:
    ax.add_patch(Polygon([proiectie(*p) for p in pts], closed=True,
                         fc=culoare, ec=culoare, lw=0.6, zorder=z))
    for a, b in muchii:
        (x1, y1), (x2, y2) = proiectie(*a), proiectie(*b)
        ax.plot([x1, x2], [y1, y2], color=CONTUR, lw=2, zorder=z + 1,
                solid_capstyle="round")
    z += 2

# incadrare automata in jurul cubului
colt = [proiectie(*p) for p in itertools.product((0, N), repeat=3)]
cx = [p[0] for p in colt]
cy = [p[1] for p in colt]
mx, my = (min(cx) + max(cx)) / 2, (min(cy) + max(cy)) / 2

# cifra "5" din dreapta, ca in poza
ax.text(max(cx) + 1.0, my + 0.3, "5", fontsize=60, fontweight="bold",
        color="#e8a07a", ha="center", va="center", zorder=z + 1)

ax.set_xlim(mx - 4.0, mx + 4.0)
ax.set_ylim(my - 4.8, my + 4.2)
ax.set_aspect("equal")
ax.axis("off")
plt.tight_layout()

if __name__ == "__main__":
    if "--save" in sys.argv:
        plt.savefig("cub_static.png", dpi=110, facecolor=fig.get_facecolor())
    else:
        plt.show()
