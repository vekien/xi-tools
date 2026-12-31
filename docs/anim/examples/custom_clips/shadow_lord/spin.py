"""A heavy spin attack (clip spn0): a quick dip and coil straight into the turn, then once round on the ball of his left foot like a hammer thrower, the sword
sweeping a flat circle at arm's length, and drops into a deep wide stance; the blade carries on up and over and is flicked down to his right like a samurai's, a beat, then idle.
spin.py [sheet|check|gif|write]
Angles go to his left (the way he spins), 0 = straight ahead. The hips lead (PSI), then the chest (TW), then the arm and the blade (ARM).
The left foot never leaves its place; the right foot pushes off, steps once on the far side and lands wide (ORBIT)."""
import leap
from leap import *

PUSH, HALF, GO, WIDE, HOME, SET, END = 13, 23, 27, 36, 47, 58, 92      # right foot: leaves, down behind, leaves, down wide, leaves, home as the flick snaps; idle
PSI = [(0, 0), (4, -11), (7, -17), (10, -3), (13, 34), (23, 172), (27, 238), (35, 368), (41, 392), (49, 377), (57, 361), (66, 360), (END, 360)]
TW = [(0, 0), (4, -22), (9, -46), (15, -26), (23, 0), (29, 4), (36, 20), (43, 38), (49, 27), (53, 14), (57, -14), (61, -26), (69, -22), (80, -8), (90, 0), (END, 0)]
DOWN = [(0, 0), (4, .40), (8, .88), (12, .96), (18, .86), (25, 1.0), (31, .95), (38, 1.32), (43, 1.46), (48, 1.15), (53, .62), (58, .66), (62, .60), (70, .44), (80, .16), (90, .01), (END, 0)]
SIDE = [(0, .42), (5, .58), (9, .60), (13, .34), (17, .2), (21, .2), (25, .36), (31, .2), (37, .38), (43, .56), (48, .36), (54, .24), (60, .40), (68, .44), (END, .42)]      # weight: 0 left foot, 1 right foot
ORBIT = [(0, -120.6, 1.71), (PUSH, -120.6, 1.71), (HALF, 75, 1.9), (GO, 75, 1.9), (WIDE, 231, 2.3), (HOME, 231, 2.3), (SET, 239.4, 1.71)]      # right foot round the left
YAW_R = [(0, 0), (7, 0), (PUSH, 16), (HALF, 185), (GO, 215), (WIDE, 338), (HOME, 338), (SET, 360)]
YAW_L = [(0, 0), (7, 0), (11, 12), (HALF, 185), (GO, 235), (WIDE, 352), (42, 360)]
ROLL_R = [(0, 0), (5, 0), (PUSH, 48), (19, 20), (HALF, -4), (25, 8), (GO, 45), (32, 16), (WIDE, -10), (WIDE+3, 0), (HOME-5, 0), (HOME, 26), (SET, 0)]
ROLL_L = [(4, 0), (11, 22), (HALF, 14), (GO, 26), (35, 10), (39, 0)]
# tick, hand (from the chest's direction, how far below the shoulder, reach), blade (from the chest's direction, up), edge turned down
ARM = [(4, -78, 1.45, .92, -56, -20, 58), (8, -100, 1.02, .97, -86, -6, 14), (11, -104, .82, .97, -88, 1, 0), (15, -84, .55, .97, -66, 4, 0), (21, -62, .35, .97, -36, 2, 0), (29, -46, .35, .97, -20, 0, 0),
       (36, -26, .5, .96, 0, -2, 0), (42, 0, .70, .97, 30, -3, 4), (47, 6, .05, .90, 28, 24, 40), (52, -20, -.95, .84, 4, 62, 80), (55.5, -42, .05, .95, -30, 34, 100), (58.5, -66, 1.30, .97, -78, -15, 110),
       (61, -74, 1.44, .96, -106, -21, 108), (69, -72, 1.46, .95, -99, -19, 100), (79, -66, 1.55, .95, -56, -19, 86), (90, -62, 1.6, .95, -10, -20, 78)]
