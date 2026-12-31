import numpy as np
from PIL import Image
rng = np.random.default_rng(7)

def pnoise(n, sx, sy=None, seed=None):
    """periodic (tileable) gaussian-filtered noise, sx/sy = sigma in px (low-pass)."""
    if sy is None: sy = sx
    r = np.random.default_rng(seed)
    w = r.normal(size=(n, n))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    H = np.exp(-2 * (np.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
    out = np.real(np.fft.ifft2(F * H))
    out = (out - out.mean()) / (out.std() + 1e-9)
    return out

def save(arr, path, size=1024, q=90):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr)
    if im.size != (size, size): im = im.resize((size, size), Image.LANCZOS)
    im.save(path, quality=q, subsampling=0)
    print(path, arr.shape, 'mean', arr.reshape(-1, 3).mean(axis=0).round(1))

OUT = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/textures/'
N = 1024

# ---------- 01 aged plaster walls (tile 2.0 m) ----------
base = np.array([206, 190, 160], float)
low = pnoise(N, 120, seed=1)[..., None]           # big soft patches
mid = pnoise(N, 28, seed=2)[..., None]
fine = pnoise(N, 2.2, seed=3)[..., None]
streak = pnoise(N, 18, 140, seed=4)[..., None]     # slight vertical weather streaks
a = base + low * 6.5 + mid * 4.5 + fine * 4.0 + streak * 2.5
# ochre / pale patches (tileable via masked noise)
p1 = pnoise(N, 70, seed=5); p2 = pnoise(N, 45, seed=6)
mask_o = np.clip((p1 - 1.0) * 1.3, 0, 1)[..., None]; mask_l = np.clip((p2 - 1.15) * 1.3, 0, 1)[..., None]
a = a * (1 - 0.22 * mask_o) + np.array([196, 168, 122]) * (0.22 * mask_o)
a = a * (1 - 0.18 * mask_l) + np.array([228, 220, 202]) * (0.18 * mask_l)
# tiny dark speckles / pits
sp = pnoise(N, 1.1, seed=7)[..., None]
a -= np.clip(sp - 2.3, 0, 2) * 14
save(a, OUT + '01-omitka-stena.jpg')

# ---------- 02 smooth ivory plaster: bands, cornices, reveals, sills (tile 1.0 m) ----------
base = np.array([228, 221, 205], float)
a = base + pnoise(N, 60, seed=11)[..., None] * 3.0 + pnoise(N, 3, seed=12)[..., None] * 2.2 + pnoise(N, 1.2, seed=13)[..., None] * 1.6
save(a, OUT + '02-omitka-hladka.jpg')

# ---------- 03 wooden shingles, 6 courses per tile (tile = 0.96 x 0.96 m) ----------
M = 1024
rows = 6
rh = M // rows
a = np.zeros((M, M, 3), float)
base_cols = [np.array([126, 114, 96], float), np.array([118, 107, 90], float), np.array([134, 123, 104], float),
             np.array([112, 103, 88], float), np.array([140, 129, 110], float)]
grain = pnoise(M, 1.2, 40, seed=21)          # vertical wood grain streaks
stain = pnoise(M, 90, seed=22)               # big lichen/moss/dark stains
moss = pnoise(M, 55, seed=23)
for r in range(rows):
    y0 = r * rh
    # random shingle widths per row summing to M
    ws = []
    while sum(ws) < M:
        w = int(rng.integers(72, 112)); ws.append(w)
    ws[-1] -= (sum(ws) - M)
    x = 0
    for w in ws:
        c = base_cols[rng.integers(0, len(base_cols))] * (1 + rng.normal(0, 0.035))
        block = np.tile(c, (rh, w, 1))
        a[y0:y0 + rh, x:x + w] = block
        # vertical joints
        a[y0:y0 + rh, x:x + 2] *= 0.55
        x += w
    # grain + per-row shading
    a[y0:y0 + rh] += grain[y0:y0 + rh, :, None] * 5.5
    # round-ish bottom edge shadow: darken last rows of each course
    a[y0 + rh - 6:y0 + rh] *= 0.72
    a[y0 + rh - 3:y0 + rh] *= 0.72
    a[y0:y0 + 4] *= 1.08
# large stains + moss tint (tileable)
a *= (1 + stain[..., None] * 0.05)
mm = np.clip((moss - 0.6) * 0.9, 0, 1)[..., None] * 0.30
a = a * (1 - mm) + np.array([116, 122, 88]) * mm
save(a, OUT + '03-sindel.jpg')

# ---------- 04 door: patinated dark green metal (tile 1.0 m) ----------
base = np.array([56, 68, 62], float)
a = base + pnoise(N, 90, seed=31)[..., None] * 7 + pnoise(N, 14, seed=32)[..., None] * 5 + pnoise(N, 1.5, seed=33)[..., None] * 3.5
rust = np.clip((pnoise(N, 40, seed=34) - 0.9) * 1.2, 0, 1)[..., None] * 0.35
a = a * (1 - rust) + np.array([92, 78, 60]) * rust
save(a, OUT + '04-dvere-kov.jpg')

# ---------- 05 stone: steps, thresholds, sills (tile 0.5 m) ----------
base = np.array([142, 138, 130], float)
a = base + pnoise(N, 50, seed=41)[..., None] * 6 + pnoise(N, 5, seed=42)[..., None] * 6 + pnoise(N, 1.0, seed=43)[..., None] * 9
save(a, OUT + '05-kamen.jpg')

# ---------- 06 glass: dark opaque glazing (tile 0.5 m) ----------
base = np.array([36, 44, 52], float)
a = base + pnoise(N, 80, seed=51)[..., None] * 4 + pnoise(N, 2, seed=52)[..., None] * 2
# faint diagonal reflection bands
xx, yy = np.meshgrid(np.arange(N), np.arange(N))
a += (np.sin((xx + yy * 0.6) / N * 2 * np.pi * 3) * 3.5)[..., None]
save(a, OUT + '06-sklo.jpg')

# ---------- 07 chata: brown horizontal boards (tile 1.0 m, 8 boards per tile) ----------
boards = 8; bh = N // boards
a = np.zeros((N, N, 3), float)
g = pnoise(N, 30, 1.6, seed=61)   # horizontal grain
for b in range(boards):
    y0 = b * bh
    col = np.array([124, 92, 64], float) * (1 + rng.normal(0, 0.06))
    a[y0:y0 + bh] = col
    a[y0:y0 + bh] += g[y0:y0 + bh, :, None] * 6
    a[y0:y0 + 3] *= 0.55
    a[y0 + 3:y0 + 6] *= 1.06
    a[y0 + bh - 3:y0 + bh] *= 0.85
save(a, OUT + '07-drevo-chata.jpg')
