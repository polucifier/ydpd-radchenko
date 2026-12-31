import json, struct, sys, math
import numpy as np

def load_glb(path):
    d=open(path,'rb').read()
    magic,ver,length=struct.unpack('<4sII',d[:12])
    off=12; js=None; bin_=b''
    while off<length:
        clen,ctype=struct.unpack('<II',d[off:off+8]); data=d[off+8:off+8+clen]; off+=8+clen
        if ctype==0x4E4F534A: js=json.loads(data.decode('utf-8'))
        elif ctype==0x004E4942: bin_=data
    return js,bin_

CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc_data(js,bin_,idx):
    a=js['accessors'][idx]; bv=js['bufferViews'][a['bufferView']]
    dt=CT[a['componentType']]; n=NC[a['type']]; cnt=a['count']
    start=bv.get('byteOffset',0)+a.get('byteOffset',0)
    stride=bv.get('byteStride',0)
    if stride and stride!=np.dtype(dt).itemsize*n:
        arr=np.zeros((cnt,n),dtype=dt)
        for i in range(cnt):
            arr[i]=np.frombuffer(bin_,dtype=dt,count=n,offset=start+i*stride)
    else:
        arr=np.frombuffer(bin_,dtype=dt,count=cnt*n,offset=start).reshape(cnt,n)
    return arr.copy()

def trs(n):
    if 'matrix' in n: return np.array(n['matrix'],float).reshape(4,4).T
    M=np.eye(4)
    if 'scale' in n: M=M@np.diag(list(n['scale'])+[1.0])
    if 'rotation' in n:
        x,y,z,w=n['rotation']
        R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0],
                    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0],
                    [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0],
                    [0,0,0,1]],float)
        M=R@M
    if 'translation' in n:
        T=np.eye(4); T[:3,3]=n['translation']; M=T@M
    return M

js,bin_=load_glb(sys.argv[1])
nodes=js['nodes']; meshes=js['meshes']
world={}
def walk(i,P):
    M=P@trs(nodes[i]); world[i]=M
    for c in nodes[i].get('children',[]): walk(c,M)
root=js['scenes'][js.get('scene',0)]['nodes']
for r in root: walk(r,np.eye(4))

prims=[]
for ni,n in enumerate(nodes):
    if 'mesh' not in n: continue
    M=world[ni]; R3=M[:3,:3]
    det=np.linalg.det(R3)
    NM=np.linalg.inv(R3).T
    for p in meshes[n['mesh']]['primitives']:
        pos=acc_data(js,bin_,p['attributes']['POSITION']).astype(np.float64)
        nrm=acc_data(js,bin_,p['attributes']['NORMAL']).astype(np.float64) if 'NORMAL' in p['attributes'] else None
        uv=acc_data(js,bin_,p['attributes']['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in p['attributes'] else None
        idx=acc_data(js,bin_,p['indices']).astype(np.int64).reshape(-1,3) if 'indices' in p else np.arange(len(pos)).reshape(-1,3)
        wp=(R3@pos.T).T + M[:3,3]
        wn=(NM@nrm.T).T if nrm is not None else None
        if wn is not None:
            ln=np.linalg.norm(wn,axis=1,keepdims=True); ln[ln==0]=1; wn=wn/ln
        if det<0: idx=idx[:,::-1]
        prims.append(dict(node=ni,name=n.get('name'),mat=p.get('material'),pos=wp,nrm=wn,uv=uv,idx=idx))
allp=np.vstack([p['pos'] for p in prims])
print('total prims',len(prims),'verts',len(allp),'tris',sum(len(p['idx']) for p in prims))
print('bbox all: x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f'%(allp[:,0].min(),allp[:,0].max(),allp[:,1].min(),allp[:,1].max(),allp[:,2].min(),allp[:,2].max()))
# diagnostics: per material bbox and by some named nodes
for name in ['Okno_apsida_lod','Okno_apsida_lod_1','Okno_vez','Okno_vez_1','Rozdíl','Active View']:
    pass
import collections
bymat=collections.defaultdict(list)
for p in prims: bymat[p['mat']].append(p)
for m,ps in sorted(bymat.items(), key=lambda kv: (kv[0] is None, kv[0])):
    pts=np.vstack([p['pos'] for p in ps])
    print('mat',m,js['materials'][m]['name'] if m is not None else None,'tris',sum(len(p['idx']) for p in ps),'bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f'%(pts[:,0].min(),pts[:,0].max(),pts[:,1].min(),pts[:,1].max(),pts[:,2].min(),pts[:,2].max()))
# named nodes world positions
for ni,n in enumerate(nodes):
    if n.get('name') and n['name'] not in ('Geom3D','Geom3D_','Sindel'):
        print('node',ni,n['name'],'world pos', np.round(world[ni][:3,3],3))
np.savez('/tmp/opencode/rotunda_baked_raw.npz', **{f'p{i}_{k}':v for i,p in enumerate(prims) for k,v in p.items() if isinstance(v,np.ndarray)})
