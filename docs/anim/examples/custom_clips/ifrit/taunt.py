"""Ifrit's taunt (clip tnt0). He hovers, so there are no feet to plant: he hunches, throws his arms and chest open with a roar, waves you in twice
with both claws, thrusts his head at you and drifts back to idle.   taunt.py [sheet [ticks]|check|gif|write]
Bones come from detect.py by name, so nothing here is a bone number. Turns are degrees about his body: z + leans forward, x + tilts to his right,
y + turns to his right. Arms are given as directions from the chest: ahead, up, out."""
from detect import *
from leap import Curves, turn, n
from pose import quat, spline, curve, M
from xi.entity.anim import xi_import as I
SPEC = 'ROM/97/68'; END = 94
# tick; hips height (+ up), hips ahead; lean of hips, waist, chest, each neck bone, head; jaw open; right and left thigh (z, x), shin, hock, foot;
# upper arm (ahead, up, out), forearm (ahead, up, out), claws' inner side (ahead, up, out), claws closed; arms' own height difference
KEYS = [
    (13, -.20, -.10, (9, 9, 12, 3, 8), 2, ((-16, 0), 14, -8, 14), ((-10, 0), 8, -6, 14), (-.25, -.80, .50), (.88, -.28, .10), (.1, .3, -1), 48),
    (21, .26, .02, (-9, -13, -17, -6, -10), 22, ((14, -10), -16, 14, 24), ((22, 10), -22, 14, 24), (-.12, .02, .95), (.30, .45, .80), (.75, .45, -.35), -20),
    (26, .30, .05, (-11, -16, -21, -7, -12), 26, ((17, -12), -20, 16, 28), ((26, 12), -26, 16, 28), (-.22, .08, .95), (.12, .42, .90), (.80, .50, -.20), -26),
    (33, .26, .07, (-9, -13, -17, 2, 0), 23, ((14, -11), -16, 14, 24), ((22, 11), -22, 14, 24), (.12, -.22, .90), (.72, .30, .60), (.35, .80, -.45), -24),
    (41, .20, .05, (-10, -13, -17, 4, 3), 17, ((12, -10), -14, 12, 22), ((19, 10), -19, 12, 22), (.10, -.34, .84), (.22, .95, .10), (-.80, .25, -.45), 44),
    (49, .23, .11, (-7, -10, -13, 2, -1), 22, ((12, -10), -14, 12, 22), ((19, 10), -19, 12, 22), (.18, -.26, .88), (.76, .26, .56), (.35, .80, -.45), -20),
    (57, .15, .08, (-8, -10, -14, 4, 3), 15, ((10, -9), -11, 10, 20), ((16, 9), -15, 10, 20), (.12, -.38, .82), (.22, .95, .08), (-.80, .25, -.45), 46),
    (65, .06, .20, (3, 1, -1, 0, -8), 23, ((2, -5), -2, 5, 12), ((6, 5), -4, 5, 12), (-.02, -.48, .78), (.72, .30, .50), (.10, .70, -.60), 0),
    (74, -.05, .12, (5, 5, 5, 0, -6), 8, ((-3, -2), 3, 0, 6), ((-1, 2), 1, 0, 6), (-.20, -.68, .55), (.72, -.35, .35), (.1, .3, -.9), 10)]
LAG = dict(pelvis=0, waist=.5, chest=1, neck1=1.5, neck2=2, neck3=2.5, head=3, jaw=1, arm=1.5, fore=2.2, hand=2.8, claw=3.2, thigh=1.5, shin=2.5, hock=3.2, foot=4)      # what follows arrives later, in ticks


