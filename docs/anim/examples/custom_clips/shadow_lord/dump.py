from rig import *
data,secs,joints,clips=load()
from collections import Counter
print(Counter(hex(s.type_code) for s in secs))
idl=clips['idl0']
gi=world(joints,idl,0)
cnt=Counter()
for name,v,pr in meshes(data,secs):
    print('mesh',name,len(v),'prims',len(pr),[ (p.texture_name if hasattr(p,'texture_name') else '') for p in pr][:4])
    for p in pr:
        for c in (p.corners if hasattr(p,'corners') else []):
            x=v[c.vertex_index]
            if getattr(c,'mirrored',False):
                cnt[x.mirrored_joint_index0]+=1
                if x.weight1>0: cnt[x.mirrored_joint_index1]+=1
            else:
                cnt[x.joint_index0]+=1
                if x.weight1>0: cnt[x.joint_index1]+=1
def rng(clip,j):
    t=clip.tracks.get(j)
    if not t: return ' -- '
    q0=t.rotations[0]
    a=max(2*math.degrees(math.acos(min(1,abs(sum(x*y for x,y in zip(q0,q)))))) for q in t.rotations)
    tr=np.array(t.translations); d=np.ptp(tr,axis=0).max()
    return f'{a:3.0f}'+(f'/{d:.2f}' if d>.005 else '')
names=['idl0','btl0','wlk0','run0','at00','at10','at20','ma00','ma10','dft0','dbi0']
print('j  par  corners  world(idl f0)            tail | '+' '.join(f'{n:>8}' for n in names))
for j in joints:
    g=gi[j.index].translation
    print(f'{j.index:2} {j.parent_index:3} {cnt[j.index]:5}  '+' '.join(f'{x:6.2f}' for x in g)+' | '+' '.join(f'{rng(clips[n],j.index):>8}' for n in names))