ACT = [  # as in leap.py, but turning with his hips
    (4, (9, 7, 5), 4, (0, 0, -2), (0, 0, 0), 0, (0, 0, 0), (0, 0, 5), (18, 0, -30), -28, 0),
    (9, (17, 13, 8), 6, (0, 0, -6), (0, 0, 0), 0, (0, 0, 0), (0, 0, 9), (26, 0, -48), -38, 0),
    (17, (13, 9, 5), -5, (0, 0, 0), (0, 0, 0), 0, (0, 0, 0), (4, 0, 0), (56, 0, -8), -24, 0),
    (27, (12, 8, 4), -7, (0, 0, 3), (0, 0, 0), 0, (0, 0, 0), (5, 0, -4), (68, 0, 10), -20, 4),
    (36, (17, 13, 9), -3, (0, 0, 6), (0, 0, 0), 0, (0, 0, 0), (4, 0, -6), (64, 0, 22), -16, 8),
    (43, (23, 18, 13), 5, (0, 0, 8), (0, 0, 0), 0, (0, 0, 0), (2, 0, -6), (52, 0, 34), -14, 8),
    (52, (5, 0, -5), -3, (-6, 0, -4), (0, 0, 0), 0, (0, 0, 0), (2, 0, 0), (34, 0, 4), -34, 0),
    (58, (11, 10, 6), 5, (2, 0, 2), (0, 0, 0), 0, (0, 0, 0), (0, 0, 2), (24, 0, -6), -46, 0),
    (62, (12, 11, 7), 6, (2, 0, 0), (0, 0, 0), 0, (0, 0, 0), (0, 0, 2), (22, 0, -8), -46, 0),
    (70, (8, 7, 4), 4, (0, 0, 0), (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), (19, 0, -6), -40, 0),
    (81, (3, 3, 1), 1, (0, 0, 0), (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), (8, 0, -2), -16, 0),
    (END, (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), (0, 0, 0), 0, 0)]

num = lambda keys, t: float(spline([(k[0], np.array([float(k[1])])) for k in keys], t, np.zeros(1), np.zeros(1))[0])      # flowing
mono = lambda keys, t, i=1: float(curve([(k[0], k[i]) for k in keys], t)[0])                                               # stops where it stops
flat = lambda a: np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
left = lambda a: M(0, -a, 0)


def about(axis, a):
    x, y, z = n(axis); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); a = math.radians(a); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K @ K


def twist(R, axis):
    """How far a rotation turns about one axis, in degrees."""
    q = quat(R); a = math.degrees(2*math.atan2(float(np.dot(q[:3], n(axis))), q[3])); return (a+180) % 360-180


def frame3(a, b): a = n(a); b = n(b-a*(b @ a)); return np.stack([a, b, np.cross(a, b)], 1)


