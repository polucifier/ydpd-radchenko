"""geo.py — sdílené transformace a čtení DMR pro scénu Říp."""
import json, os
import numpy as np
from osgeo import gdal
from pyproj import Transformer

gdal.UseExceptions()
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
META = json.load(open(os.path.join(DATA, "scene_meta.json")))
X0_SJ, Y0_SJ = META["stred_SJTSK"]
LON0, LAT0 = META["stred_WGS84"]
AEQD = META["aeqd_proj"]
HALF = META["half_size_m"]

T_INV = Transformer.from_crs(AEQD, "EPSG:4326", always_xy=True)
T_FWD = Transformer.from_crs("EPSG:4326", AEQD, always_xy=True)
T_AEQD_5514 = Transformer.from_crs(AEQD, "EPSG:5514", always_xy=True)
T_5514_AEQD = Transformer.from_crs("EPSG:5514", AEQD, always_xy=True)


class DMR:
    """DMR 5G v S-JTSK, bilineární interpolace."""

    def __init__(self, path=None):
        path = path or os.path.join(DATA, "dmr5g_10m.tif")
        ds = gdal.Open(path)
        self.gt = ds.GetGeoTransform()
        self.a = ds.GetRasterBand(1).ReadAsArray().astype(np.float64)
        ds = None

    def sample_sjtsk(self, x, y):
        gt = self.gt
        fc = (np.asarray(x) - gt[0]) / gt[1] - 0.5
        fr = (np.asarray(y) - gt[3]) / gt[5] - 0.5
        nr, nc = self.a.shape
        fc = np.clip(fc, 0, nc - 1.001)
        fr = np.clip(fr, 0, nr - 1.001)
        c0 = np.floor(fc).astype(int); r0 = np.floor(fr).astype(int)
        dc = fc - c0; dr = fr - r0
        a = self.a
        z = (a[r0, c0] * (1 - dc) * (1 - dr) + a[r0, c0 + 1] * dc * (1 - dr)
             + a[r0 + 1, c0] * (1 - dc) * dr + a[r0 + 1, c0 + 1] * dc * dr)
        return z

    def at_local(self, e, n):
        """výška v metrech pro lokální souřadnice E (východ), N (sever)."""
        e = np.asarray(e, dtype=float); n = np.asarray(n, dtype=float)
        x, y = T_AEQD_5514.transform(e, n)
        return self.sample_sjtsk(x, y)


def local_to_lonlat(e, n):
    return T_INV.transform(np.asarray(e, float), np.asarray(n, float))


def ortho_uv(e, n):
    """UV (u,v) do ortofota: u zleva doprava, v shora dolů (glTF/three.js)."""
    om = json.load(open(os.path.join(DATA, "ortho_meta.json")))
    lon, lat = local_to_lonlat(e, n)
    u = (lon - om["lon_min"]) / (om["lon_max"] - om["lon_min"])
    v = (om["lat_max"] - lat) / (om["lat_max"] - om["lat_min"])
    return u, v


def make_grid(spacing, half=HALF):
    """pravidelná mřížka v lokálních metrech; vrací E (x), N (y) 2D pole."""
    n = int(round(2 * half / spacing)) + 1
    ax = np.linspace(-half, half, n)
    E, N = np.meshgrid(ax, ax)          # řádky = N (sever), sloupce = E
    return E, N, spacing
