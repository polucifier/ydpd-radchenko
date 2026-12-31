#!/usr/bin/env python3
"""04_build_glb.py — sestaví dva GLB:

  output/teren_skp.glb        LOD pro SketchUp: terén 8 m, chata, ~2 900 zjednodušených stromů
  output/scena_web_teren.glb  web: terén 5 m, ortofoto 4096, chata, instancovaný les (1/30 + hero ring 1/15)
                              (rotunda se doplní později z rotunda.glb)

Konvence: glTF Y-up, X = východ, -Z = sever; Y = absolutní výška (m n. m.).
"""
import json, math, os, sys
import numpy as np
import shapely
from shapely.geometry import shape, Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import DATA, T_INV, T_5514_AEQD
from glbwrite import GLB, read_glb, read_accessor, F32, U16, U32, ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER

OUT = os.path.join(DATA, "..", "output")
os.makedirs(OUT, exist_ok=True)
ORTHO_META = json.load(open(os.path.join(DATA, "ortho_meta.json")))


# ------------------------------------------------------------------ terén
def terrain_mesh_data(spacing):
    t = np.load(os.path.join(DATA, f"terrain_{spacing}m.npz"))
    e, n, H = t["e"], t["n"], t["H"].astype(np.float64)
    E, N = np.meshgrid(e, n)                          # řádky = sever (od jihu), sloupce = východ
    lon, lat = T_INV.transform(E.ravel(), N.ravel())
    u = (lon - ORTHO_META["lon_min"]) / (ORTHO_META["lon_max"] - ORTHO_META["lon_min"])
    v = (ORTHO_META["lat_max"] - lat) / (ORTHO_META["lat_max"] - ORTHO_META["lat_min"])
    uv = np.stack([u, v], -1).astype(np.float32)
    pos = np.stack([E, H, -N], -1).reshape(-1, 3).astype(np.float32)
    gN, gE = np.gradient(H, spacing)
    nrm = np.stack([-gE, np.ones_like(H), gN], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    nrm = nrm.reshape(-1, 3).astype(np.float32)
    idx = np.arange(H.size).reshape(H.shape)
    A = idx[:-1, :-1].ravel(); B = idx[:-1, 1:].ravel()
    C = idx[1:, :-1].ravel(); D = idx[1:, 1:].ravel()
    tris = np.concatenate([np.stack([A, B, C], -1), np.stack([B, D, C], -1)], axis=0)
    ind = tris.ravel().astype(np.uint16 if H.size < 65535 else np.uint32)
    return pos, nrm, uv, ind


def sample_H(spacing, E, N):
    t = np.load(os.path.join(DATA, f"terrain_{spacing}m.npz"))
    H = t["H"].astype(np.float64); n = H.shape[0]; half = float(t["e"].max())
    fc = np.clip((np.asarray(E, float) + half) / spacing, 0, n - 1.001)
    fr = np.clip((np.asarray(N, float) + half) / spacing, 0, n - 1.001)
    c0 = np.floor(fc).astype(int); r0 = np.floor(fr).astype(int)
    dc = fc - c0; dr = fr - r0
    return (H[r0, c0] * (1 - dc) * (1 - dr) + H[r0, c0 + 1] * dc * (1 - dr)
            + H[r0 + 1, c0] * (1 - dc) * dr + H[r0 + 1, c0 + 1] * dc * dr)


# ------------------------------------------------------------------ chata (jednoduchý blok se sedlovou střechou)
def soup():
    return {"pos": [], "nrm": []}


def add_tri(s, a, b, c, hint=None):
    a, b, c = (np.asarray(p, float) for p in (a, b, c))
    nv = np.cross(b - a, c - a)
    ln = np.linalg.norm(nv)
    if ln < 1e-10:
        return
    nv /= ln
    if hint is not None and np.dot(nv, hint) < 0:
        b, c = c, b
        nv = -nv
    s["pos"] += [a, b, c]; s["nrm"] += [nv, nv, nv]


def add_quad(s, a, b, c, d, hint=None):
    add_tri(s, a, b, c, hint)
    add_tri(s, a, c, d, hint)


def soup_to_arrays(s):
    pos = np.array(s["pos"], np.float32).reshape(-1, 3)
    nrm = np.array(s["nrm"], np.float32).reshape(-1, 3)
    idx = np.arange(pos.shape[0], dtype=np.uint32 if pos.shape[0] > 65535 else np.uint16)
    return pos, nrm, idx


def hut_geometry(spacing):
    feats = json.load(open(os.path.join(DATA, "zabaged_budovy_99.geojson")))["features"]
    hut = None
    for f in feats:
        if not f.get("geometry"):
            continue
        g = shapely.transform(shape(f["geometry"]),
                              lambda c: np.column_stack(T_5514_AEQD.transform(c[:, 0], c[:, 1])))
        if f["properties"].get("druhbud") == "kaple":
            continue
        if g.centroid.distance(Point(0, 0)) < 400:
            hut = g
    if hut is None:
        return None, None, {}
    rect = hut.minimum_rotated_rectangle
    P = np.array(rect.exterior.coords[:4], float)          # 4 rohy v (E, N)
    # CCW
    area2 = sum(P[i, 0] * P[(i + 1) % 4, 1] - P[(i + 1) % 4, 0] * P[i, 1] for i in range(4))
    if area2 < 0:
        P = P[::-1].copy()
    cen = P.mean(axis=0)
    hcorner = sample_H(spacing, P[:, 0], P[:, 1])
    hcen = float(sample_H(spacing, np.array([cen[0]]), np.array([cen[1]]))[0])
    base_z = float(hcorner.min()) - 0.35
    eaves_z = hcen + 6.4
    ridge_z = eaves_z + 2.9
    def W(p, z):
        return np.array([p[0], z, -p[1]])
    edge_len = [float(np.linalg.norm(P[(i + 1) % 4] - P[i])) for i in range(4)]
    lmax = max(edge_len)
    short = [i for i in range(4) if edge_len[i] < 0.75 * lmax]
    long_ = [i for i in range(4) if i not in short]
    # ridge endpoint for each short edge i (edge P_i -> P_{i+1})
    ridge_pt = {}
    for i in short:
        ridge_pt[i] = (P[i] + P[(i + 1) % 4]) / 2.0
    wall, roof = soup(), soup()
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        d = b - a
        hint = np.array([d[1], 0.0, d[0]])           # vnější normála stěny (glTF: x=E, z=-N)
        add_quad(wall, W(a, base_z), W(b, base_z), W(b, eaves_z), W(a, eaves_z), hint)
        if i in short:
            r = ridge_pt[i]
            add_tri(wall, W(a, eaves_z), W(b, eaves_z), W(r, ridge_z), hint)   # štít
    for i in long_:
        a, b = P[i], P[(i + 1) % 4]
        r_a = ridge_pt[(i - 1) % 4] if (i - 1) % 4 in ridge_pt else None
        r_b = ridge_pt[(i + 1) % 4] if (i + 1) % 4 in ridge_pt else None
        add_quad(roof, W(a, eaves_z), W(b, eaves_z), W(r_b, ridge_z), W(r_a, ridge_z), np.array([0, 1, 0]))
    info = {"E": round(float(cen[0]), 1), "N": round(float(cen[1]), 1),
            "base_z": round(base_z, 2), "eaves_z": round(eaves_z, 2), "ridge_z": round(ridge_z, 2),
            "rozmery_m": [round(lmax, 1), round(min(edge_len), 1)]}
    return soup_to_arrays(wall), soup_to_arrays(roof), info


# ------------------------------------------------------------------ stromy: extrakce z dodaných GLB
def load_tree_source(path):
    doc, buf = read_glb(path)
    prims = []
    for pr in doc["meshes"][0]["primitives"]:
        pos = read_accessor(doc, buf, pr["attributes"]["POSITION"]).astype(np.float32)
        nrm = read_accessor(doc, buf, pr["attributes"]["NORMAL"]).astype(np.float32)
        idx = read_accessor(doc, buf, pr["indices"])
        mat = doc["materials"][pr["material"]]
        prims.append({"pos": pos, "nrm": nrm, "idx": idx, "mat": mat})
    return prims


# ------------------------------------------------------------------ LOD proxy stromy (pro SketchUp)
def _tri_flat(s, a, b, c, hint):
    a, b, c = (np.asarray(p, float) for p in (a, b, c))
    nv = np.cross(b - a, c - a)
    ln = np.linalg.norm(nv)
    if ln < 1e-12:
        return
    nv /= ln
    if np.dot(nv, hint) < 0:
        b, c = c, b; nv = -nv
    s["pos"] += [a, b, c]; s["nrm"] += [nv, nv, nv]


def _prism(s, r0, r1, y0, y1, sides=5):
    for k in range(sides):
        a0 = 2 * math.pi * k / sides; a1 = 2 * math.pi * (k + 1) / sides
        b0 = np.array([r0 * math.cos(a0), y0, r0 * math.sin(a0)])
        b1 = np.array([r0 * math.cos(a1), y0, r0 * math.sin(a1)])
        t0 = np.array([r1 * math.cos(a0), y1, r1 * math.sin(a0)])
        t1 = np.array([r1 * math.cos(a1), y1, r1 * math.sin(a1)])
        hint = np.array([math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2)])
        _tri_flat(s, b0, b1, t1, hint)
        _tri_flat(s, b0, t1, t0, hint)


