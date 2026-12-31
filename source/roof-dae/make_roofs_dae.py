# Build a COLLADA (.dae) with the 3 conical roofs mapped with concentric shingle courses
# (same analytic UVs as merge_scene.py) so the SKP itself can show the roofs correctly after import.
import json, struct, math, os, shutil, zipfile, datetime
import numpy as np

SRC = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/output/rip-rotunda.glb'
OUTDIR = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/output/strechy-sindel-kruhy'
TEX = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/textures/03-sindel.jpg'
ROOF_TILE = 0.96
AXES = [(0.0, 0.0), (4.145, 0.015), (-5.51, -0.215)]
NAMES = ['Strecha_lod', 'Strecha_apsida', 'Strecha_vez']

def load_glb(path):
    d=open(path,'rb').read(); off=12; ln=struct.unpack('<I',d[8:12])[0]; js=None; b=b''
    while off<ln:
        clen,ctype=struct.unpack('<II',d[off:off+8]); data=d[off+8:off+8+clen]; off+=8+clen
        if ctype==0x4E4F534A: js=json.loads(data.decode('utf-8'))
        elif ctype==0x004E4942: b=data
    return js,b
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc_data(js,bin_,idx):
    a=js['accessors'][idx]; bv=js['bufferViews'][a['bufferView']]
    dt=CT[a['componentType']]; n=NC[a['type']]; cnt=a['count']
    start=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(bin_,dtype=dt,count=cnt*n,offset=start).reshape(cnt,n).copy()
def trs(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    M=np.eye(4)
    if 'scale' in n: M=M@np.diag(list(n['scale'])+[1.0])
    if 'rotation' in n:
        x,y,z,w=n['rotation']
        R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],[0,0,0,1]],float)
        M=R@M
    if 'translation' in n:
        T=np.eye(4); T[:3,3]=n['translation']; M=T@M
    return M

jsR, binR = load_glb(SRC)
BASE = 460.5968
world = {}
def walk(i, P):
    M = P @ trs(jsR['nodes'][i]); world[i] = M
    for c in jsR['nodes'][i].get('children', []): walk(c, M)
for r in jsR['scenes'][jsR.get('scene', 0)]['nodes']: walk(r, np.eye(4))

def roof_axis(wp):
    yr = wp[:,1] - BASE
    if yr.max() > 12.5: return 2
    if wp[:,0].mean() > 2.0: return 1
    return 0

def roof_uv(wp, k):
    ax, az = AXES[k]
    dx = wp[:,0]-ax; dz = wp[:,2]-az; rho = np.hypot(dx, dz); y = wp[:,1]
    R_eff = np.percentile(rho, 99.5)
    rim = rho > 0.95*R_eff
    y_rim = np.median(y[rim]) if rim.any() else y.min()
    H_eff = max(float(y.max() - y_rim), 0.2)
    t = np.clip(rho / R_eff, 0.0, 1.0)
    c = 2.0*H_eff/R_eff
    def F(u):
        cu = c*u
        return 0.5*(u*np.sqrt(1.0+cu*cu) + np.arcsinh(cu)/c)
    s = R_eff*(F(1.0) - F(t))                       # arc length from rim (m), 0 at rim
    phi = np.arctan2(dz, dx)
    N = max(1, int(round(2*np.pi*R_eff/ROOF_TILE)))
    u = (phi/(2*np.pi) + 0.5)*N
    # COLLADA/OpenGL UV origin is bottom-left (V=0 = bottom row of image) -> V = s/TILE
    v = s / ROOF_TILE
    return np.stack([u, v], axis=1), R_eff, N, float(s.max())

meshes = {}
for ni, n in enumerate(jsR['nodes']):
    if 'mesh' not in n: continue
    M = world[ni]; R3 = M[:3,:3]; det = np.linalg.det(R3)
    for p in jsR['meshes'][n['mesh']]['primitives']:
        mat = p.get('material')
        if mat is None: continue
        if 'sindel' not in (jsR['materials'][mat].get('name') or '').lower(): continue
        pos = acc_data(jsR, binR, p['attributes']['POSITION']).astype(np.float64)
        idx = acc_data(jsR, binR, p['indices']).astype(np.int64).reshape(-1, 3)
        wp = (R3 @ pos.T).T + M[:3, 3]
        if det < 0: idx = idx[:, ::-1]
        k = roof_axis(wp)
        uv, R_eff, N, smax = roof_uv(wp, k)
        # glTF world (x east, y up, z south) -> SketchUp world (X east, Y north, Z up), metres
        su = np.stack([wp[:,0], -wp[:,2], wp[:,1]], axis=1)
        print(NAMES[k], 'verts', len(su), 'tris', len(idx), 'R %.3f N %d wraps, arc %.2f m -> %.2f tiles' % (R_eff, N, smax, smax/ROOF_TILE))
        meshes[k] = (su, uv, idx)

