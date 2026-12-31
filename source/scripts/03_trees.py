#!/usr/bin/env python3
"""03_trees.py — vygeneruje body stromů podle ZABAGED land-use.

Schéma:
  les (144)     1/30 m2 (hex mřížka s jitterem); okolí rotundy do 34 m a průhledový
                pruh k Boumově chatě bez stromů; stromy blíž vrcholu jsou nižší
  křoviny (140) 1/30 m2, nízké stromy 3-5,5 m
  sady (135)    1/100 m2, ovocné stromy 5-8 m
Typ (typ): 1 = listnatý, 2 = jehličnatý  (řízeno atributy druh_p; smíšené = mix)
Výška (vyska): dle atributu vyska_p (ZABAGED kategorie výšky porostu)
Výstupy:
  data/trees_full.npz     pole E, N, alt, typ, vyska, rot, wx, zone, class
  data/stromy_full.csv    totéž čitelně
  data/trees_lod.npz      řídký výběr pro SketchUp LOD
  data/trees_summary.json statistika
  preview/kontrola_stromy.jpg  kontrola rozmístění nad ortofotem
"""
import json, math, os, sys
import numpy as np
import shapely
from shapely.geometry import shape, box, Point, LineString
from shapely.ops import unary_union
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import DATA, HALF, T_5514_AEQD, local_to_lonlat

RNG = np.random.default_rng(20261231)
HALF_PX = HALF
sq = box(-HALF, -HALF, HALF, HALF)
HERO_R = 100.0
hero = Point(0, 0).buffer(HERO_R, quad_segs=128)     # jen pro hustotu LOD
CLEAR_R = 34.0                                        # volná plocha okolo rotundy
# průhledový pruh z rotundy k Boumově chatě (lokální E, N; chata je na cca E -36, N -98)
CLEAR_CORRIDOR = LineString([(0, 0), (-44.0, -112.0)]).buffer(15.0, cap_style=2)
hero_excl = unary_union([Point(0, 0).buffer(CLEAR_R, quad_segs=64), CLEAR_CORRIDOR])

def features(name):
    return json.load(open(os.path.join(DATA, name)))["features"]

def to_local(geom):
    return shapely.transform(geom, lambda c: np.column_stack(T_5514_AEQD.transform(c[:, 0], c[:, 1])))

def polys(geom):
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type in ("MultiPolygon", "GeometryCollection"):
        out = []
        for g in geom.geoms:
            out += polys(g)
        return out
    return []

def load_polys(name):
    out = []
    for f in features(name):
        if not f.get("geometry"):
            continue
        g = shapely.make_valid(to_local(shape(f["geometry"]))).intersection(sq)
        for p in polys(g):
            if p.area > 1.0:
                out.append((p, f.get("properties", {})))
    return out

def load_lines(name):
    out = []
    for f in features(name):
        if not f.get("geometry"):
            continue
        g = to_local(shape(f["geometry"]))
        out.append(g)
    return out

# ---------- vylučovací zóny (budovy, cesty, rotunda, průsek) ----------
buildings_all = [g for g, _ in load_polys("zabaged_budovy_99.geojson")]
building_excl = unary_union([g.buffer(3.0) for g in buildings_all]) if buildings_all else Point(0, 0).buffer(0)
paths = load_lines("zabaged_cesty_83.geojson")
roads = load_lines("zabaged_silnice_79.geojson")
path_excl = unary_union([l.buffer(1.8, cap_style=1) for l in paths] + [l.buffer(3.0, cap_style=1) for l in roads])
EXCL = unary_union([hero_excl, building_excl, path_excl])

# ---------- bodová mřížka ----------
def lattice(geom, cell_area, rng, jitter=0.24):
    d = math.sqrt(2.0 * cell_area / math.sqrt(3.0))
    dy = d * math.sqrt(3.0) / 2.0
    minx, miny, maxx, maxy = geom.bounds
    ox = rng.uniform(0, d); oy = rng.uniform(0, dy)
    ys = np.arange(miny - dy, maxy + dy, dy) + oy
    X, Y = [], []
    for k, y in enumerate(ys):
        x0 = minx - d + (d / 2.0 if k % 2 else 0.0) + ox
        xs = np.arange(x0, maxx + d, d)
        X.append(xs); Y.append(np.full(xs.size, y))
    x = np.concatenate(X); y = np.concatenate(Y)
    j = rng.uniform(-jitter * d, jitter * d, size=(2, x.size))
    return x + j[0], y + j[1]