class Ifrit:
    def __init__(self, hd=False):
        self.data, self.secs, self.joints, self.clips = load(SPEC, hd); self.role, self.tips, self.info = detect(self.data, self.secs, self.joints, self.clips)
        self.par = self.info['par']; N = len(self.par); self.idle = X.pose_joints_at_playback_frame(self.joints, self.clips['idl0'], 0)
        g, b = X.compute_global_transforms(self.idle), world(self.joints)
        self.P, self.R = np.array([x.translation for x in g]), np.array([qmat(x.rotation) for x in g]); self.P0, self.R0 = np.array([x.translation for x in b]), np.array([qmat(x.rotation) for x in b])
        self.L = np.array([qmat(j.rotation) for j in self.idle]); self.off = np.array([j.translation for j in self.idle], float); self.body = self.info['body'][0]
        self.lag = {}
        for k, j in self.role.items(): self.lag[j] = LAG[k.split('_')[-1]] if k.split('_')[-1] in LAG else 1
        for s in 'rl':
            for j in self.tips[s+'_fingers']: self.lag[j] = LAG['claw']
        self.used = sorted(self.lag)

    def key(self, k):
        """One row of KEYS -> turn of each bone in its parent's axes."""
        r, W = self.role, {}; _, _, _, lean, jaw, rl, ll, up, fo, inner, grip = k; D = {}
        D['pelvis'] = D['base'] = M(0, 0, lean[0]); D['waist'] = D['base'] @ M(0, 0, lean[1]); D['chest'] = D['waist'] @ M(0, 0, lean[2]); D['neck1'] = D['chest'] @ M(0, 0, lean[3])
        D['neck2'] = D['neck1'] @ M(0, 0, lean[3]); D['neck3'] = D['neck2'] @ M(0, 0, lean[3]); D['head'] = D['neck3'] @ M(0, 0, lean[4])
        for nm in ('pelvis', 'waist', 'chest', 'neck1', 'neck2', 'neck3', 'head'): W[r[nm]] = D[nm] @ self.R[r[nm]]
        H = W[r['head']] @ self.R0[r['head']].T; W[r['jaw']] = H @ M(0, 0, jaw) @ self.R0[r['jaw']]
        C = D['chest'] @ self.R[r['chest']] @ self.R0[r['chest']].T; flat_ = M(0, 0, -self.tilt(C)*.55) @ C      # arms keep part of the chest's tilt
        for s, z, leg in (('r', -1, rl), ('l', 1, ll)):
            th = D['pelvis'] @ M(leg[0][1], 0, leg[0][0]); sh = th @ M(0, 0, leg[1]); ho = sh @ M(0, 0, leg[2]); ft = ho @ M(0, 0, leg[3])
            for nm, d in (('thigh', th), ('shin', sh), ('hock', ho), ('foot', ft)): W[r[f'{s}_{nm}']] = d @ self.R[r[f'{s}_{nm}']]
            a, f, h, c = (r[f'{s}_{q}'] for q in ('arm', 'fore', 'hand', 'clav')); W[c] = C @ self.R0[c]
            v = lambda q: n(flat_ @ np.array([q[0], -q[1], q[2]*z]))
            A = turn(C @ (self.P0[f]-self.P0[a]), v(up)) @ C; F = n(self.P0[h]-self.P0[f]); T = v(fo)
            in0 = np.array([0, 0, -z])-F*(F @ [0, 0, -z]); w = v(inner); w = w-T*(w @ T); fr = lambda x, y: np.stack([n(x), n(y), np.cross(n(x), n(y))], 1); Q = fr(T, w) @ fr(F, in0).T
            swing = turn(A @ F, T) @ A; roll = swing.T @ Q; W[a] = A @ self.R0[a]; W[f] = swing @ part_(roll, .6) @ self.R0[f]; W[h] = Q @ self.R0[h]
            js = self.tips[s+'_fingers']; tip = [j for j in js if not [q for q in self.info['kids'][j] if q in js]]; mid = np.mean([self.P0[j] for j in tip], 0)
            for t in tip:
                b = self.par[t]; d = n(self.P0[t]-self.P0[b]); to = mid-self.P0[t]; to = n(to-d*(d @ to)); ax = np.cross(d, to)
                g1 = M(*(ax*grip*.45)); g2 = g1 @ M(*(ax*grip*.75)); W[b] = Q @ g1 @ self.R0[b]; W[t] = Q @ g2 @ self.R0[t]
        return self.local(W)

    def tilt(self, C): v = C @ np.array([0, -1., 0]); return math.degrees(math.atan2(v[0], -v[1]))

    def local(self, W):
        full = {}
        for j, p in enumerate(self.par): full[j] = W[j] if j in W else (self.R[j] if p < 0 else full[p] @ self.L[j])
        return {j: full[self.par[j]].T @ full[j] for j in self.used}


def part_(R, k): return qmat(X.quat_nlerp((0, 0, 0, 1), quat(R), k))


def build(r):
    rest = {j: r.L[j] for j in r.used}; keys = [(0, rest)]+[(k[0], r.key(k)) for k in KEYS]+[(END, rest)]; C = Curves(keys, joints=r.used)
    move = [(0, np.zeros(2))]+[(k[0], np.array([k[2], -k[1]])) for k in KEYS]+[(END, np.zeros(2))]; out = []
    idl = lambda t: np.array(X.pose_joints_at_playback_frame(r.joints, r.clips['idl0'], t % 83)[r.body].translation); v = idl(1)-idl(0)
    for t in range(END+1):
        ease = float(curve([(0, 0), (10, 1), (74, 1), (END, 0)], t)[0]); at = {}
        for L in set(r.lag.values()):
            f = C.at(t-L*ease); at.update({j: f[j] for j in r.used if r.lag[j] == L})
        roar = float(curve([(18, 0), (23, 1), (34, .55), (56, .2), (65, .55), (76, 0)], t)[0])      # the shake of the roar, dying away
        a = 2*math.pi*t/7; h = r.role['head']; at[h] = at[h] @ (r.R[h].T @ M(0, 5.5*roar*math.sin(a), 0) @ r.R[h]); at[r.role['jaw']] = at[r.role['jaw']] @ (r.R0[r.role['jaw']].T @ M(0, 0, 3*roar*math.sin(a*1.5)) @ r.R0[r.role['jaw']])
        c = r.role['chest']; at[c] = at[c] @ (r.R[c].T @ M(0, -1.8*roar*math.sin(a-.6), 0) @ r.R[c])
        m = spline(move, t, np.zeros(2), np.zeros(2)); pos = r.off[r.body]+[m[0], m[1], 0]
        out.append((at, {r.body: pos+v*t*(1-t/8)**2*(t < 8)}))
    return out


