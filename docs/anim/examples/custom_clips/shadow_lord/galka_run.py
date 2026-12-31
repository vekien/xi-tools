"""The Shadow Lord running with the game's own Galka run (ROM/3/3 run0 + run1), carried over bone by bone.
galka_run.py [sheet|gif|write]

Every invented run looked wrong in a new way, so this one starts from a real one. Both rigs stand facing +X with Y down, so a
bone's turn away from its standing pose carries over as is; limbs are first lined up so both start from the same direction.
His legs are 3.05 times as long with the same thigh to shin ratio, so hip and foot paths carry over at that scale."""
import copy
from pose import *

LEN = 36                               # ticks for two steps (28 on the Galka; a bigger body swings slower)
SCALE, SRC = 3.05, 28
STEP, T2, SPEED, LAND, DOWN = LEN//2, LEN, .32, LEN-2, 6      # for check.py: a foot lands at LAND and stays down DOWN ticks
HIP = .06                              # hips lowered this much, so his knees bend like the Galka's
OUT, FREE, BLADE = 13, .45, (0, 10, -14)      # arms out (degrees), how much the blade follows the forearm, how it is held
SPREAD = 1.15                          # feet and arms a touch wider: his hips and chest are broader for his legs
MAP = {2: 2, 22: 37, 23: 38, 69: 39, 70: 40, 27: 49, 29: 51, 30: 52, 33: 53, 50: 62, 52: 64, 53: 65, 56: 66, 8: 9, 10: 10, 17: 16, 19: 17}
LINE = {29: (30, 51, 52), 30: (33, 52, 53), 52: (53, 64, 65), 53: (56, 65, 66)}      # his bone: (his next, source bone, source next)
LEGS = {'r': (R_LEG, 6, 7, 9, 10), 'l': (L_LEG, 13, 14, 16, 17)}
n = lambda v: v/np.linalg.norm(v)


def turn(a, b):
    """Shortest rotation taking direction a to b."""
    a, b = n(a), n(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3)+K+K @ K/(1+c)


def mix(R, k):
    """Part of a rotation."""
    return part(R, k)


class Source:
    """The Galka clip as smooth periodic curves: his keys are 2 ticks apart, so play them through their first few harmonics."""
    def __init__(self, keep=5):
        _, _, self.j, c = load('ROM/3/3')
        both = lambda a, b: (lambda m: (object.__setattr__(m, 'tracks', {**c[a].tracks, **c[b].tracks}), m)[1])(copy.copy(c[a]))
        run, idl = both('run0', 'run1'), both('idl0', 'idl1')
        g = world(self.j, idl, 0); self.T0 = np.array([x.translation for x in g]); self.R0 = np.array([qmat(x.rotation) for x in g])
        G = [world(self.j, run, t) for t in range(0, SRC, 2)]
        q = np.array([[x.rotation for x in g] for g in G], float)
        for t in range(1, len(q)): q[t] *= np.where((q[t]*q[t-1]).sum(-1, keepdims=True) < 0, -1, 1)
        self.flip = np.where((q[0]*q[-1]).sum(-1) < 0)[0]
        self.keep = keep; self.q = np.fft.rfft(q, axis=0)/len(q); self.p = np.fft.rfft(np.array([[x.translation for x in g] for g in G], float), axis=0)/len(q)

    def at(self, u):
        """u: 0..1 through the loop -> positions, rotations."""
        k = np.arange(self.keep+1); e = np.exp(2j*np.pi*k*u)*np.where(k == 0, 1, 2)*np.where(k == self.keep, .5, 1)
        f = lambda F: np.tensordot(e, F[:self.keep+1], 1).real
        return f(self.p), np.array([qmat(tuple(x/np.linalg.norm(x))) for x in f(self.q)])


