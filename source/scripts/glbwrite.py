"""glbwrite.py — minimalistický zápis glTF 2.0 (GLB) v čistém Pythonu (numpy)."""
import json, struct
import numpy as np

F32, U16, U32, U8 = 5126, 5123, 5125, 5121
ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER = 34962, 34963
TRIANGLES = 4


class GLB:
    def __init__(self, generator="ydpd-rip procedural builder"):
        self.bin = bytearray()
        self.doc = {
            "asset": {"version": "2.0", "generator": generator},
            "scene": 0,
            "scenes": [{"name": "Scena", "nodes": []}],
            "nodes": [], "meshes": [], "materials": [],
            "accessors": [], "bufferViews": [], "buffers": [],
        }
        self.extensionsUsed = set()

    # ---------- binární data ----------
    def _view(self, data: bytes, target=None):
        pad = (-len(self.bin)) % 4
        if pad:
            self.bin += b"\x00" * pad
        off = len(self.bin)
        self.bin += data
        bv = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
        if target is not None:
            bv["target"] = target
        self.doc["bufferViews"].append(bv)
        return len(self.doc["bufferViews"]) - 1

    def accessor(self, arr, ctype, atype, target=None, minmax=False):
        arr = np.ascontiguousarray(arr)
        bv = self._view(arr.tobytes(), target)
        acc = {"bufferView": bv, "componentType": ctype,
               "count": int(arr.shape[0]) if arr.ndim > 1 else int(arr.size), "type": atype}
        if minmax:
            a = arr.reshape(arr.shape[0], -1)
            acc["min"] = [float(v) for v in a.min(0)]
            acc["max"] = [float(v) for v in a.max(0)]
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"]) - 1

    # ---------- materiály / textury ----------
    def add_jpeg_texture(self, jpeg_bytes: bytes, name="texture"):
        bv = self._view(jpeg_bytes)
        self.doc.setdefault("images", []).append({"bufferView": bv, "mimeType": "image/jpeg", "name": name})
        self.doc.setdefault("samplers", []).append(
            {"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071})
        self.doc.setdefault("textures", []).append(
            {"sampler": len(self.doc["samplers"]) - 1, "source": len(self.doc["images"]) - 1, "name": name})
        return len(self.doc["textures"]) - 1

    def add_material(self, name, rgba=(1, 1, 1, 1), metallic=0.0, roughness=1.0,
                     double_sided=False, texture=None):
        pbr = {"baseColorFactor": [float(v) for v in rgba],
               "metallicFactor": float(metallic), "roughnessFactor": float(roughness)}
        if texture is not None:
            pbr["baseColorTexture"] = {"index": int(texture)}
            pbr.pop("baseColorFactor", None)
        m = {"name": name, "pbrMetallicRoughness": pbr}
        if double_sided:
            m["doubleSided"] = True
        self.doc["materials"].append(m)
        return len(self.doc["materials"]) - 1

    # ---------- geometrie ----------
    def add_primitive(self, pos, nrm, idx, material, uv=None):
        pos = np.ascontiguousarray(pos, dtype=np.float32)
        nrm = np.ascontiguousarray(nrm, dtype=np.float32)
        idx = np.ascontiguousarray(idx)
        if idx.dtype not in (np.uint16, np.uint32):
            idx = idx.astype(np.uint32 if pos.shape[0] > 65535 else np.uint16)
        attrs = {
            "POSITION": self.accessor(pos, F32, "VEC3", ARRAY_BUFFER, minmax=True),
            "NORMAL": self.accessor(nrm, F32, "VEC3", ARRAY_BUFFER),
        }
        if uv is not None:
            attrs["TEXCOORD_0"] = self.accessor(np.ascontiguousarray(uv, dtype=np.float32), F32, "VEC2", ARRAY_BUFFER)
        ia = self.accessor(idx.ravel(), U16 if idx.dtype == np.uint16 else U32, "SCALAR", ELEMENT_ARRAY_BUFFER)
        return {"attributes": attrs, "indices": ia, "material": int(material), "mode": TRIANGLES}

    def add_mesh(self, name, primitives):
        self.doc["meshes"].append({"name": name, "primitives": primitives})
        return len(self.doc["meshes"]) - 1

    def add_instancing(self, node_idx, tr, rot, scl):
        """přidá EXT_mesh_gpu_instancing na uzel (N x 3 překlad, N x 4 kvaternion, N x 3 měřítko)."""
        self.extensionsUsed.add("EXT_mesh_gpu_instancing")
        a = {
            "TRANSLATION": self.accessor(np.asarray(tr, np.float32), F32, "VEC3", minmax=True),
            "ROTATION": self.accessor(np.asarray(rot, np.float32), F32, "VEC4"),
            "SCALE": self.accessor(np.asarray(scl, np.float32), F32, "VEC3"),
        }
        self.doc["nodes"][node_idx].setdefault("extensions", {})["EXT_mesh_gpu_instancing"] = {"attributes": a}

    # ---------- uzly ----------
    def add_node(self, name, mesh=None, translation=None, rotation=None, scale=None,
                 children=None, root=False):
        n = {"name": name}
        if mesh is not None:
            n["mesh"] = int(mesh)
        if translation is not None:
            n["translation"] = [float(v) for v in translation]
        if rotation is not None:
            n["rotation"] = [float(v) for v in rotation]
        if scale is not None:
            n["scale"] = [float(v) for v in scale]
        if children is not None:
            n["children"] = [int(c) for c in children]
        self.doc["nodes"].append(n)
        i = len(self.doc["nodes"]) - 1
        if root:
            self.doc["scenes"][0]["nodes"].append(i)
        return i

    # ---------- zápis ----------
    def finish(self, path):
        pad = (-len(self.bin)) % 4
        if pad:
            self.bin += b"\x00" * pad
        self.doc["buffers"] = [{"byteLength": len(self.bin)}]
        if self.extensionsUsed:
            self.doc["extensionsUsed"] = sorted(self.extensionsUsed)
        jb = json.dumps(self.doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        jb += b" " * ((-len(jb)) % 4)
        total = 12 + 8 + len(jb) + 8 + len(self.bin)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, total))
            f.write(struct.pack("<I4s", len(jb), b"JSON"))
            f.write(jb)
            f.write(struct.pack("<I4s", len(self.bin), b"BIN\x00"))
            f.write(bytes(self.bin))


# ---------- čtení cizího GLB (pro extrakci meshí stromů) ----------
def read_glb(path):
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and ver == 2
    off = 12
    doc = None
    binbuf = b""
    while off < len(data):
        clen, ctype = struct.unpack("<I4s", data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == b"JSON":
            doc = json.loads(chunk)
        elif ctype == b"BIN\x00":
            binbuf = chunk
        off += 8 + clen
    return doc, binbuf


def read_accessor(doc, binbuf, idx):
    a = doc["accessors"][idx]
    bv = doc["bufferViews"][a["bufferView"]]
    dt = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
          5125: np.uint32, 5126: np.float32}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", ncomp * np.dtype(dt).itemsize)
    count = a["count"]
    if stride == ncomp * np.dtype(dt).itemsize:
        arr = np.frombuffer(binbuf, dtype=dt, count=count * ncomp, offset=off)
        return arr.reshape(count, ncomp) if ncomp > 1 else arr.copy()
    out = np.empty((count, ncomp), dtype=dt)
    for i in range(count):
        out[i] = np.frombuffer(binbuf, dtype=dt, count=ncomp, offset=off + i * stride)
    return out if ncomp > 1 else out[:, 0]
