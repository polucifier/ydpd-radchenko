import json, struct, sys, math
import numpy as np
exec(open('/tmp/opencode/merge_scene.py').read().split("# ---------- open base scene ----------")[0])

# build clean rotunda-only glb (origin nave centre, base y=0)
js={'asset':{'version':'2.0','generator':'ydpd-rip clean rotunda builder'},'scene':0,'scenes':[{'name':'Rotunda','nodes':[0]}],
    'nodes':[{'name':'Rotunda','children':[1],'translation':[0,0,0]}],'meshes':[],'materials':[],'textures':[],'images':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],
    'accessors':[],'bufferViews':[],'buffers':[]}
binA=bytearray()
def add_view(data,target=None):
    while len(binA)%4: binA.append(0)
    off=len(binA); binA.extend(data)
    v={'buffer':0,'byteOffset':off,'byteLength':len(data)}
    if target: v['target']=target
    js['bufferViews'].append(v); return len(js['bufferViews'])-1
def add_acc(arr,ctype,atype,target=None,minmax=False):
    arr=np.ascontiguousarray(arr); bv=add_view(arr.tobytes(),target)
    a={'bufferView':bv,'componentType':ctype,'count':int(arr.shape[0]),'type':atype}
    if minmax: a['min']=[float(x) for x in arr.min(axis=0)]; a['max']=[float(x) for x in arr.max(axis=0)]
    js['accessors'].append(a); return len(js['accessors'])-1
tex_cache={}
def get_tex(tex_idx):
    if tex_idx in tex_cache: return tex_cache[tex_idx]
    src=jsR['textures'][tex_idx]['source']; im=jsR['images'][src]; bv=jsR['bufferViews'][im['bufferView']]
    data=binR[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
    v=add_view(data)
    js['images'].append({'bufferView':v,'mimeType':im['mimeType'],'name':'tex%d'%src})
    js['textures'].append({'sampler':0,'source':len(js['images'])-1})
    tex_cache[tex_idx]=len(js['textures'])-1; return tex_cache[tex_idx]
ROOF_V1='/home/rhea/Downloads/ydpd-projekt/projekt-rip/textures/03-sindel.jpg'
_v1te=[None]
def get_tex_v1():
    if _v1te[0] is not None: return _v1te[0]
    data=open(ROOF_V1,'rb').read(); v=add_view(data)
    js['images'].append({'bufferView':v,'mimeType':'image/jpeg','name':'sindel_v1'})
    js['textures'].append({'sampler':0,'source':len(js['images'])-1})
    _v1te[0]=len(js['textures'])-1; return _v1te[0]
prims=[]; meshnodes=[]; tris=0
for k,mat in enumerate(sorted(bymat)):
    rm=jsR['materials'][mat]; name=rm['name']
    texidx=rm['pbrMetallicRoughness']['baseColorTexture']['index']
    nm=name.lower(); metallic,rough=0.0,0.9
    if nm.startswith('kriz'): metallic,rough=0.75,0.38
    elif nm.startswith('sklo'): metallic,rough=0.0,1.0
    elif nm.startswith('dvere'): metallic,rough=0.35,0.55
    if 'sindel' in nm:
        ti=get_tex_v1(); outname='sindel'
    else:
        ti=get_tex(texidx); outname=name
    js['materials'].append({'name':outname,'pbrMetallicRoughness':{'baseColorTexture':{'index':ti},'metallicFactor':metallic,'roughnessFactor':rough},'doubleSided':True})
    mi=len(js['materials'])-1
    P=[];N=[];U=[];I=[];off=0
    for wp,wn,uv,idx in bymat[mat]:
        P.append(wp); N.append(wn); U.append(uv); I.append(idx+off); off+=len(wp)
    P=np.vstack(P).astype(np.float32); N=np.vstack(N).astype(np.float32); U=np.vstack(U).astype(np.float32); I=np.vstack(I).astype(np.uint32)
    tris+=len(I)
    pa=add_acc(P,5126,'VEC3',34962,True); na=add_acc(N,5126,'VEC3',34962); ua=add_acc(U,5126,'VEC2',34962); ia=add_acc(I.reshape(-1),5125,'SCALAR',34963)
    js['meshes'].append({'name':name,'primitives':[{'attributes':{'POSITION':pa,'NORMAL':na,'TEXCOORD_0':ua},'indices':ia,'material':mi,'mode':4}]})
    meshnodes.append({'name':name,'mesh':len(js['meshes'])-1})
js['nodes'][0]['children']=list(range(1,1+len(meshnodes)))
js['nodes'].extend(meshnodes)
save_glb('/tmp/opencode/build/rotunda.glb', js, bytes(binA))
print('rotunda clean tris',tris,'size',len(binA))
