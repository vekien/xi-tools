"""Pose controller for The Shadow Lord: named controls -> local bone tracks. The bone map is docs/anim/monster-rigs.md.

Rotations are degrees about his own axes, measured from the idle pose:
  z + leans forward / swings a hanging limb back     x + tilts to his right    y + turns to his right
Parents carry children (chest carries arms and head). Feet are IK targets in world space.
"""
from rig import *

R_LEG = dict(root=3, thigh=4, shin=5, foot=8, toe=10, cap=11, dead=7)
L_LEG = dict(root=12, thigh=13, shin=14, foot=17, toe=19, cap=20, dead=16)
FOLLOW = {25: (27, 1.0), 26: (27, .85), 47: (29, .75), 48: (50, 1.0), 49: (50, .9), 67: (52, .75)}
MASS = {2: 14, 22: 14, 23: 26, 70: 7, 4: 9, 13: 9, 5: 5, 14: 5, 8: 2, 17: 2, 29: 3, 52: 3, 30: 2, 53: 2, 44: 5, 56: 1}
UP = np.array([0, -1., 0])


def M(rx=0, ry=0, rz=0):
    v = np.radians([rx, ry, rz]); a = np.linalg.norm(v)
    if a < 1e-12: return np.eye(3)
    k = v / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def quat(m):
    t = np.trace(m)
    if t > 0:
        s = 2 * math.sqrt(1 + t); q = ((m[2, 1]-m[1, 2])/s, (m[0, 2]-m[2, 0])/s, (m[1, 0]-m[0, 1])/s, s/4)
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i+1) % 3, (i+2) % 3
        s = 2 * math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])); q = [0]*4
        q[i] = s/4; q[j] = (m[j, i]+m[i, j])/s; q[k] = (m[k, i]+m[i, k])/s; q[3] = (m[k, j]-m[j, k])/s
    return X.quat_normalize(tuple(float(x) for x in q))


def part(m, t):
    return qmat(X.quat_nlerp((0, 0, 0, 1), quat(m), t))


def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def curve(keys, t):
    """Monotone cubic through (time, value[, slope]) keys; flat at the ends and at turning points."""
    T = [k[0] for k in keys]; V = [np.atleast_1d(np.array(k[1], float)) for k in keys]
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    n = len(T); d = [(V[i+1]-V[i])/(T[i+1]-T[i]) for i in range(n-1)]
    def slope(i):
        if len(keys[i]) > 2: return np.atleast_1d(np.array(keys[i][2], float))
        if i in (0, n-1): return d[0]*0
        a, b = d[i-1], d[i]; h0, h1 = T[i]-T[i-1], T[i+1]-T[i]
        w1, w2 = 2*h1+h0, h1+2*h0
        with np.errstate(all='ignore'):
            return np.where(a*b > 0, (w1+w2)/(w1/a+w2/b), 0)
    i = max(k for k in range(n) if T[k] <= t); h = T[i+1]-T[i]; u = (t-T[i])/h
    return ((1+2*u)*(1-u)**2*V[i] + u*(1-u)**2*h*slope(i) + u*u*(3-2*u)*V[i+1] + u*u*(u-1)*h*slope(i+1))


def spline(keys, t, v0, v1):
    """Smooth-acceleration cubic through (time, value) keys, with given speeds at both ends."""
    T = np.array([k[0] for k in keys], float); V = np.array([k[1] for k in keys], float); h = np.diff(T); n = len(T)
    A = np.eye(n); B = np.zeros_like(V); B[0], B[-1] = v0, v1
    for i in range(1, n-1):
        A[i, i-1:i+2] = 1/h[i-1], 2/h[i-1]+2/h[i], 1/h[i]
        B[i] = 3*((V[i]-V[i-1])/h[i-1]**2+(V[i+1]-V[i])/h[i]**2)
    m = np.linalg.solve(A, B); i = int(np.clip(np.searchsorted(T, t, 'right')-1, 0, n-2)); u = (t-T[i])/h[i]
    return (1+2*u)*(1-u)**2*V[i]+u*(1-u)**2*h[i]*m[i]+u*u*(3-2*u)*V[i+1]+u*u*(u-1)*h[i]*m[i+1]