def keep_inside(x, y, geom, extra_in=None, extra_out=None):
    m = shapely.contains_xy(geom, x, y)
    if extra_in is not None:
        m &= shapely.contains_xy(extra_in, x, y)
    if extra_out is not None:
        m &= ~shapely.contains_xy(extra_out, x, y)
    m &= ~shapely.intersects_xy(EXCL, x, y)
    return m

E, N, TYP, VYSKA, ZONE, CLS = [], [], [], [], [], []

# ---------- les (144) ----------
forest = load_polys("zabaged_lesni_puda_kategorie_144.geojson")
print("forest polys:", len(forest), "area ha:", round(sum(p.area for p, _ in forest) / 1e4, 2))

def pick_type(druh, rng):
    if druh == "smíšené":
        return 2 if rng.random() < 0.45 else 1
    if druh == "jehličnaté":
        return 2
    return 1

def pick_height(vyska_p, typ, rng):
    if vyska_p == "nad 20 m":
        return rng.uniform(20.0, 25.0) if typ == 1 else rng.uniform(19.0, 24.0)
    if vyska_p == "od 8 m do 20 m":
        return rng.uniform(10.5, 19.0)
    if vyska_p == "od 2,5 m do 8 m":
        return rng.uniform(4.0, 7.5)
    return rng.uniform(2.5, 4.5)      # "do 2,5 m"

for geom, pr in forest:
    druh = pr.get("druh_p", "neurčeno"); vyska_p = pr.get("vyska_p", "")
    if geom.is_empty or geom.area < 3.0:
        continue
    x, y = lattice(geom, 30.0, RNG)
    m = keep_inside(x, y, geom)
    x, y = x[m], y[m]
    for xi, yi in zip(x, y):
        t = pick_type(druh, RNG)
        E.append(xi); N.append(yi); TYP.append(t)
        VYSKA.append(pick_height(vyska_p, t, RNG)); ZONE.append("les"); CLS.append(vyska_p)

# ---------- křoviny (140) ----------
shrubs = load_polys("zabaged_lesni_puda_kroviny_140.geojson")
print("shrub polys:", len(shrubs), "area ha:", round(sum(p.area for p, _ in shrubs) / 1e4, 2))
for geom, pr in shrubs:
    for part, cell in ((geom, 30.0),):
        x, y = lattice(part, cell, RNG)
        m = keep_inside(x, y, part)
        for xi, yi in zip(x[m], y[m]):
            t = 2 if RNG.random() < 0.12 else 1
            E.append(xi); N.append(yi); TYP.append(t)
            VYSKA.append(RNG.uniform(3.0, 5.5)); ZONE.append("kroviny"); CLS.append("kroviny")

# ---------- sady / zahrady (135) ----------
gardens = load_polys("zabaged_ovocne_sady_zahrady_135.geojson")
print("orchard/garden polys:", len(gardens), "area ha:", round(sum(p.area for p, _ in gardens) / 1e4, 2))
for geom, pr in gardens:
    x, y = lattice(geom, 100.0, RNG)
    m = keep_inside(x, y, geom)
    for xi, yi in zip(x[m], y[m]):
        E.append(xi); N.append(yi); TYP.append(1)
        VYSKA.append(RNG.uniform(5.0, 8.0)); ZONE.append("sady"); CLS.append("sady")

E = np.array(E); N = np.array(N); TYP = np.array(TYP, dtype=np.uint8)
VYSKA = np.array(VYSKA); ZONE = np.array(ZONE); CLS = np.array(CLS)

# stromy blíž vrcholu jsou nižší (více prostoru okolo rotundy), dál od vrcholu plná výška
_r = np.hypot(E, N)
_t = np.clip((_r - 45.0) / (180.0 - 45.0), 0.0, 1.0); _t = _t * _t * (3.0 - 2.0 * _t)
_f = 0.80 + 0.20 * _t
_tall = (ZONE == "les") & np.isin(CLS, ["od 8 m do 20 m", "nad 20 m"])
VYSKA[_tall] *= (_f[_tall] * RNG.uniform(0.93, 1.07, size=int(_tall.sum()))).astype(VYSKA.dtype)

# ---------- výška terénu z 5m mřížky (bilineárně) ----------
t = np.load(os.path.join(DATA, "terrain_5m.npz"))
H = t["H"]; n = H.shape[0]; sp = 5.0
fc = np.clip((E + HALF) / sp, 0, n - 1.001); fr = np.clip((N + HALF) / sp, 0, n - 1.001)
c0 = np.floor(fc).astype(int); r0 = np.floor(fr).astype(int)
dc = fc - c0; dr = fr - r0
ALT = (H[r0, c0] * (1 - dc) * (1 - dr) + H[r0, c0 + 1] * dc * (1 - dr)
       + H[r0 + 1, c0] * (1 - dc) * dr + H[r0 + 1, c0 + 1] * dc * dr).astype(np.float32)

