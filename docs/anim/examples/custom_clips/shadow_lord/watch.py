"""watch.py CLIP [yaw]: contact sheet of an existing clip -> out/watch_<clip>.png"""
from render import *
import time
out=Path(__file__).parent/'out'; out.mkdir(exist_ok=True)
data,secs,joints,clips=load(); m=Model(data,secs)
for a in sys.argv[1:]:
    n,_,yaw=a.partition(':'); yaw=float(yaw or -35); c=clips[n]; N=X.animation_playback_frames(c)
    t=time.time(); ims=[]
    for f in np.linspace(0,N-1,8):
        g=world(joints,c,f); p,_n=m.skin(g)
        ims.append(shot(m,g,yaw,size=(230,230),target=(0,-3.2,0),dist=17,label=f'{n} f{f:.0f} low {p[~m.wep][:,1].max():.2f} wep {p[m.wep][:,1].max():.2f}'))
    sheet(ims,4).save(out/f'watch_{n}.png'); print(n,N,round(time.time()-t,1),'s')
