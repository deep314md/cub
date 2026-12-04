"""
Reconstructia figurii din poza: un cub 3x3x3 "schelet" (doar muchiile),
din care lipsesc 3 cuburi de pe mijlocul unor muchii, asezat pe o
plasa ondulata (ca pe coperta).

Figura se poate roti cu mouse-ul (click + trage in fereastra).

Fetele sunt colorate dupa orientare:
  sus (+z)      -> turcoaz
  fata (-y)     -> mov / visiniu
  dreapta (+x)  -> verde deschis
"""
import itertools

import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

N = 3  # cubul mare are 3x3x3 cuburi mici

# 1) Scheletul cubului: un cub mic face parte din muchie daca
#    cel putin doua coordonate sunt la margine (0 sau N-1).
def pe_muchie(x, y, z):
    return sum(c in (0, N - 1) for c in (x, y, z)) >= 2

voxeli = {p for p in itertools.product(range(N), repeat=3) if pe_muchie(*p)}

# 2) Cuburile scoase (golurile vazute in poza):
voxeli -= {
    (1, 2, 2),  # crestatura pe muchia din spate a fetei de sus
    (0, 0, 1),  # golul de pe muchia verticala din stanga
    (2, 1, 0),  # crestatura de jos de pe fata verde
}

# Culori pe directia normalei fetei
CULORI = {
    (0, 0, 1): "#2fa39a",   # sus      - turcoaz
    (0, 0, -1): "#1d5e58",  # jos
    (0, -1, 0): "#6b2333",  # fata     - mov/visiniu
    (0, 1, 0): "#6b2333",   # spate (vizibil prin goluri)
    (1, 0, 0): "#b9d94a",   # dreapta  - verde
    (-1, 0, 0): "#b9d94a",  # stanga (vizibil prin goluri)
}


def fata(x, y, z, n):
    """Cele 4 colturi ale fetei cubului unitate (x,y,z) cu normala n."""
    ax = [i for i in range(3) if n[i] != 0][0]
    off = 1 if n[ax] > 0 else 0
    u, v = [i for i in range(3) if i != ax]
    colturi = []
    for a, b in [(0, 0), (1, 0), (1, 1), (0, 1)]:
        p = [x, y, z]
        p[ax] += off
        p[u] += a
        p[v] += b
        colturi.append(p)
    return colturi


# 3) Construim doar fetele exterioare (cele care nu ating alt cub)
poligoane, culori = [], []
for (x, y, z) in voxeli:
    for n, c in CULORI.items():
        vecin = (x + n[0], y + n[1], z + n[2])
        if vecin not in voxeli:
            poligoane.append(fata(x, y, z, n))
            culori.append(c)

# 4) Desenare
fig = plt.figure(figsize=(8, 9), facecolor="#d8d020")
ax = fig.add_subplot(projection="3d", facecolor="#d8d020")

# plasa ondulata (fundalul din poza)
gx, gy = np.meshgrid(np.linspace(-6, 9, 40), np.linspace(-6, 9, 40))
gz = -0.8 + 0.6 * np.sin(gx * 0.7) * np.cos(gy * 0.5) * (np.hypot(gx - 1.5, gy - 1.5) > 3.5)
ax.plot_wireframe(gx, gy, gz, color="#222", linewidth=0.5)

# umbra cubului
ax.add_collection3d(Poly3DCollection(
    [[(0.3, -0.3, -0.79), (3.3, -0.3, -0.79), (3.3, 2.7, -0.79), (0.3, 2.7, -0.79)]],
    facecolor="#555", alpha=0.45, edgecolor="none"))

# cubul
ax.add_collection3d(Poly3DCollection(
    poligoane, facecolors=culori, edgecolors="#111", linewidths=1.2))

ax.set_xlim(-1.5, 4.5)
ax.set_ylim(-1.5, 4.5)
ax.set_zlim(-1.5, 4.5)
ax.set_box_aspect((1, 1, 1))
ax.view_init(elev=30, azim=-50)
ax.set_axis_off()
plt.tight_layout()

if __name__ == "__main__":
    import sys
    if "--save" in sys.argv:
        plt.savefig("cub_3d.png", dpi=120, facecolor=fig.get_facecolor())
    else:
        plt.show()