def fmt(arr, prec=6):
    return ' '.join(('%.'+str(prec)+'f') % x for x in arr)

created = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
X = ['<?xml version="1.0" encoding="utf-8"?>',
     '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
     '  <asset>',
     '    <contributor><authoring_tool>ydpd-rip roof UV fix (analytic concentric shingle courses)</authoring_tool></contributor>',
     '    <created>%s</created>' % created,
     '    <modified>%s</modified>' % created,
     '    <unit name="meter" meter="1"/>',
     '    <up_axis>Z_UP</up_axis>',
     '  </asset>',
     '  <library_images>',
     '    <image id="img-sindel" name="03-sindel"><init_from>03-sindel.jpg</init_from></image>',
     '  </library_images>',
     '  <library_effects>',
     '    <effect id="fx-sindel">',
     '      <profile_COMMON>',
     '        <newparam sid="surf-sindel"><surface type="2D"><init_from>img-sindel</init_from></surface></newparam>',
     '        <newparam sid="samp-sindel"><sampler2D><source>surf-sindel</source></sampler2D></newparam>',
     '        <technique sid="common">',
     '          <lambert>',
     '            <emission><color>0 0 0 1</color></emission>',
     '            <ambient><color>1 1 1 1</color></ambient>',
     '            <diffuse><texture texture="samp-sindel" texcoord="UVSET0"/></diffuse>',
     '          </lambert>',
     '        </technique>',
     '      </profile_COMMON>',
     '    </effect>',
     '  </library_effects>',
     '  <library_materials>',
     '    <material id="mat-sindel" name="Sindel_kruhy"><instance_effect url="#fx-sindel"/></material>',
     '  </library_materials>',
     '  <library_geometries>']
for k in range(3):
    su, uv, idx = meshes[k]
    gid = ['lod', 'apsida', 'vez'][k]
    nv = len(su); nt = len(idx)
    X += ['    <geometry id="geom-%s" name="%s">' % (gid, NAMES[k]),
          '      <mesh>',
          '        <source id="%s-pos">' % gid,
          '          <float_array id="%s-pos-arr" count="%d">%s</float_array>' % (gid, nv*3, fmt(su.ravel())),
          '          <technique_common><accessor source="#%s-pos-arr" count="%d" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common>' % (gid, nv),
          '        </source>',
          '        <source id="%s-uv">' % gid,
          '          <float_array id="%s-uv-arr" count="%d">%s</float_array>' % (gid, nv*2, fmt(uv.ravel())),
          '          <technique_common><accessor source="#%s-uv-arr" count="%d" stride="2"><param name="S" type="float"/><param name="T" type="float"/></accessor></technique_common>' % (gid, nv),
          '        </source>',
          '        <vertices id="%s-verts"><input semantic="POSITION" source="#%s-pos"/></vertices>' % (gid, gid),
          '        <triangles material="mat-sindel" count="%d">' % nt,
          '          <input semantic="VERTEX" source="#%s-verts" offset="0"/>' % gid,
          '          <input semantic="TEXCOORD" source="#%s-uv" offset="1" set="0"/>' % gid,
          '          <p>%s</p>' % ' '.join('%d %d %d %d %d %d' % (a, a, b, b, c, c) for a, b, c in idx.tolist()),
          '        </triangles>',
          '      </mesh>',
          '    </geometry>']
X += ['  </library_geometries>', '  <library_visual_scenes>', '    <visual_scene id="Scene" name="Scene">']
for k in range(3):
    gid = ['lod', 'apsida', 'vez'][k]
    X += ['      <node id="node-%s" name="%s" type="NODE">' % (gid, NAMES[k]),
          '        <instance_geometry url="#geom-%s">' % gid,
          '          <bind_material><technique_common><instance_material symbol="mat-sindel" target="#mat-sindel"/></technique_common></bind_material>',
          '        </instance_geometry>',
          '      </node>']
X += ['    </visual_scene>', '  </library_visual_scenes>', '  <scene><instance_visual_scene url="#Scene"/></scene>', '</COLLADA>']

os.makedirs(OUTDIR, exist_ok=True)
dae_path = os.path.join(OUTDIR, 'strechy-sindel-kruhy.dae')
open(dae_path, 'w', encoding='utf-8').write('\n'.join(X) + '\n')
shutil.copyfile(TEX, os.path.join(OUTDIR, '03-sindel.jpg'))
zp = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/output/strechy-sindel-kruhy.zip'
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(dae_path, 'strechy-sindel-kruhy.dae')
    z.write(os.path.join(OUTDIR, '03-sindel.jpg'), '03-sindel.jpg')
print('wrote', dae_path, os.path.getsize(dae_path), 'zip', os.path.getsize(zp))
