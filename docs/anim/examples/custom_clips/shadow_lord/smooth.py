"""Finds flicks: how sharply each bone's turning speed and position speed change from one tick to the next, against his own clips. smooth.py [clip…]"""
import titan_run, jump
from pose import *

def measure(r, c, loop=True):
    N = X.animation_playback_frames(c)-1; G = [world(r.joints, c, t) for t in range(int(N)+1)]
    P = np.array([[x.translation for x in g] for g in G], float); W = np.array([[qmat(x.rotation) for x in g] for g in G])
    par = [j.parent_index if 0 <= j.parent_index != j.index else None for j in r.joints]
    L = np.stack([W[:, i] if p is None else np.einsum('tba,tbc->tac', W[:, p], W[:, i]) for i, p in enumerate(par)], 1)
    def vec(R):           # turning speed as a vector, degrees per tick, in the bone's parent axes
        D = np.einsum('tjab,tjcb->tjac', R[1:], R[:-1]); a = np.arccos(np.clip((np.trace(D, axis1=2, axis2=3)-1)/2, -1, 1))
        v = np.stack([D[..., 2, 1]-D[..., 1, 2], D[..., 0, 2]-D[..., 2, 0], D[..., 1, 0]-D[..., 0, 1]], -1)/2
        return np.degrees(v*np.where(a > 1e-6, a/np.maximum(np.sin(a), 1e-9), 1)[..., None])
    acc = lambda v: np.linalg.norm((np.roll(v, -1, 0)-v) if loop else np.diff(v, axis=0), axis=-1)       # entry t: change across tick t+1
    return acc(vec(L)), acc(vec(W)), acc(np.diff(P, axis=0))

if __name__ == '__main__':
    r = Rig(); C = dict(r.clips); C['hrn0'] = titan_run.clip(titan_run.Titan())[1]; C['jmp0'] = jump.clip(r)[1]
    for n in sys.argv[1:] or ['run0', 'wlk0', 'at00', 'at10', 'hrn0']:
        l, w, p = measure(r, C[n], n[:3] in ('run', 'wlk', 'hrn')); print(n, 'worst local', l.max().round(1), 'worst position', p.max().round(3))
        for j in np.argsort(-l.max(0))[:12]:
            t = np.argsort(-l[:, j])[:3]; print('   bone', j, 'turn jolt', [(int(k+1) % len(l), l[k, j].round(1)) for k in t], 'position jolt', p[:, j].max().round(3), '@', int(p[:, j].argmax()+1))
