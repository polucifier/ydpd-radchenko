#!/usr/bin/env python3
"""02_terrain.py — vytvoří výškové mřížky terénu (DMR 5G) pro web (5 m) a LOD (8 m)."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import DMR, make_grid, DATA, local_to_lonlat

d = DMR()
info = {}
for spacing in (5, 8):
    E, N, sp = make_grid(spacing)
    H = d.at_local(E, N)
    n = E.shape[0]
    np.savez_compressed(os.path.join(DATA, f"terrain_{spacing}m.npz"),
                        e=E[0], n=N[:, 0], H=H.astype(np.float32))
    info[f"{spacing}m"] = {"n": n, "spacing": spacing,
                           "zmin": float(H.min()), "zmax": float(H.max()),
                           "half": float(E.max())}
    print(f"terrain {spacing} m: {n}x{n} vertices, {2*(n-1)**2} tris, z {H.min():.2f}..{H.max():.2f}")

# přesná výška v místě rotundy (střed mřížky)
base = float(d.at_local(0.0, 0.0))
info["base_elevation_m"] = round(base, 2)
info["note"] = ("Hodnota base_elevation_m = výška DMR 5G v ose rotundy (střed mřížky). "
                "Do této Z (SketchUp) / Y (glTF) se posouvá model rotundy s počátkem v patě.")
json.dump(info, open(os.path.join(DATA, "terrain_meta.json"), "w"), indent=1)
print("base elevation:", base)

# jednoduchý hillshade pro kontrolu
H = d.at_local(*make_grid(5)[:2])
gy, gx = np.gradient(H, 5.0)
az, alt = np.radians(315), np.radians(45)
slope = np.arctan(np.hypot(gx, gy))
aspect = np.arctan2(-gx, gy)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
shade = np.clip((shade - shade.min()) / (shade.max() - shade.min()) * 255, 0, 255).astype(np.uint8)
Image.fromarray(shade[::-1]).save(os.path.join(DATA, "..", "preview", "hillshade_rip.png"))
print("preview saved")