class Rig:
    def __init__(self, spec='ROM/7/80', hd=False):
        self.data, self.secs, self.joints, self.clips = load(spec, hd)
        self.local0 = X.pose_joints_at_playback_frame(self.joints, self.clips['idl0'], 0)
        g = X.compute_global_transforms(self.local0)
        self.P = np.array([x.translation for x in g]); self.R = np.array([qmat(x.rotation) for x in g])
        self.par = [j.parent_index for j in self.joints]
        self.off = np.array([self.R[p].T @ (self.P[i]-self.P[p]) if p >= 0 else self.P[i] for i, p in enumerate(self.par)])

    def leg(self, L, hip, ankle, dpole, info):
        P = self.P; a, b, c = L['thigh'], L['shin'], L['foot']
        l1, l2 = np.linalg.norm(P[b]-P[a]), np.linalg.norm(P[c]-P[b])
        line0 = P[c]-P[a]; line0 = line0/np.linalg.norm(line0)
        pole0 = P[b]-P[a]; pole0 = pole0-line0*(pole0 @ line0); pole0 /= np.linalg.norm(pole0)
        v = ankle-hip; dist = np.linalg.norm(v); info['stretch'] = max(info.get('stretch', 0), dist-(l1+l2))
        dist = min(dist, (l1+l2)*.99999); line = v/np.linalg.norm(v)
        pole = dpole @ pole0; pole = pole-line*(pole @ line); pole /= np.linalg.norm(pole)
        x = (l1*l1-l2*l2+dist*dist)/(2*dist); y = math.sqrt(max(0, l1*l1-x*x))
        knee = hip+line*x+pole*y; ank = hip+line*dist
        F = lambda d, h: np.stack([d, h, np.cross(d, h)], 1)
        h0, h = np.cross(line0, pole0), np.cross(line, pole)
        n = lambda q: q/np.linalg.norm(q)
        Dt = F(n(knee-hip), h) @ F(n(P[b]-P[a]), h0).T
        Ds = F(n(ank-knee), h) @ F(n(P[c]-P[b]), h0).T
        info.setdefault('knee', []).append(180-math.degrees(math.acos(np.clip(n(hip-knee) @ n(ank-knee), -1, 1))))
        return Dt, Ds, ank

    def swing(self, L, hip, th, kn, z):
        l1 = np.linalg.norm(self.P[L['shin']]-self.P[L['thigh']]); l2 = np.linalg.norm(self.P[L['foot']]-self.P[L['shin']])
        a, b = math.radians(th), math.radians(th-kn)
        return np.array([hip[0]+l1*math.sin(a)+l2*math.sin(b), hip[1]+l1*math.cos(a)+l2*math.cos(b), z])

    def angles(self, L, T):
        """The same two angles read back from a solved pose."""
        d = lambda i, j: math.degrees(math.atan2(T[j][0]-T[i][0], T[j][1]-T[i][1]))
        a = d(L['thigh'], L['shin']); return a, a-d(L['shin'], L['foot'])

    def pose(self, c, fingers=None):
        """c: dict of controls. Returns ({joint: local rotation matrix}, {joint: local position}, info)."""
        z3 = np.zeros(3); g = lambda k: np.asarray(c.get(k, z3), float); s = lambda k: float(np.asarray(c.get(k, 0)).ravel()[0])
        P, info = self.P, {}
        root = g('root'); Dp = M(*g('pelvis')); D = {}; pos = {}
        piv = P[2]
        place = lambda j: piv + root + Dp @ (P[j]-piv)
        D[2] = Dp
        for j in (2, 3, 12, 21): pos[j] = place(j)
        D[3] = D[12] = D[21] = np.eye(3)
        D[22] = M(*g('waist')); D[23] = D[22] @ M(*g('chest'))
        D[69] = D[23] @ M(*g('neck')); D[70] = D[69] @ M(*g('head'))
        for side, cl, up, fo, ha in (('r', 27, 29, 30, 33), ('l', 50, 52, 53, 56)):
            D[cl] = D[23] @ M(*g(side+'_clav')); D[up] = D[cl] @ M(*g(side+'_arm'))
            D[fo] = D[up] @ M(*g(side+'_fore')); D[ha] = D[fo] @ M(*g(side+'_hand'))
            if side+'_base' in c:       # start from an arm pose of his own instead of the idle one; same controls on top, in chest axes
                a = D[23]
                for ctl, j in (('_clav', cl), ('_arm', up), ('_fore', fo), ('_hand', ha)):
                    a = a @ M(*g(side+ctl)); D[j] = a @ c[side+'_base'][j]
        for h, (drv, t) in FOLLOW.items():
            p = self.par[h] if h not in (47, 67) else self.par[h]
            D[h] = D[p] @ part(D[p].T @ D[drv], t)
        for side, L in (('r', R_LEG), ('l', L_LEG)):
            roll = s(side+'_roll'); yaw = s(side+'_yaw')      # roll + lifts the heel, turning about the ball of the foot
            fwd = P[L['toe']]-P[L['foot']]; ya = math.degrees(math.atan2(fwd[2], fwd[0]))
            ax = np.array([-math.sin(math.radians(ya)), 0, math.cos(math.radians(ya))])*roll
            Df = M(0, yaw, 0) @ M(*ax)
            ball = P[L['toe']] + g(side+'_foot')
            ank = ball + Df @ (P[L['foot']]-P[L['toe']])
            if side+'_swing' in c:     # free leg by angles: thigh forward, knee bend (degrees)
                ank = self.swing(L, place(L['thigh']), *g(side+'_swing')[:2], ank[2])      # sideways from the planted formula, so nothing jumps at touchdown
            Dt, Ds, got = self.leg(L, place(L['thigh']), ank, M(0, s(side+'_knee')+yaw, 0), info)
            D[L['thigh']], D[L['shin']], D[L['foot']] = Dt, Ds, Df
            D[L['dead']] = Ds; D[L['cap']] = Dt @ part(Dt.T @ Ds, .4)
            flat = s(side+'_flat') if side+'_flat' in c else 1.0
            D[L['toe']] = M(0, yaw, 0) @ M(*(ax*(1-flat)))
        # world -> local
        W, T = {}, {}; rot, tra = {}, {}
        for j, p in enumerate(self.par):
            if p < 0: W[j], T[j] = self.R[j], P[j].copy(); continue
            if j in D: W[j] = D[j] @ self.R[j]
            else:
                l = qmat(self.local0[j].rotation)
                if fingers and j in fingers: l = fingers[j]
                W[j] = W[p] @ l
            T[j] = pos[j] if j in pos else T[p] + W[p] @ self.off[j]
            rot[j] = W[p].T @ W[j]; tra[j] = W[p].T @ (T[j]-T[p])
        info['T'], info['W'] = T, W
        info['com'] = sum(m*(T[j]+.4*(T[KID[j]]-T[j]) if j in KID else T[j]) for j, m in MASS.items())/sum(MASS.values())
        return rot, tra, info

    def bulge(self, fore, j):
        f, h = (53, 55) if j == 66 else (30, 32)
        a, b = self.off[f], fore @ self.off[h]
        e = math.degrees(math.acos(np.clip(a @ b/np.linalg.norm(a)/np.linalg.norm(b), -1, 1)))
        return (.942+.002*e, 1., .907+.0032*e)

    def arm(self, name, t, side='r'):
        """Arm pose from one of his own clips, relative to the chest, for the r_base / l_base control."""
        g = world(self.joints, self.clips[name], t); d = lambda j: qmat(g[j].rotation) @ self.R[j].T
        return {j: d(23).T @ d(j) for j in ((27, 29, 30, 33) if side == 'r' else (50, 52, 53, 56))}

    def fingers(self, name, f, amount=1.0):
        """Left/right finger locals taken from one of his own clips, blended from the idle hand."""
        l = X.pose_joints_at_playback_frame(self.joints, self.clips[name], f)
        return {j: qmat(X.quat_nlerp(self.local0[j].rotation, l[j].rotation, amount)) for j in range(58, 66)}

    def entries(self, frames):
        """frames: [(rot, tra)] -> rows for the 0x2B encoder, same joint list as idl0."""
        out = []; one = (1., 1., 1.)
        for j in sorted(set(self.clips['idl0'].tracks) | {10, 19}):      # + toes, which his idle leaves alone
            b = self.joints[j]; q, t, last = [], [], None
            for rot, tra in frames:
                d = X.quat_normalize(X.quat_mul(quat(rot[j]), X.quat_conjugate(X.quat_normalize(b.rotation)))) if j in rot else self.clips['idl0'].tracks[j].rotations[0]
                if last and sum(x*y for x, y in zip(d, last)) < 0: d = tuple(-x for x in d)
                last = d; q.append(d); t.append(tuple(float(x) for x in tra[j]-np.array(b.translation)) if j in tra else self.clips['idl0'].tracks[j].translations[0])
            sc = [one]*len(frames)
            if j in (46, 66):       # biceps bulge with the elbow: this line fits all his clips exactly
                sc = [self.bulge(rot[53 if j == 66 else 30], j) for rot, _ in frames]
            out.append((j, q, t, sc))
        return out


KID = {4: 5, 13: 14, 5: 8, 14: 17, 29: 30, 52: 53, 30: 33, 53: 56, 22: 23}


def inject(data, secs, name, entries, nframes, kdur):
    """Whole DAT with one more (or replaced) 0x2B clip. Bones without a track get the 'no data' entry his own clips use."""
    import struct
    from xi.entity.anim import xi_import as I
    sec = next(s for s in secs if s.type_code == 0x2B and s.name.startswith('idl'))
    stock = {struct.unpack_from('<i', data, sec.start+26+84*i)[0]: data[sec.start+26+84*i:sec.start+26+84*(i+1)] for i in range(76)}
    have = {e[0] for e in entries}; hold = [(0, 0, 0, 1)]*nframes, [(0, 0, 0)]*nframes, [(1, 1, 1)]*nframes
    rows = sorted(list(entries)+[(j, *hold) for j in range(76) if j not in have], key=lambda e: e[0])
    blk = bytearray(I._encode_animation_section(name, I.parse_animation_template(data, sec).unk0, nframes, kdur, rows))
    for i in range(76):
        if i not in have: blk[26+84*i:26+84*(i+1)] = stock[i]
    return I.rebuild_dat_multi(data, secs, {name: bytes(blk)})