class Runner(Rig):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.src = Source(); s, P = self.src, self.P
        self.A = {j: np.eye(3) for j in MAP}
        for j, (nx, a, b) in LINE.items(): self.A[j] = turn(P[nx]-P[j], s.T0[b]-s.T0[a])
        self.A[33], self.A[56] = self.A[30], self.A[53]
        flat = lambda v: np.array([v[0], 0, v[2]])
        for side, (L, *_, fo, to) in LEGS.items(): self.A[L['foot']] = self.A[L['toe']] = turn(flat(P[L['toe']]-P[L['foot']]), flat(s.T0[to]-s.T0[fo]))

    def frame(self, u, fist=None):
        P, s = self.P, self.src; T, R = s.at(u % 1); D = {j: R[k] @ s.R0[k].T @ self.A[j] for j, k in MAP.items()}
        self.style(D, u % 1)
        root = (T[2]-s.T0[2])*SCALE+[0, HIP, 0]+self.extra(u % 1); pos = {j: P[2]+root+D[2] @ (P[j]-P[2]) for j in (2, 3, 12, 21)}; info = {}
        D[3] = D[12] = D[21] = np.eye(3)
        for h, (drv, t) in FOLLOW.items(): D[h] = D[self.par[h]] @ part(D[self.par[h]].T @ D[drv], t)
        for side, (L, th, sh, fo, to) in LEGS.items():
            hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2])
            ball = np.array([T[to][0]*SCALE+P[2][0], P[L['toe']][1]+(T[to][1]-s.floor(to))*SCALE, T[to][2]*SCALE*SPREAD]); ball[1] = min(ball[1], P[L['toe']][1])
            ank = ball+D[L['foot']] @ (P[L['foot']]-P[L['toe']])
            d1, line = n(T[sh]-T[th]), n(ank-hip); want = n(d1-line*(d1 @ line)+.15*(R[th] @ s.R0[th].T @ np.array([1., 0, 0])))
            l0 = n(P[L['foot']]-P[L['thigh']]); p0 = P[L['shin']]-P[L['thigh']]; p0 = n(p0-l0*(p0 @ l0))
            Dt, Ds, got = self.leg(L, hip, ank, turn(p0, want), info)
            D[L['thigh']], D[L['shin']], D[L['dead']], D[L['cap']] = Dt, Ds, Ds, Dt @ part(Dt.T @ Ds, .4)
        return self.solve(D, pos, fist, info)

    def extra(self, u):
        return np.zeros(3)

    def style(self, D, u):
        """What the Galka doesn't have: spiked shoulders (arms held wider) and a huge blade (kept low at his side)."""
        for j, x, y in ((29, -OUT, 0), (30, -OUT, 14), (52, OUT, 0), (53, OUT, -6), (56, OUT, -6)): D[j] = D[23] @ M(0, y, 0) @ M(x, 0, 0) @ D[23].T @ D[j]
        if not hasattr(self, 'mid'):
            self.mid = np.eye(3); F = []         # middle of the forearm's swing
            for x in np.linspace(0, 1, 16, endpoint=False):
                E = {j: self.src.at(x)[1][k] @ self.src.R0[k].T @ self.A[j] for j, k in ((23, 38), (30, 52))}; F.append(quat(E[23] @ M(0, 14, 0) @ M(-OUT, 0, 0) @ E[23].T @ E[30]))
            F = np.array(F); F *= np.sign(F @ F[0])[:, None]; f = F.mean(0); self.mid = qmat(tuple(f/np.linalg.norm(f)))
        D[33] = part(D[30] @ self.mid.T, FREE) @ M(*BLADE)

    def solve(self, D, pos, fist, info):
        W, T, rot, tra = {}, {}, {}, {}
        for j, p in enumerate(self.par):
            if p < 0: W[j], T[j] = self.R[j], self.P[j].copy(); continue
            W[j] = D[j] @ self.R[j] if j in D else W[p] @ (fist[j] if fist and j in fist else qmat(self.local0[j].rotation))
            T[j] = pos[j] if j in pos else T[p]+W[p] @ self.off[j]
            rot[j] = W[p].T @ W[j]; tra[j] = W[p].T @ (T[j]-T[p])
        info['T'], info['W'] = T, W
        return rot, tra, info


def _floor(self, to, memo={}):
    if to not in memo: memo[to] = max(self.at(u)[0][to][1] for u in np.linspace(0, 1, 57))
    return memo[to]
Source.floor = _floor


def frames(r):
    return [r.frame(t/LEN, r.fingers('ma10', 36, .85)) for t in range(LEN+1)]


def clip(r, name='hrn0', data=None):
    data = r.data if data is None else data; fr = [f[:2] for f in frames(r)]
    data = inject(data, X.parse_sections(data), name, r.entries(fr), len(fr), 1.0)
    return data, X.parse_animation(data, next(s for s in X.parse_sections(data) if s.type_code == 0x2B and s.name.startswith(name)))


def gif_frame(t, cache={}):
    from render import Model, shot, sheet
    if not cache:
        h = Runner(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h)[1])
    g = world(cache['r'].joints, cache['c'], t)
    return sheet([shot(cache['m'], g, y, size=(420, 400), target=(.4, -2.9, 0), dist=16, pitch=2, scroll=t*SPEED) for y in (-28, -90)], 2)


if __name__ == '__main__' and sys.argv[1:] == ['write']:       # the motions to keep, in one DAT
    import jump
    for hd in (False, True):
        q = Runner(hd=hd); d = clip(q, data=jump.clip(q)[0])[0]
        f = Path('out')/('shadow_lord_custom_HD.DAT' if hd else 'shadow_lord_custom.DAT'); f.write_bytes(d)
        print(f, len(d), 'everything else unchanged:', [(s.name, q.data[s.start:s.start+s.size]) for s in q.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in ('jmp', 'hrn')])
elif __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from render import sheet
    from multiprocessing import Pool
    with Pool(3) as pool: ims = pool.map(gif_frame, range(LEN), chunksize=4)
    pal = sheet([ims[0], ims[12], ims[24]], 3).quantize(192); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/shadow_lord_run_galka.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*LEN)[:LEN], loop=0)
    sheet([ims[int(i*LEN/12)] for i in range(12)], 3).resize((1680, 1066)).save('out/_chk.png')
elif __name__ == '__main__':
    from render import *
    r = Runner(); fr = frames(r); _, c = clip(r); m = Model(r.data, r.secs); ims = []
    print('stretch', max(f[2]['stretch'] for f in fr), 'knee', min(min(f[2]['knee']) for f in fr), max(max(f[2]['knee']) for f in fr))
    T = np.array([[f[2]['T'][j] for j in (10, 19)] for f in fr]); on = [t for t in range(LEN) if T[t, 0, 1] > r.P[10][1]-.03]
    print('right foot down at', on, 'speed', (-np.diff(T[:, 0, 0])).round(2).tolist())
    for y in (-90, -20):
        for k in range(8):
            t = LEN*k/8; g = world(r.joints, c, t); p, _ = m.skin(g)
            ims.append(shot(m, g, y, size=(300, 300), target=(.5, -3.0, 0), dist=16, pitch=2, label=f't{t:.0f} body {-p[~m.wep][:,1].max():.2f} sword {-p[m.wep][:,1].max():.2f}'))
    sheet(ims, 8).save('out/galka_sheet.png')
