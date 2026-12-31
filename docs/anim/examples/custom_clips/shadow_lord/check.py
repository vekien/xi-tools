"""Numbers for a clip against his own: floor, foot slide, sword clearance, joint speed. check.py [DAT clip]"""
from render import *
import jump, titan_run
from pose import Rig
r=Rig(); m=Model(r.data,r.secs); dat,jc,_=jump.clip(r)
CAPS=[(4,5),(5,8),(13,14),(14,17),(8,10),(17,19),(22,23),(23,69),(69,71),(52,53),(53,55),(29,30)]
g0=world(r.joints,r.clips['idl0'],0); p0,_=m.skin(g0)
def seg(p,a,b):
    d=b-a; u=np.clip((p-a)@d/(d@d),0,1); return np.linalg.norm(p-a-u[:,None]*d,axis=1)
T=lambda g:np.array([x.translation for x in g])
rad={}
for a,b in CAPS:
    s=(m.j0==a)&(m.w[:,0]>.6)&~m.wep
    rad[a,b]=np.percentile(seg(p0[s],T(g0)[a],T(g0)[b]),60) if s.any() else .2
wp=np.nonzero(m.wep)[0].reshape(-1,3)
def sword(p):
    t=p[wp]; w=np.array([(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(0,.5,.5),(.5,0,.5),(1/3,1/3,1/3)]); return np.einsum('kb,tbj->tkj',w,t).reshape(-1,3)
for n,c in list(r.clips.items())+[('jmp0',jc),('hrn0',titan_run.clip(titan_run.Titan())[1])]:
    if len(sys.argv)>1 and n not in sys.argv[1:]: continue
    if n not in('idl0','run0','at00','at10','at20','ma10','jmp0','hrn0'): continue
    N=X.animation_playback_frames(c); lo=[];sw=[];hit=[];sl=[];feet=[];q=[]
    for f in np.arange(0,N-1+1e-6,.5):
        g=world(r.joints,c,f); p,_=m.skin(g); P=T(g); S=sword(p); lo.append(p[~m.wep][:,1].max()); sw.append(S[:,1].max())
        d=[(seg(S,P[a],P[b]).min()-rad[a,b],(a,b)) for a,b in CAPS]; hit.append((*min(d),f))
        feet.append([P[10],P[19]]); q.append([x.rotation for x in g])
    q=np.array(q); w=2*np.degrees(np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(2)),0,1)))*2
    a=np.argmax(w.max(1)); feet=np.array(feet)
    print(f'{n}: body below floor {max(lo):.3f} @{np.argmax(lo)/2} | sword below {max(sw):.3f} @{np.argmax(sw)/2} | sword-body worst {min(hit)[0]:.2f} {min(hit)[1]} @{min(hit)[2]} | fastest bone {w.max():.0f} deg/tick bone {w[a].argmax()} @{a/2}')
    if n=='jmp0':
        for lab,A,B in(('before',0,jump.OFF),('after',jump.LAND,jump.END)):
            s=feet[A*2:B*2+1]; print('  ball of foot travel',lab,np.ptp(s,axis=0).max().round(4))
        print('  lowest by tick',{t:round(float(lo[t*2]),2) for t in (0,28,30,31,32,56,57,58,59)})
        print('  start/end vs idle deg',(2*np.degrees(np.arccos(np.clip(abs((q[[0,-1]]*np.array([x.rotation for x in g0])).sum(2)),0,1)))).max().round(3))
        print('  sword near body:',[(round(float(h[0]),2),h[1],float(h[2])) for h in hit if h[0]<.0][::3])
    if n=='hrn0':
        k_=titan_run
        for lab,k,o in(('right',0,0),('left',1,k_.STEP)):
            fr=[((o+getattr(k_,'LAND',0))*2+i)%(k_.T2*2) for i in range(int(k_.DOWN*2)+1)]; x=feet[fr,k]; v=-np.diff(x[:,0])*2
            print('  ',lab,'foot on ground: speed',v.min().round(3),'to',v.max().round(3),'per tick (floor moves',k_.SPEED,') height range',np.ptp(x[:,1]).round(3),'side',np.ptp(x[:,2]).round(3))
        print('  loop gap deg',np.degrees(2*np.arccos(np.clip(abs((q[0]*q[-1]).sum(1)),0,1))).max().round(3),'air ticks',sum(l<-.03 for l in lo)/2)