def _cone(s, yb, rb, ya, sides=6):
    apex = np.array([0.0, ya, 0.0])
    for k in range(sides):
        a0 = 2 * math.pi * k / sides; a1 = 2 * math.pi * (k + 1) / sides
        b0 = np.array([rb * math.cos(a0), yb, rb * math.sin(a0)])
        b1 = np.array([rb * math.cos(a1), yb, rb * math.sin(a1)])
        hint = np.array([math.cos((a0 + a1) / 2), 0.45, math.sin((a0 + a1) / 2)])
        _tri_flat(s, b0, b1, apex, hint)


def lod_listnac():
    trunk, crown = soup(), soup()
    _prism(trunk, 0.036, 0.024, 0.0, 0.48, 5)
    phi = (1 + 5 ** 0.5) / 2
    iv = np.array([[0, 1, phi], [0, -1, phi], [0, 1, -phi], [0, -1, -phi],
                   [1, phi, 0], [-1, phi, 0], [1, -phi, 0], [-1, -phi, 0],
                   [phi, 0, 1], [-phi, 0, 1], [phi, 0, -1], [-phi, 0, -1]], float)
    iv /= np.linalg.norm(iv, axis=1, keepdims=True)
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
             (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
             (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    cx, cy, cz = 0.0, 0.67, 0.0
    rx, ry, rz = 0.31, 0.33, 0.31
    P = np.stack([cx + iv[:, 0] * rx, cy + iv[:, 1] * ry, cz + iv[:, 2] * rz], -1)
    N = iv / np.array([rx, ry, rz]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    # orientace trojúhelníků ven (kontrola)
    pos, nrm, idx = [], [], []
    for f in faces:
        a, b, c = P[f[0]], P[f[1]], P[f[2]]
        if np.dot(np.cross(b - a, c - a), a + b + c - np.array([cx, cy, cz])) < 0:
            b, c = c, b
        base = len(pos)
        pos += [a, b, c]
        # smooth normály (12 vrcholů) -> ponecháme ploché pro jednoduchost
        nv = np.cross(b - a, c - a); nv /= np.linalg.norm(nv)
        nrm += [nv, nv, nv]
        idx += [base, base + 1, base + 2]
    crown["pos"] = pos; crown["nrm"] = nrm
    return soup_to_arrays(trunk), soup_to_arrays(crown)


def lod_jehlicnan():
    trunk, crown = soup(), soup()
    _prism(trunk, 0.032, 0.022, 0.0, 0.30, 5)
    _cone(crown, 0.20, 0.29, 0.56, 6)
    _cone(crown, 0.42, 0.23, 0.80, 6)
    _cone(crown, 0.63, 0.165, 1.00, 6)
    return (soup_to_arrays(trunk), soup_to_arrays(crown))


# ------------------------------------------------------------------ stavba GLB
def add_terrain(bs, spacing, mat_idx):
    pos, nrm, uv, ind = terrain_mesh_data(spacing)
    return bs.add_mesh(f"teren_{spacing}m", [bs.add_primitive(pos, nrm, ind, mat_idx, uv=uv)])


def add_hut(bs, mat_wall, mat_roof, spacing):
    wall, roof, info = hut_geometry(spacing)
    if wall is None:
        return None, {}
    wp, wn, wi = wall
    rp, rn, ri = roof
    mesh = bs.add_mesh("chata_Boumova", [bs.add_primitive(wp, wn, wi, mat_wall),
                                         bs.add_primitive(rp, rn, ri, mat_roof)])
    return mesh, info


def build_web():
    bs = GLB("ydpd-rip web scene builder (instanced forest)")
    tex = bs.add_jpeg_texture(open(os.path.join(DATA, "ortofoto_4096.jpg"), "rb").read(), "ortofoto_4096")
    mat_terrain = bs.add_material("ortofoto", texture=tex, roughness=1.0)
    mat_wall = bs.add_material("chata_zdivo", (0.24, 0.145, 0.08, 1), roughness=0.9, double_sided=True)
    mat_roof = bs.add_material("chata_strecha", (0.065, 0.052, 0.042, 1), roughness=0.9, double_sided=True)
    mesh_terrain = add_terrain(bs, 5, mat_terrain)
    mesh_hut, hut_info = add_hut(bs, mat_wall, mat_roof, 5)

    # materiály stromů (převzato z dodaných GLB) + meshe
    src_list = load_tree_source(os.path.join(DATA, "listnac.glb"))
    src_jehl = load_tree_source(os.path.join(DATA, "jehlicnan.glb"))
    def mat_of(pr):
        p = pr["mat"]["pbrMetallicRoughness"]
        return bs.add_material(pr["mat"]["name"], p["baseColorFactor"], p.get("metallicFactor", 0),
                               p.get("roughnessFactor", 1), pr["mat"].get("doubleSided", False))
    m_list = [bs.add_primitive(pr["pos"], pr["nrm"], pr["idx"], mat_of(pr)) for pr in src_list]
    m_jehl = [bs.add_primitive(pr["pos"], pr["nrm"], pr["idx"], mat_of(pr)) for pr in src_jehl]
    mesh_list = bs.add_mesh("listnac", m_list)
    mesh_jehl = bs.add_mesh("jehlicnan", m_jehl)

    t = np.load(os.path.join(DATA, "trees_full.npz"))
    e, n, alt = t["e"], t["n"], t["alt"]
    typ, vyska, rot, wx = t["typ"], t["vyska"], t["rot"], t["wx"]
    tr_all = np.stack([e, alt - 0.2, -n], -1).astype(np.float32)
    rot_all = np.stack([np.zeros_like(rot), np.sin(rot / 2), np.zeros_like(rot), np.cos(rot / 2)], -1).astype(np.float32)
    scl_all = np.stack([vyska * wx, vyska, vyska * wx], -1).astype(np.float32)

    tree_nodes = []
    for tp, nm, mesh in ((1, "stromy_listnate", mesh_list), (2, "stromy_jehlicnate", mesh_jehl)):
        m = typ == tp
        ni = bs.add_node(nm, mesh=mesh)
        bs.add_instancing(ni, tr_all[m], rot_all[m], scl_all[m])
        tree_nodes.append(ni)
        print(f"  {nm}: {int(m.sum())} instancí, {int(m.sum()) * (int(len(src_list[0]['idx']) // 3 + len(src_list[1]['idx']) // 3) if tp == 1 else int(len(src_jehl[0]['idx']) // 3 + len(src_jehl[1]['idx']) // 3)):,} tris")

    n_ter = bs.add_node("Teren", mesh=mesh_terrain)
    n_bud = bs.add_node("Budovy", children=[bs.add_node("chata", mesh=mesh_hut)])
    n_str = bs.add_node("Stromy", children=tree_nodes)
    for nd in (n_ter, n_bud, n_str):
        bs.doc["scenes"][0]["nodes"].append(nd)
    out = os.path.join(OUT, "scena_web_teren.glb")
    bs.finish(out)
    return out, hut_info


def build_skp():
    bs = GLB("ydpd-rip SketchUp LOD builder")
    tex = bs.add_jpeg_texture(open(os.path.join(DATA, "ortofoto_2048.jpg"), "rb").read(), "ortofoto_2048")
    mat_terrain = bs.add_material("ortofoto", texture=tex, roughness=1.0)
    mat_wall = bs.add_material("chata_zdivo", (0.24, 0.145, 0.08, 1), roughness=0.9, double_sided=True)
    mat_roof = bs.add_material("chata_strecha", (0.065, 0.052, 0.042, 1), roughness=0.9, double_sided=True)
    mat_kmen = bs.add_material("kmen", (0.18, 0.10, 0.05, 1), roughness=0.9, double_sided=True)
    mat_listi = bs.add_material("listi", (0.10, 0.28, 0.05, 1), roughness=0.9, double_sided=True)
    mat_jehlici = bs.add_material("jehlici", (0.04, 0.13, 0.05, 1), roughness=0.9, double_sided=True)
    mesh_terrain = add_terrain(bs, 8, mat_terrain)
    mesh_hut, hut_info = add_hut(bs, mat_wall, mat_roof, 8)

    lt = lod_listnac(); jt = lod_jehlicnan()
    def mk(parts, m1, m2, name):
        prs = [bs.add_primitive(parts[0][0], parts[0][1], parts[0][2], m1),
               bs.add_primitive(parts[1][0], parts[1][1], parts[1][2], m2)]
        return bs.add_mesh(name, prs)
    mesh_lod_list = mk(lt, mat_kmen, mat_listi, "listnac_LOD")
    mesh_lod_jehl = mk(jt, mat_kmen, mat_jehlici, "jehlicnan_LOD")

    t = np.load(os.path.join(DATA, "trees_lod.npz"))
    e, n, alt, typ, vyska, rot, wx = t["e"], t["n"], t["alt"], t["typ"], t["vyska"], t["rot"], t["wx"]
    nodes = []
    for i in range(e.size):
        q = [0.0, math.sin(rot[i] / 2), 0.0, math.cos(rot[i] / 2)]
        nd = bs.add_node(f"strom_{i:04d}", mesh=int(mesh_lod_list if typ[i] == 1 else mesh_lod_jehl),
                         translation=[e[i], alt[i] - 0.2, -n[i]], rotation=q,
                         scale=[vyska[i] * wx[i], vyska[i], vyska[i] * wx[i]])
        nodes.append(nd)
    n_ter = bs.add_node("Teren", mesh=mesh_terrain)
    n_bud = bs.add_node("Budovy", children=[bs.add_node("chata", mesh=mesh_hut)])
    n_str = bs.add_node("Stromy", children=nodes)
    for nd in (n_ter, n_bud, n_str):
        bs.doc["scenes"][0]["nodes"].append(nd)
    out = os.path.join(OUT, "teren_skp.glb")
    bs.finish(out)
    return out, hut_info, int(e.size)


if __name__ == "__main__":
    print("web scene:")
    out_w, hut = build_web()
    print("  ->", out_w, round(os.path.getsize(out_w) / 1e6, 2), "MB; chata:", hut)
    print("SketchUp LOD:")
    out_s, hut, ntree = build_skp()
    print("  ->", out_s, round(os.path.getsize(out_s) / 1e6, 2), "MB;", ntree, "LOD stromů; chata:", hut)