ROT = RNG.uniform(0, 2 * math.pi, size=E.size).astype(np.float32)   # yaw v radiánech
WX = RNG.uniform(0.86, 1.14, size=E.size).astype(np.float32)        # násobek šířky koruny/kmene

np.savez_compressed(os.path.join(DATA, "trees_full.npz"),
                    e=E.astype(np.float32), n=N.astype(np.float32), alt=ALT,
                    typ=TYP, vyska=VYSKA.astype(np.float32), rot=ROT, wx=WX, zone=ZONE, cls=CLS)

# ---------- CSV ----------
lon, lat = local_to_lonlat(E, N)
with open(os.path.join(DATA, "stromy_full.csv"), "w") as f:
    f.write("id;E;N;lon;lat;alt_m;typ;vyska_m;rot_rad;width_factor;zone;trida\n")
    for i in range(E.size):
        f.write(f"{i};{E[i]:.2f};{N[i]:.2f};{lon[i]:.7f};{lat[i]:.7f};{ALT[i]:.2f};{int(TYP[i])};{VYSKA[i]:.2f};{ROT[i]:.4f};{WX[i]:.3f};{ZONE[i]};{CLS[i]}\n")

# ---------- LOD pro SketchUp (~2 500-3 000 stromů) ----------
rng2 = np.random.default_rng(777)
r = np.hypot(E, N)
p_keep = np.where((ZONE == "les") & (_r < HERO_R), 0.34, np.where(ZONE == "les", 0.085, 0.06))
keep = rng2.random(E.size) < p_keep
idx = np.where(keep)[0]
np.savez_compressed(os.path.join(DATA, "trees_lod.npz"),
                    e=E[idx], n=N[idx], alt=ALT[idx], typ=TYP[idx], vyska=VYSKA[idx],
                    rot=ROT[idx], wx=WX[idx], zone=ZONE[idx])
print("LOD trees:", idx.size)

# ---------- přehled ----------
summary = {
    "stromy_celkem": int(E.size),
    "les_1_30": int((ZONE == "les").sum()),
    "kroviny": int((ZONE == "kroviny").sum()),
    "sady": int((ZONE == "sady").sum()),
    "listnate": int((TYP == 1).sum()), "jehlicnate": int((TYP == 2).sum()),
    "vyska_min_m": float(VYSKA.min()), "vyska_max_m": float(VYSKA.max()),
    "lod_celkem": int(idx.size),
    "pozn": "1/30 m2 = hex mrizka ~5.89 m s jitterem; vyjmuty budovy (+3 m), cesty (+1.8 m), silnice (+3 m), okruh 34 m okolo rotundy a pruh k Bumove chate; stromy bliz vrcholu snizeny na 0.80-1.0 nasobek",
}
json.dump(summary, open(os.path.join(DATA, "trees_summary.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary, ensure_ascii=False, indent=1))

# ---------- kontrola: body nad ortofotem ----------
om = json.load(open(os.path.join(DATA, "ortho_meta.json")))
base = Image.open(os.path.join(DATA, "ortofoto_2048.jpg")).convert("RGB")
W, Hh = base.size
dr = ImageDraw.Draw(base)
for i in range(E.size):
    u = (lon[i] - om["lon_min"]) / (om["lon_max"] - om["lon_min"])
    v = (om["lat_max"] - lat[i]) / (om["lat_max"] - om["lat_min"])
    x = u * W; y = v * Hh
    col = (255, 230, 0) if TYP[i] == 1 else (0, 220, 255)
    rr = 2.2 if ZONE[i] in ("hero", "les") else 1.4
    dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
# budovy
for g in buildings_all:
    xs, ys = g.exterior.xy
    pts = []
    for xi, yi in zip(xs, ys):
        lo, la = local_to_lonlat(xi, yi)
        u = (lo - om["lon_min"]) / (om["lon_max"] - om["lon_min"])
        v = (om["lat_max"] - la) / (om["lat_max"] - om["lat_min"])
        pts.append((u * W, v * Hh))
    dr.line(pts, fill=(255, 60, 60), width=2)
base.save(os.path.join(DATA, "..", "preview", "kontrola_stromy.jpg"), quality=88)
print("preview saved")