def build(r):
    P = r.P; fist, hand = r.fingers('ma10', 36, .85), lambda k: r.fingers('1tl0', 0, k); L0 = P[19]; e0 = P[2]-L0-.42*(P[10]-L0); e0[1] = 0
    rel = lambda D: {**{j: D[j] for j in UPPER}, **{j: D[23].T @ D[j] for j in ON_CHEST}}
    rest = {j: np.eye(3) for j in BODY}
    def keyed(k): return rel(turns(r, r.pose({c: np.array(v, float) for c, v in ctl(k[1], -num(TW, k[0]), *k[2:]).items()})))
    up = Curves([(0, rel(rest))]+[(k[0], keyed(k)) for k in ACT], joints=UPPER+ON_CHEST)
    def foot(L, ball, roll, yaw, D, root, knee):
        fwd = P[L['toe']]-P[L['foot']]; ya = math.atan2(fwd[2], fwd[0]); ax = np.array([-math.sin(ya), 0, math.cos(ya)])*roll; Df = left(yaw) @ M(*ax); inf = {}
        hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2]); back = left(yaw) @ (P[L['foot']]-P[L['toe']]-n(np.array([fwd[0], 0, fwd[2]]))*.22); back[1] = 0
        heel = back-left(yaw) @ M(*ax) @ left(yaw).T @ back if roll < 0 else np.zeros(3)
        Dt, Ds, _ = r.leg(L, hip, ball+heel+Df @ (P[L['foot']]-P[L['toe']]), left(knee), inf)
        return {L['thigh']: Dt, L['shin']: Ds, L['foot']: Df, L['toe']: left(yaw) if roll >= 0 else Df}, inf['stretch']
    arm = lambda t: spline([(k[0], np.array(k[1:], float)*[1, 60, 60, 1, 1, 1]) for k in ARM], t, np.zeros(6), np.zeros(6))/[1, 60, 60, 1, 1, 1]
    fr = []
    for t in range(END+1):
        psi, deep = num(PSI, t), num(DOWN, t); D = up.at(t); D = {**{j: left(psi) @ D[j] for j in UPPER}, **{j: left(psi) @ D[23] @ D[j] for j in ON_CHEST}}
        ball = L0+flat(mono(ORBIT, t))*mono(ORBIT, t, 2); ball[1] = P[10][1]
        for a, b, h in ((PUSH, HALF, .42), (GO, WIDE, .42), (HOME, SET, .16)):
            if a < t < b: ball[1] -= h*math.sin(math.pi*((t-a)/(b-a)))**2
        g = ball.copy(); g[1] = L0[1]; root = L0+num(SIDE, t)*(g-L0)+left(psi) @ e0-P[2]; root[1] = deep
        kn = min(deep/1.1, 1)*12
        a, s1 = foot(R_LEG, ball, mono(ROLL_R, t), mono(YAW_R, t), D, root, .5*mono(YAW_R, t)+.5*psi-kn); b, s2 = foot(L_LEG, L0, mono(ROLL_L, t), mono(YAW_L, t), D, root, .5*mono(YAW_L, t)+.5*psi+kn)
        D.update(a); D.update(b)
        k = float(curve([(0, 0), (6, 1), (74, 1), (90, 0)], t)[0]); grip = {j: qmat(X.quat_nlerp(quat(r_), quat(fist[j]), k)) for j, r_ in ((j, qmat(r.local0[j].rotation)) for j in fist)}
        f = body(r, D, root, grip); w = float(curve([(0, 0), (7, 1), (72, 1), (90, 0)], t)[0]); inf = {}
        if w > 0:
            T = f[2]['T']; q = arm(min(max(t, ARM[0][0]), ARM[-1][0])); face = psi+num(TW, t); len_ = q[2]*np.linalg.norm(P[33]-P[30])+q[2]*np.linalg.norm(P[30]-P[29])
            wrist = T[29]+flat(face+q[0])*math.sqrt(max(len_**2-q[1]**2, .01))+[0, q[1], 0]
            az, el, tip = face+q[3], math.radians(q[4]), math.radians(q[5]); blade = flat(az)*math.cos(el)-[0, math.sin(el), 0]
            W = frame3(blade, flat(az+90)*math.cos(tip)+[0, math.sin(tip), 0]) @ frame3(HILT, EDGE).T; E = {33: W @ r.R[33].T}
            l0 = n(P[33]-P[29]); p0 = P[30]-P[29]; p0 = p0-l0*(p0 @ l0); ln_ = n(wrist-T[29]); want = flat(face-90)*.35+[0, .8, 0]; want = want-ln_*(want @ ln_)
            E[29], E[30], _ = r.leg(R_ARM, T[29], wrist, turn(p0, want), {}); ax = P[33]-P[30]; tw = twist(E[30].T @ E[33], ax); E[30] = E[30] @ about(ax, tw*.5)
            inf = dict(twist=tw, bend=math.degrees(math.acos(np.clip((np.trace(E[30].T @ E[33])-1)/2, -1, 1))), az=az, w=w)
            for j in E: D[j] = qmat(X.quat_nlerp(quat(D[j]), quat(E[j]), w))
            f = body(r, D, root, grip)
        f[2].update(stretch=max(s1, s2), arm=inf, ball=ball, psi=psi); fr.append(f)
    return fr


FAST = 83                              # length it is played at


def clip(r, name='spn0', data=None, fast=False):
    data = r.data if data is None else data; fr = build(r)
    if fast: fr = faster(fr, FAST)
    data = inject(data, X.parse_sections(data), name, r.entries([f[:2] for f in fr]), len(fr), 1.0)
    return data, X.parse_animation(data, next(s for s in X.parse_sections(data) if s.type_code == 0x2B and s.name.startswith(name))), fr


