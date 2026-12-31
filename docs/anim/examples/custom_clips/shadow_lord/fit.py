"""How the helper bones follow the main ones in his own clips: best fraction t of the driver's swing."""
from rig import *
data,secs,joints,clips=load()
Q=lambda q:X.quat_normalize(tuple(q))
def ang(q): return 2*math.degrees(math.acos(min(1,abs(q[3]))))
def frac(q,t): return X.quat_nlerp((0,0,0,1),q,t)
I=world(joints,clips['idl0'],0)
def D(g,j): return X.quat_mul(g[j].rotation,X.quat_conjugate(I[j].rotation))
for h,par,drv in ((11,4,5),(20,13,14),(47,27,29),(67,50,52),(26,23,27),(49,23,50),(25,23,27),(48,23,50),(46,29,30),(66,52,53),(70,69,69)):
    pts=[]
    for n in ('run0','wlk0','at00','at10','at20','ma10'):
        c=clips[n]
        for f in range(0,X.animation_playback_frames(c),3):
            g=world(joints,c,f); P=X.quat_conjugate(D(g,par))
            pts.append((X.quat_mul(P,D(g,h)),X.quat_mul(P,D(g,drv))))
    best=min((np.mean([ang(X.quat_mul(X.quat_conjugate(frac(d,t)),a)) for a,d in pts]),t) for t in np.linspace(0,1,21))
    print(f'bone {h} vs {drv} (under {par}): t={best[1]:.2f} mean err {best[0]:.1f} deg, driver mean {np.mean([ang(d) for _,d in pts]):.0f} deg')
