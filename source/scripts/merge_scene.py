import json, struct, sys, math
import numpy as np

# ---------- glb io ----------
def load_glb(path):
    d=open(path,'rb').read(); off=12; ln=struct.unpack('<I',d[8:12])[0]; js=None; b=b''
    while off<ln:
        clen,ctype=struct.unpack('<II',d[off:off+8]); data=d[off+8:off+8+clen]; off+=8+clen
        if ctype==0x4E4F534A: js=json.loads(data.decode('utf-8'))
        elif ctype==0x004E4942: b=data
    return js,b

def save_glb(path, js, b):
    # pad bin to 4
    while len(b)%4: b+=b'\x00'
    js['buffers']=[{'byteLength':len(b)}]
    jb=json.dumps(js,separators=(',',':')).encode('utf-8')
    while len(jb)%4: jb+=b' '
    total=12+8+len(jb)+8+len(b)
    with open(path,'wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,total))
        f.write(struct.pack('<II',len(jb),0x4E4F534A)); f.write(jb)
        f.write(struct.pack('<II',len(b),0x004E4942)); f.write(b)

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


# ---------- analytic circular (concentric rings) roof UVs ----------
ROOF_TILE = 0.96  # metres per repeat: texture 03-sindel.jpg has 6 courses per tile -> 0.16 m course
_roof_axes = [(0.0, 0.0), (4.145, 0.015), (-5.51, -0.215)]  # nave, apse, tower (x, z)
def roof_axis(wp):
    """Pick which conical roof a primitive belongs to from its position."""
    yr = wp[:,1] - BASE
    if yr.max() > 12.5: return 2          # tower roof (rim 13.32, apex 14.64)
    if wp[:,0].mean() > 2.0: return 1     # apse roof (x 1.23..7.06)
    return 0                              # nave roof
def roof_uv(wp, uv, k):
    """Re-project UVs: U = azimuth (integer repeats around), V = slant arc length from rim (parabolic profile fit, flipped so course shadows sit at lower edge)."""
    ax, az = _roof_axes[k]
    p = wp.copy(); out = uv.copy()
    dx = p[:,0]-ax; dz = p[:,2]-az; rho = np.hypot(dx,dz); y = p[:,1]
    R_eff = np.percentile(rho, 99.5)
    rim_sel = rho > 0.95*R_eff
    y_rim = np.median(y[rim_sel]) if rim_sel.any() else y.min()
    H_eff = max(float(y.max() - y_rim), 0.2)
    t = np.clip(rho / R_eff, 0.0, 1.0)
    c = 2.0 * H_eff / R_eff
    def F(u):
        cu = c*u
        return 0.5*(u*np.sqrt(1.0+cu*cu) + np.arcsinh(cu)/c)
    s = R_eff * (F(1.0) - F(t))                      # meridian arc length from rim (m)
    phi = np.arctan2(dz, dx)
    N = max(1, int(round(2*np.pi*R_eff / ROOF_TILE)))
    out[:,0] = (phi/(2*np.pi) + 0.5) * N
    out[:,1] = 1.0 - s / ROOF_TILE
    return out

# ---------- bake rotunda ----------
BASE=460.5968
jsR,binR=load_glb('/home/rhea/Downloads/ydpd-projekt/projekt-rip/output/rip-rotunda-v2.glb')
world={}
def walk(i,P):
    M=P@trs(jsR['nodes'][i]); world[i]=M
    for c in jsR['nodes'][i].get('children',[]): walk(c,M)
for r in jsR['scenes'][jsR.get('scene',0)]['nodes']: walk(r,np.eye(4))
bymat={}
for ni,n in enumerate(jsR['nodes']):
    if 'mesh' not in n: continue
    M=world[ni]; R3=M[:3,:3]; det=np.linalg.det(R3); NM=np.linalg.inv(R3).T
    for p in jsR['meshes'][n['mesh']]['primitives']:
        pos=acc_data(jsR,binR,p['attributes']['POSITION']).astype(np.float64)
        nrm=acc_data(jsR,binR,p['attributes']['NORMAL']).astype(np.float64)
        uv=acc_data(jsR,binR,p['attributes']['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(pos),2))
        idx=acc_data(jsR,binR,p['indices']).astype(np.int64).reshape(-1,3)
        wp=(R3@pos.T).T+M[:3,3]; wn=(NM@nrm.T).T
        ln=np.linalg.norm(wn,axis=1,keepdims=True); ln[ln==0]=1; wn/=ln
        if det<0: idx=idx[:,::-1]
        mat=p.get('material')
        if mat is None: continue   # cap discs without material (hidden) - skip
        mname = (jsR['materials'][mat].get('name') or '').lower()
        if 'sindel' in mname or 'strech' in mname or 'roof' in mname:
            uv = roof_uv(wp, uv, roof_axis(wp))
        # smooth radial normals for the tower outer wall (SU export has tilted normals on wall facets around the windows -> visible vertical shadow bands)
        dxw = wp[:,0] + 5.51; dzw = wp[:,2] + 0.215; rhow = np.hypot(dxw, dzw)
        onwall = (rhow > 2.55) & (rhow < 2.60) & ((wp[:,1] - BASE) > -0.05) & ((wp[:,1] - BASE) < 13.10)
        if onwall.sum() > 3:
            tri_ok = onwall[idx].all(axis=1)
            if tri_ok.any():
                tri = wp[idx[tri_ok]]
                tn = np.cross(tri[:,1] - tri[:,0], tri[:,2] - tri[:,0])
                tn /= np.maximum(np.linalg.norm(tn, axis=1, keepdims=True), 1e-12)
                walltri = np.abs(tn[:,1]) < 0.6           # vertical wall facets only (not ring/sill faces)
                if walltri.any():
                    vids = np.unique(idx[tri_ok][walltri].ravel())
                    wn[vids,0] = dxw[vids] / np.maximum(rhow[vids], 1e-9)
                    wn[vids,1] = 0.0
                    wn[vids,2] = dzw[vids] / np.maximum(rhow[vids], 1e-9)
        wp[:,1]-=BASE          # base at y=0
        bymat.setdefault(mat,[]).append((wp,wn,uv,idx))

# ---------- open base scene ----------
js0,bin0=load_glb('/home/rhea/Downloads/ydpd-projekt/projekt-rip/output/scena_web_teren.glb')
# tune tree / terrain material tones for the web viewer
for m in js0['materials']:
    nm=m.get('name','')
    if nm=='listi': m['pbrMetallicRoughness']['baseColorFactor']=[0.095,0.175,0.075,1.0]
    elif nm=='jehlici': m['pbrMetallicRoughness']['baseColorFactor']=[0.045,0.105,0.060,1.0]
    elif nm=='kmen': m['pbrMetallicRoughness']['baseColorFactor']=[0.135,0.095,0.065,1.0]
while len(bin0)%4: bin0+=b'\x00'
binA=bytearray(bin0)
def add_view(data, target=None):
    while len(binA)%4: binA.append(0)
    off=len(binA); binA.extend(data)
    v={'buffer':0,'byteOffset':off,'byteLength':len(data)}
    if target: v['target']=target
    js0['bufferViews'].append(v); return len(js0['bufferViews'])-1
def add_acc(arr, ctype, atype, target=None, minmax=False):
    arr=np.ascontiguousarray(arr)
    bv=add_view(arr.tobytes(), target)
    a={'bufferView':bv,'componentType':ctype,'count':int(arr.shape[0]),'type':atype}
    if minmax:
        a['min']=[float(x) for x in arr.min(axis=0)]; a['max']=[float(x) for x in arr.max(axis=0)]
    js0['accessors'].append(a); return len(js0['accessors'])-1

# sampler for repeat + clamp
js0['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
REP_SAMPLER=len(js0['samplers'])-1
mats=js0['materials']; new_mat={}; tex_cache={}
def get_tex(tex_idx):
    if tex_idx in tex_cache: return tex_cache[tex_idx]
    src=jsR['textures'][tex_idx]['source']; im=jsR['images'][src]
    bv=jsR['bufferViews'][im['bufferView']]
    data=binR[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
    v=add_view(data)
    js0['images'].append({'bufferView':v,'mimeType':im['mimeType'],'name':'rotunda_'+str(src)})
    js0['textures'].append({'sampler':REP_SAMPLER,'source':len(js0['images'])-1})
    tex_cache[tex_idx]=len(js0['textures'])-1
    return tex_cache[tex_idx]

# web roof uses the original procedural shingle texture 03-sindel.jpg (v1) with analytic circular UVs;
# the SKP keeps sindel-v2, the web overrides it
ROOF_V1 = '/home/rhea/Downloads/ydpd-projekt/projekt-rip/textures/03-sindel.jpg'
_v1_tex = None
def get_tex_v1():
    global _v1_tex
    if _v1_tex is not None: return _v1_tex
    data = open(ROOF_V1, 'rb').read()
    v = add_view(data)
    js0['images'].append({'bufferView': v, 'mimeType': 'image/jpeg', 'name': 'sindel_v1'})
    js0['textures'].append({'sampler': REP_SAMPLER, 'source': len(js0['images'])-1})
    _v1_tex = len(js0['textures'])-1
    return _v1_tex

rotunda_prims=[]; rot_tris=0
for mat in sorted(bymat):
    rm=jsR['materials'][mat]; name=rm['name']
    texidx=rm['pbrMetallicRoughness']['baseColorTexture']['index']
    nm=name.lower()
    metallic, rough = 0.0, 0.9
    if nm.startswith('kriz'): metallic, rough = 0.75, 0.38
    elif nm.startswith('sklo'): metallic, rough = 0.0, 0.25
    elif nm.startswith('dvere'): metallic, rough = 0.35, 0.55
    if 'sindel' in nm:
        ti = get_tex_v1(); outname = 'r_sindel'
    else:
        ti = get_tex(texidx); outname = 'r_'+name
    m={'name':outname,'pbrMetallicRoughness':{'baseColorTexture':{'index':ti},'metallicFactor':metallic,'roughnessFactor':rough},'doubleSided':True}
    js0['materials'].append(m); mi=len(js0['materials'])-1
    P=[];N=[];U=[];I=[];off=0
    for wp,wn,uv,idx in bymat[mat]:
        P.append(wp); N.append(wn); U.append(uv); I.append(idx+off); off+=len(wp)
    P=np.vstack(P).astype(np.float32); N=np.vstack(N).astype(np.float32); U=np.vstack(U).astype(np.float32); I=np.vstack(I).astype(np.uint32)
    rot_tris+=len(I)
    pa=add_acc(P,5126,'VEC3',34962,True); na=add_acc(N,5126,'VEC3',34962); ua=add_acc(U,5126,'VEC2',34962)
    ia=add_acc(I.reshape(-1),5125,'SCALAR',34963)
    rotunda_prims.append({'attributes':{'POSITION':pa,'NORMAL':na,'TEXCOORD_0':ua},'indices':ia,'material':mi,'mode':4})
js0['meshes'].append({'name':'rotunda','primitives':rotunda_prims})
rot_mesh=len(js0['meshes'])-1

# ---------- foundation / sokl (hides terrain gaps at the sloping summit) ----------
def cyl(cx,cz,r,y0,y1,seg=48):
    ang=np.linspace(0,2*np.pi,seg+1)
    # side
    P=[];N=[];I=[]
    for i in range(seg+1):
        x=cx+r*math.sin(ang[i]); z=cz+r*math.cos(ang[i])
        P+= [[x,y0,z],[x,y1,z]]; N+=[[math.sin(ang[i]),0,math.cos(ang[i])]]*2
    for i in range(seg):
        a=2*i; I+=[a,a+2,a+1, a+1,a+2,a+3]
    # top cap
    base=len(P); P.append([cx,y1,cz]); N.append([0,1,0])
    for i in range(seg+1):
        x=cx+r*math.sin(ang[i]); z=cz+r*math.cos(ang[i]); P.append([x,y1,z]); N.append([0,1,0])
    for i in range(seg):
        I+=[base, base+1+i, base+2+i]
    return np.array(P,np.float32),np.array(N,np.float32),np.array(I,np.uint32)
sokl_parts=[]
# local coords (base y=0): bottom well below terrain, top 0.10 above base
sokl_parts.append(cyl(0.0,0.0,4.29,-1.10,0.10))            # nave
sokl_parts.append(cyl(4.145,0.015,2.73,-1.10,0.10))        # apse
sokl_parts.append(cyl(-5.51,-0.215,2.61,-1.10,0.10))       # tower
P=np.vstack([p[0] for p in sokl_parts]); N=np.vstack([p[1] for p in sokl_parts])
I=[]; off=0
for p in sokl_parts: I.append(p[2]+off); off+=len(p[0])
I=np.concatenate(I)
s_mat={'name':'sokl_kamen','pbrMetallicRoughness':{'baseColorFactor':[0.52,0.50,0.46,1.0],'metallicFactor':0.0,'roughnessFactor':0.95},'doubleSided':True}
js0['materials'].append(s_mat); smi=len(js0['materials'])-1
pa=add_acc(P,5126,'VEC3',34962,True); na=add_acc(N,5126,'VEC3',34962); ia=add_acc(I,5125,'SCALAR',34963)
js0['meshes'].append({'name':'sokl','primitives':[{'attributes':{'POSITION':pa,'NORMAL':na},'indices':ia,'material':smi,'mode':4}]})
sokl_mesh=len(js0['meshes'])-1

# nodes
js0['nodes'].append({'name':'rotunda_mesh','mesh':rot_mesh})
n_rm=len(js0['nodes'])-1
js0['nodes'].append({'name':'sokl','mesh':sokl_mesh})
n_sk=len(js0['nodes'])-1
js0['nodes'].append({'name':'Rotunda','children':[n_rm,n_sk],'translation':[0.0,BASE,0.0]})
n_parent=len(js0['nodes'])-1
js0['scenes'][0]['nodes'].append(n_parent)
save_glb('/tmp/opencode/build/scena_web.glb', js0, bytes(binA))
print('rotunda tris',rot_tris,'scene size',len(binA))