def clip(r, name='tnt0', data=None, fr=None):
    data = r.data if data is None else data; fr = build(r) if fr is None else fr; rows = []; idl = r.clips['idl0'].tracks; one = (1., 1., 1.)
    for j in range(len(r.par)):
        b, q, p = r.joints[j], [], []
        for rot, tra in fr:
            d = X.quat_normalize(X.quat_mul(quat(rot[j]), X.quat_conjugate(X.quat_normalize(b.rotation)))) if j in rot else idl[j].rotations[0]
            if q and sum(x*y for x, y in zip(d, q[-1])) < 0: d = tuple(-x for x in d)
            q.append(d); p.append(tuple(float(x) for x in tra[j]-np.array(b.translation)) if j in tra else idl[j].translations[0])
        rows.append((j, q, p, [idl[j].scales[0]]*len(fr)))
    secs = X.parse_sections(data); sec = next(s for s in secs if s.type_code == 0x2B and s.name.startswith('idl'))
    data = I.rebuild_dat_multi(data, secs, {name: bytes(I._encode_animation_section(name, I.parse_animation_template(data, sec).unk0, len(fr), 1.0, rows))})
    return data, X.parse_animation(data, next(s for s in X.parse_sections(data) if s.type_code == 0x2B and s.name.startswith(name))), fr


if __name__ == '__main__' and sys.argv[1:2] in ([], ['sheet']):
    r = Ifrit(); _, c, _ = clip(r); h = load(SPEC, True); m = Model(h[0], h[1]); ts = list(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else [0, 13, 18, 22, 27, 33, 38, 42, 47, 52, 57, 62, 67, 72, 80, 94]; ims = []
    for y in (0, -55):
        for t in ts: ims.append(shot(m, world(r.joints, c, t), y, size=(330, 330), target=(.35, -2.4, 0), dist=10.5, pitch=5, label=f't{t}'))
    k = (len(ts)+1)//2; sheet(ims[:k]+ims[len(ts):len(ts)+k]+ims[k:len(ts)]+ims[len(ts)+k:], k).save('out/_c.png')
if __name__ == '__main__' and sys.argv[1:] == ['check']:
    import smooth
    r = Ifrit(); _, c, _ = clip(r); m = Model(r.data, r.secs); lo = []; G_ = [world(r.joints, c, t) for t in range(END+1)]
    print('lowest point (0 = floor, minus = above)', [round(float(m.skin(g)[0][:, 1].max()), 2) for g in G_[::4]], 'idle', round(float(m.skin(world(r.joints, r.clips['idl0'], 0))[0][:, 1].max()), 2))
    nm = {v: k for k, v in r.role.items()}; l, w, p = smooth.measure(r, c, False)
    for k in np.argsort(-l.max(1))[:8]: print('  jolt', l[k].max().round(1), 'tick', k+1, nm.get(int(l[k].argmax()), int(l[k].argmax())))
    for q in ('at00', 'at10', 'at20', 'atm0'): print('  his own', q, smooth.measure(r, r.clips[q], False)[0].max().round(1))
    i = world(r.joints, r.clips['idl0'], 0); print('start and end against idle', [round(float(max(np.linalg.norm(np.array(a.translation)-b.translation) for a, b in zip(G_[q], i))), 4) for q in (0, END)])
    # claws and forearms against the head
    H = [r.role['head'], r.role['jaw']]; A = [j for s in 'rl' for j in (r.role[s+'_fore'], r.role[s+'_hand'], *r.tips[s+'_fingers'])]; near = []
    for g in G_: v = m.skin(g)[0]; a, b = v[np.isin(m.j0, A)][::2], v[np.isin(m.j0, H)][::2]; near.append(min(float(np.linalg.norm(a[i:i+200, None]-b[None], axis=2).min()) for i in range(0, len(a), 200)))
    print('arms to head, closest', round(min(near), 2), 'at', int(np.argmin(near)))


def gif_frame(t, cache={}):
    if not cache: h = Ifrit(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h)[1])
    g = world(cache['r'].joints, cache['c'], t); return sheet([shot(cache['m'], g, y, size=(400, 400), target=(.35, -2.45, 0), dist=10.8, pitch=5) for y in (-8, -60)], 2)


if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from multiprocessing import Pool
    with Pool(4) as pool: ims = pool.map(gif_frame, range(END+1), chunksize=6)
    ims += [ims[-1]]*12; pal = sheet([ims[0], ims[27], ims[52]], 3).quantize(224, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/ifrit_taunt.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*80)[:len(q)], loop=0)
if __name__ == '__main__' and sys.argv[1:] == ['write']:
    for hd in (False, True):
        r = Ifrit(hd); d = clip(r)[0]; f = Path('out')/('ifrit_custom_HD.DAT' if hd else 'ifrit_custom.DAT'); f.write_bytes(d)
        print(f, len(d), 'everything else unchanged:', [(s.name, r.data[s.start:s.start+s.size]) for s in r.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] != 'tnt'])