if __name__ == '__main__' and sys.argv[1:2] in ([], ['sheet']):
    from render import *
    r = Leap(); _, c, fr = clip(r); m = Model(r.data, r.secs); ims = []; ts = list(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else [0, 3, 6, 9, 12, 16, 20, 25, 30, 36, 42, 46, 49, 52, 54, 56, 58, 61, 70, 82]
    for y in (-90, -30):
        for t in ts: ims.append(shot(m, world(r.joints, c, t), y, size=(250, 230), target=(.2, -2.6, 0), dist=19, pitch=14, label=f't{t}'))
    k = (len(ts)+1)//2; sheet(ims[:k]+ims[len(ts):len(ts)+k]+ims[k:len(ts)]+ims[len(ts)+k:], k).save('out/_c.png')
if __name__ == '__main__' and sys.argv[1:] == ['check']:
    import render, smooth
    r = Leap(); _, c, fr = clip(r); m = render.Model(r.data, r.secs); arms = np.isin(m.j0, list(range(27, 48))); lo = []; sw = []; near = []; F = []; tip = []
    for t in range(END+1):
        g = world(r.joints, c, t); p, _ = m.skin(g); w, b = p[m.wep], p[~m.wep & ~arms]; lo.append(float(b[:, 1].max())); sw.append(float(w[:, 1].max())); F.append([g[10].translation, g[19].translation])
        d = np.linalg.norm(w[::3, None]-b[None, ::2], axis=2); near.append(float(d.min())); o = np.array(g[33].translation); q = w[np.linalg.norm(w-o, axis=1).argmax()]; tip.append((round(-float(q[1]), 1), round(-float(o[1]), 1)))
    F = np.array(F); print('body below .06', [(t, round(x, 2)) for t, x in enumerate(lo) if x > .06], 'sword lowest', round(max(sw), 2), sw.index(max(sw))); print('sword near body', [(t, round(x, 2)) for t, x in enumerate(near) if x < .25])
    for j, a, b, l in ((0, 0, PUSH, 'right, start'), (0, SET, END, 'right, end'), (0, HALF, GO, 'right, half way'), (0, WIDE, HOME, 'right, wide'), (1, 0, END, 'left, all')): print('  slip', l, np.ptp(F[a:b+1, j], axis=0).round(3))
    print('leg stretch', [(t, round(float(f[2]['stretch']), 2)) for t, f in enumerate(fr) if f[2]['stretch'] > .01])
    print('hips', [round(f[2]['psi']) for f in fr[::3]]); print('blade', [round(f[2]['arm']['az']) if f[2]['arm'] else None for f in fr[::3]]); print('tip/hand height', tip[::3])
    print('wrist twist/bend', [(t, round(f[2]['arm']['twist']), round(f[2]['arm']['bend'])) for t, f in enumerate(fr) if f[2]['arm'] and t % 4 == 0])
    ang = lambda a, b: max(2*math.degrees(math.acos(min(1, abs(sum(x*y for x, y in zip(p.rotation, q.rotation)))))) for p, q in zip(a, b)); i = world(r.joints, r.clips['idl0'], 0); print('start/end vs idle', ang(world(r.joints, c, 0), i), ang(world(r.joints, c, END), i))
    l, w, p = smooth.measure(r, c, False)
    for k in np.argsort(-l.max(1))[:10]: print('  jolt', l[k].max().round(1), 'tick', k+1, 'bone', int(l[k].argmax()))


def gif_frame(t, cache={}):
    from render import shot, sheet
    if not cache:
        h = Leap(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h, fast=True)[1])
    g = world(cache['r'].joints, cache['c'], t); return sheet([shot(cache['m'], g, y, size=(430, 330), target=(.2, -2.5, 0), dist=19.5, pitch=16, label=None) for y in (-30, -90)], 2)


if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from render import sheet
    from multiprocessing import Pool
    with Pool(4) as pool: ims = pool.map(gif_frame, range(FAST+1), chunksize=6)
    ims += [ims[-1]]*12; pal = sheet([ims[0], ims[36], ims[60]], 3).quantize(224, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/shadow_lord_spin_flick.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*80)[:len(q)], loop=0)
if __name__ == '__main__' and sys.argv[1:] == ['write']:       # every motion to keep, in one DAT
    for hd in (False, True):
        q = Leap(hd=hd); d = jump.clip(q)[0]; d = G.clip(Titan(hd=hd), 'hrn0', d)[0]; d = leap.clip(q, data=d, fast=True)[0]; d = clip(q, data=d, fast=True)[0]
        f = Path('out')/('shadow_lord_custom_HD.DAT' if hd else 'shadow_lord_custom.DAT'); f.write_bytes(d)
        print(f, len(d), 'everything else unchanged:', [(s.name, q.data[s.start:s.start+s.size]) for s in q.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in ('jmp', 'hrn', 'lep', 'spn')])
