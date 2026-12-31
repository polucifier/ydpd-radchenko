#!/usr/bin/env python3
"""01_download_data.py — stáhne vstupní data pro scénu Říp (ČÚZK WMS/ArcGIS REST).

Výstupy (do data/):
  dmr5g_10m.tif            DMR 5G, S-JTSK (EPSG:5514), 1 m/px, výřez okolo rotundy
  ortofoto_4096.jpg        ortofoto ČR, bbox EPSG:4326 (linear lon/lat), 4096 px
  ortofoto_2048.jpg        totéž v 2048 px (pro LOD GLB do SketchUpu)
  ortho_meta.json          bbox ortofota v EPSG:4326 + rozměry
  zabaged_<téma>_<id>.geojson  ZABAGED vrstvy v S-JTSK (EPSG:5514)
  scene_meta.json          střed scény (AEQD), bboxy, transformace
"""
import json, math, os, urllib.parse, urllib.request
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
os.makedirs(DATA, exist_ok=True)

# --- střed scény = centroid půdorysu rotundy (ZABAGED budova "Svatý Jiří", kaple) ---
X0_SJ, Y0_SJ = -747555.3, -1008783.0          # S-JTSK (EPSG:5514 x, y)
HALF = 650.0                                   # 1300 x 1300 m scéna
HALF_TEX = 665.0                               # ortofoto s malou rezervou
UA = {"User-Agent": "ydpd-rip-semestralni-prace/1.0 (student project)"}

t_5514_4326 = Transformer.from_crs("EPSG:5514", "EPSG:4326", always_xy=True)
lon0, lat0 = t_5514_4326.transform(X0_SJ, Y0_SJ)
AEQD = f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m +no_defs"
t_local = Transformer.from_crs("EPSG:4326", AEQD, always_xy=True)
t_inv = Transformer.from_crs(AEQD, "EPSG:4326", always_xy=True)
t_aeqd_5514 = Transformer.from_crs(AEQD, "EPSG:5514", always_xy=True)
t_5514_aeqd = Transformer.from_crs("EPSG:5514", AEQD, always_xy=True)

def get(url, timeout=180):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

# --- 1) DMR 5G (1 m/px, S-JTSK) ---
xs, ys = [], []
for e in (-HALF_TEX - 5, HALF_TEX + 5):
    for n in (-HALF_TEX - 5, HALF_TEX + 5):
        x, y = t_aeqd_5514.transform(e, n)
        xs.append(x); ys.append(y)
xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
w = int(math.ceil(xmax - xmin)); h = int(math.ceil(ymax - ymin))
url = ("https://ags.cuzk.cz/arcgis/rest/services/3D/dmr5g/ImageServer/exportImage?"
       f"bbox={xmin:.2f},{ymin:.2f},{xmax:.2f},{ymax:.2f}&bboxSR=5514&imageSR=5514"
       f"&size={w},{h}&format=tiff&pixelType=F32&f=image")
data = get(url)
open(os.path.join(DATA, "dmr5g_10m.tif"), "wb").write(data)
print("DMR:", w, "x", h, "px,", len(data), "B")

# --- 2) ortofoto (EPSG:4326, lineární v lon/lat) ---
corners = [(e, n) for e in (-HALF_TEX, HALF_TEX) for n in (-HALF_TEX, HALF_TEX)]
ll = [t_inv.transform(e, n) for e, n in corners]
lon_min = min(p[0] for p in ll); lon_max = max(p[0] for p in ll)
lat_min = min(p[1] for p in ll); lat_max = max(p[1] for p in ll)
# šířka/výška obrázku tak, aby měřítko v x i y bylo stejné (lon stupně jsou kratší)
aspect = (lon_max - lon_min) * math.cos(math.radians(lat0)) / (lat_max - lat_min)
# WMS má limit 4096 px na stranu -> řídíme výškou
H = 4096
W = int(round(H * aspect))
def wms_ortho(width, height):
    u = ("https://ags.cuzk.gov.cz/arcgis1/services/ORTOFOTO/MapServer/WMSServer?"
         "service=WMS&version=1.1.1&request=GetMap&layers=0&styles=&srs=EPSG:4326"
         f"&bbox={lon_min:.7f},{lat_min:.7f},{lon_max:.7f},{lat_max:.7f}"
         f"&width={width}&height={height}&format=image/jpeg")
    return get(u)
from io import BytesIO
from PIL import Image
def save_square(jpeg_bytes, size, fname):
    # sjednotíme na čtverec (power-of-two) – UV se počítá z bboxu, takže mapování zůstane přesné
    im = Image.open(BytesIO(jpeg_bytes)).convert("RGB").resize((size, size), Image.LANCZOS)
    im.save(os.path.join(DATA, fname), quality=88, subsampling=1)

save_square(wms_ortho(W, H), 4096, "ortofoto_4096.jpg")
save_square(wms_ortho(2048, int(round(2048 / aspect))), 2048, "ortofoto_2048.jpg")
json.dump({"lon_min": lon_min, "lon_max": lon_max, "lat_min": lat_min, "lat_max": lat_max,
           "size_4096": 4096, "size_2048": 2048,
           "note": "bbox EPSG:4326, linearni v lon/lat (plate carree); obrazek ctvercovy (jen jine rozliseni)"},
          open(os.path.join(DATA, "ortho_meta.json"), "w"), indent=1)
print("ORTO: 4096x4096 + 2048x2048, aspect", round(aspect, 4))

# --- 3) ZABAGED vrstvy (S-JTSK) ---
BB = f"{xmin-20},{ymin-20},{xmax+20},{ymax+20}"
layers = {
    "lesni_puda_stromy": 142,
    "lesni_puda_kategorie": 144,
    "lesni_puda_kroviny": 140,
    "budovy": 99,
    "cesty": 83,
    "silnice": 79,
    "ovocne_sady_zahrady": 135,
    "vzrostly_strom": 14,
}
for name, lid in layers.items():
    p = {"where": "1=1", "geometry": BB, "geometryType": "esriGeometryEnvelope",
         "inSR": "5514", "spatialRel": "esriSpatialRelIntersects", "outFields": "*",
         "returnGeometry": "true", "outSR": "5514", "f": "geojson"}
    u = f"https://ags.cuzk.cz/arcgis/rest/services/ZABAGED_POLOHOPIS/MapServer/{lid}/query?" + urllib.parse.urlencode(p)
    d = json.loads(get(u))
    fn = os.path.join(DATA, f"zabaged_{name}_{lid}.geojson")
    json.dump(d, open(fn, "w"), ensure_ascii=False)
    print(f"ZABAGED {name} ({lid}): {len(d.get('features', []))} prvků")

# --- 4) metadata scény ---
meta = {
    "nazev": "Rotunda sv. Jiří a sv. Vojtěcha na Řípu – okolí 1300 x 1300 m",
    "stred_SJTSK": [X0_SJ, Y0_SJ],
    "stred_WGS84": [lon0, lat0],
    "aeqd_proj": AEQD,
    "half_size_m": HALF,
    "half_tex_m": HALF_TEX,
    "dmr_bbox_SJTSK": [xmin, ymin, xmax, ymax],
    "dmr_size_px": [w, h],
    "local_axes": "E = +x (vychod), N = +y (sever); v glTF X=E, Y=vyska, Z=-N",
}
json.dump(meta, open(os.path.join(DATA, "scene_meta.json"), "w"), indent=1)
print("center lon/lat:", lon0, lat0)
print("done")
