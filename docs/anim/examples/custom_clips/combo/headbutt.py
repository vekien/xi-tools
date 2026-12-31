"""The Shadow Lord grabs Ifrit by a horn, hauls him up to eye level, rears back and headbutts him flat on his back. Two clips of the same length, one per
model (both hdb0), made together: start both at once with the two of them GAP apart, face to face.   headbutt.py [sheet [ticks]|check|gif|write]
World = the Shadow Lord's own space (he faces +x, y is down, his left is +z). Order of work: his torso and legs; Ifrit's head path, which the hand and then
the hit decide; Ifrit's body hanging from that head; and last his left arm, solved so the fist stays on the horn."""
from duo import *
import leap, taunt
from leap import *
GAP, END, GRAB, HIT, FREE, LAND = 4.95, 116, 16, 29, 29, 45
HORN, ALONG, BROW = np.array([1.09, -2.96, -.42]), n(np.array([-.86, -.44, -.30])), np.array([1.36, -2.52, 0])      # on Ifrit's head, in the file's own rest pose
FORE = np.array([.62, -5.42, .03])                                                     # the Shadow Lord's forehead, in his idle pose
F_ = np.diag([-1., 1, -1]); num = lambda k, t: float(spline([(a[0], np.array([float(a[1])])) for a in k], t, np.zeros(1), np.zeros(1))[0]); one = lambda k, t: float(curve(k, t)[0])
frame = lambda a, b: (lambda a, b: np.stack([a, b, np.cross(a, b)], 1))(n(a), n(b-n(a)*(b @ n(a))))

# ---- The Shadow Lord: tick; lean of hips, waist, chest; twist to his right; tilt; extra head nod; right arm, elbow, hand; left arm, elbow
LORD = [(5, (-3, -5, -7), -22, 0, 2, (-14, 0, 6), -8, (28, 4, 0), (22, 0, 38), -58), (10, (8, 9, 5), 10, -1, 0, (-26, 0, 28), -10, (28, 14, 0), (20, 0, -30), -36), (GRAB, (17, 16, 9), 42, -2, -4, (-36, 0, 46), -12, (28, 22, 0), (14, 0, -76), -4),
        (20, (3, 0, -5), 28, 0, -14, (-42, 0, 38), -16, (28, 26, 0), (16, 0, -76), -14), (24, (-11, -14, -18), 20, 2, -32, (-48, 0, 24), -22, (28, 30, 0), (16, 0, -80), -30),
        (HIT, (18, 18, 16), 4, 0, 28, (-46, 0, 48), -14, (28, 26, 0), (24, 0, -60), -50), (33, (24, 24, 20), -4, -1, 34, (-42, 0, 58), -10, (28, 22, 0), (34, 0, -30), -40), (43, (11, 9, 5), -6, -1, 10, (-34, 0, 34), -12, (28, 16, 0), (38, 0, 8), -30),
        (57, (0, -5, -9), -7, 0, 9, (-28, 0, 14), -14, (28, 10, 0), (32, 0, 14), -26), (76, (0, -4, -7), -4, 0, 12, (-22, 0, 10), -10, (28, 8, 0), (24, 0, 10), -20), (96, (3, 2, 0), 2, 0, 4, (-9, 0, 4), -4, (28, 3, 0), (9, 0, 3), -8), (END, (0, 0, 0), 0, 0, 0, (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), 0)]
ROOT = [(0, (0, 0, 0)), (5, (-.20, .16, -.04)), (10, (.36, .28, .02)), (GRAB, (.90, .46, .06)), (20, (.58, .32, .02)), (24, (.32, .34, -.03)), (HIT, (.90, .42, .04)), (33, (1.08, .50, .06)), (43, (.88, .32, .03)), (57, (.62, .14, 0)), (76, (.58, .11, 0)), (88, (.36, .15, -.06)), (100, (.07, .06, -.02)), (END, (0, 0, 0))]
STEP, L_OUT, L_DOWN, L_UP, L_HOME = 1.25, 6, 14, 82, 96


def lord_torso(r):
    rel = lambda D: {**{j: D[j] for j in UPPER}, **{j: D[23].T @ D[j] for j in ON_CHEST}}
    def ctl(k):
        _, (p, w, c), tw, ti, nod, ra, rf, rh, la, lf = k; a = p+w+c
        return dict(pelvis=(ti*.4, tw*.3, p), waist=(ti*.3, tw*.3, w), chest=(ti*.3, tw*.4, c), neck=(0, -tw*.45, -.36*a+nod*.4), head=(-ti*.6, -tw*.35, -.26*a+nod*.6), r_arm=ra, r_fore=(0, 0, rf), r_hand=rh, l_arm=la, l_fore=(0, 0, lf))
    zero = (0, (0, 0, 0), 0, 0, 0, (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), 0)
    up = Curves([(k[0], rel(turns(r, r.pose({c: np.array(v, float) for c, v in ctl(k).items()})))) for k in [zero]+LORD], joints=UPPER+ON_CHEST)
    def at(t): D = up.at(t); return {**{j: D[j] for j in UPPER}, **{j: D[23] @ D[j] for j in ON_CHEST}}
    return at


def lord_legs(r, t, D, root):
    P = r.P
    def foot(L, ball, roll, yaw, knee):
        fwd = P[L['toe']]-P[L['foot']]; ya = math.atan2(fwd[2], fwd[0]); ax = np.array([-math.sin(ya), 0, math.cos(ya)])*roll; Y = M(0, yaw, 0); Df = Y @ M(*ax); inf = {}
        hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2]); back = P[L['foot']]-P[L['toe']]-n(np.array([fwd[0], 0, fwd[2]]))*.22; back[1] = 0; heel = Y @ (back-M(*ax) @ back) if roll < 0 else np.zeros(3)
        a, b, _ = r.leg(L, hip, ball+heel+Df @ (P[L['foot']]-P[L['toe']]), M(0, knee+yaw, 0), inf); return {L['thigh']: a, L['shin']: b, L['foot']: Df, L['toe']: Y if roll >= 0 else Df}, inf['stretch']
    k = one([(L_OUT, 0), (L_DOWN, 1), (L_UP, 1), (L_HOME, 0)], t); ball = P[19]+[STEP*k, 0, .10*k]
    for a, b, h in ((L_OUT, L_DOWN, .30), (L_UP, L_HOME, .20)):
        if a < t < b: ball[1] -= h*math.sin(math.pi*(t-a)/(b-a))**2
    a, s1 = foot(L_LEG, ball, one([(L_OUT-4, 0), (L_OUT, 22), (10, 6), (L_DOWN, -10), (L_DOWN+3, 0), (L_UP-5, 0), (L_UP, 20), (L_HOME-3, 4), (L_HOME, 0)], t), 0, -8*k)
    b, s2 = foot(R_LEG, P[10].copy(), one([(7, 0), (GRAB, 36), (20, 14), (24, 4), (HIT, 30), (33, 40), (46, 16), (58, 5), (82, 3), (94, 0)], t), 14*one([(6, 0), (15, 1), (82, 1), (98, 0)], t), 6)
    return {**a, **b}, max(s1, s2)


# ---- Ifrit: tick; lean of hips, waist, chest, each neck bone, head; head roll to his right, turn to his right; jaw; right and left thigh (z, x), shin, hock, foot;
# then for each arm: upper arm, forearm, claws' inner side (ahead, up, out, all from where he faces, not from the chest); claws closed
A0 = ((-.10, -.75, .60), (.80, -.35, .30), (.1, .3, -.9))
REST_R, REST_L = ((-.40, -.34, .85), (-.85, -.12, .42), (.2, .95, 0)), ((.30, -.38, .86), (.62, -.12, .75), (.2, .95, 0))      # one arm thrown up beside his head, the other down by his side
FIEND = [
    (9, (-3, -4, -4, -2, -4), 0, 0, 8, ((-4, 0), 4, -2, 6), ((-4, 0), 4, -2, 6), ((-.2, -.6, .75), (.75, .1, .5), (.3, .4, -.8)), ((-.2, -.6, .75), (.75, .1, .5), (.3, .4, -.8)), -14),
    (GRAB, (-5, -6, -6, -2, 0), 2, 3, 14, ((-8, 0), 6, -2, 8), ((-8, 0), 6, -2, 8), ((.0, -.35, .9), (.75, .5, .4), (.3, .5, -.8)), ((-.2, -.3, .9), (.6, .6, .6), (.3, .5, -.8)), -20),
    (20, (8, -12, -20, -6, 16), 12, 6, 22, ((24, -6), -16, 8, 18), ((34, 8), -22, 8, 18), ((.2, -.15, .9), (.5, .75, .2), (.2, .2, -.9)), ((-.4, -.2, .95), (.2, .4, .9), (.3, .6, -.6)), -10),
    (24, (4, -28, -37, -8, 22), 11, 5, 18, ((20, -8), -18, 12, 26), ((30, 10), -30, 12, 24), ((.55, .1, .65), (.45, .9, -.05), (.2, .2, -.9)), ((-.35, -.2, .95), (.3, .45, .85), (.3, .6, -.6)), 30),
    (HIT, (0, -26, -36, -8, 16), 5, 2, 10, ((14, -8), -16, 12, 26), ((16, 10), -22, 12, 24), ((.45, .0, .75), (.6, .75, .2), (.3, .3, -.9)), ((-.2, -.2, .95), (.5, .45, .75), (.3, .6, -.6)), 10),
    (33, (-22, -42, -58, -14, -28), -4, -3, 30, ((-18, -10), 0, 8, 22), ((-26, 12), 4, 8, 22), ((.75, .35, .55), (.92, .35, .15), (.4, .5, -.7)), ((.75, .3, .55), (.92, .3, .2), (.4, .5, -.7)), -30),
    (38, (-60, -72, -84, -12, -14), -6, -5, 28, ((-14, -14), 8, 6, 20), ((-24, 16), 14, 6, 20), ((.55, .55, .75), (.75, .65, .3), (.4, .5, -.7)), ((.6, .45, .8), (.85, .5, .35), (.4, .5, -.7)), -28),
    (LAND, (-90, -96, -102, 6, 10), -6, -8, 14, ((-22, -16), 12, 4, 16), ((-34, 18), 20, 4, 16), ((.15, .55, .85), (.3, .8, .5), (.4, .5, -.7)), ((.25, .45, .9), (.45, .7, .6), (.4, .5, -.7)), -14),
    (49, (-88, -98, -110, -10, -14), -6, -14, 28, ((-54, -16), 26, 2, 12), ((-66, 18), 34, 2, 12), ((-.25, .05, .97), (-.5, .35, .8), (.3, .9, -.1)), ((.1, .0, 1.), (.3, .3, .9), (.3, .9, -.1)), -18),
    (56, (-90, -100, -112, -6, -4), -5, -24, 18, ((-14, -20), 16, 0, 14), ((-36, 15), 30, 0, 14), *(tuple((a[0], a[1]+.12, a[2]) if i < 2 else a for i, a in enumerate(q)) for q in (REST_R, REST_L)), -6),
    (64, (-90, -103, -114, -15, -8), -4, -34, 11, ((-5, -26), 17, 0, 18), ((-27, 14), 26, 0, 14), REST_R, REST_L, 6),
    (78, (-90, -104, -114, -16, -8), -2, -42, 7, ((-6, -28), 18, 0, 18), ((-28, 14), 27, 0, 14), REST_R, REST_L, 12),
    (END, (-90, -104, -114, -16, -8), -2, -44, 6, ((-6, -30), 18, 0, 18), ((-28, 14), 27, 0, 14), REST_R, REST_L, 14)]
LAG = dict(head=0, jaw=.5, neck3=.3, neck2=.7, neck1=1.1, chest=1.8, waist=2.6, pelvis=3.2, clav=1.8, arm=2.6, fore=3.4, hand=4.2, claw=4.6, thigh=4, shin=5, hock=5.6, foot=6.2)      # he is moved by his head, the rest trails


class Fiend(taunt.Ifrit):
    def __init__(self, hd=False):
        super().__init__(hd); self.lag = {j: LAG.get(k.split('_')[-1], 2)*.6 for k, j in self.role.items()}
        for s in 'rl': self.lag.update({j: LAG['claw']*.6 for j in self.tips[s+'_fingers']})
        self.head = self.role['head']; p = self.par[self.body]; self.Rp, self.Tp = self.R[p], self.P[p]      # the bone above the body bone is turned a quarter round

    def key(self, k):
        r, W, R, R0 = self.role, {}, self.R, self.R0; _, (p, w, c, ne, he), roll, yaw, jaw, rl, ll, ra, la, grip = k
        pel, wai, che = M(0, 0, p), M(0, 0, w), M(0, 0, c)                               # these three are given from upright, not from each other
        for nm, d in (('pelvis', pel), ('waist', wai), ('chest', che)): W[r[nm]] = d @ R[r[nm]]
        d = che
        for q in ('neck1', 'neck2', 'neck3'): d = d @ M(roll*.2, yaw*.2, ne); W[r[q]] = d @ R[r[q]]
        d = d @ M(roll*.4, yaw*.4, he); W[r['head']] = d @ R[r['head']]; H = W[r['head']] @ R0[r['head']].T; W[r['jaw']] = H @ M(0, 0, jaw) @ R0[r['jaw']]; C = W[r['chest']] @ R0[r['chest']].T
        for s, z, leg, arm in (('r', -1, rl, ra), ('l', 1, ll, la)):
            th = pel @ M(leg[0][1], 0, leg[0][0]); sh = th @ M(0, 0, leg[1]); ho = sh @ M(0, 0, leg[2]); ft = ho @ M(0, 0, leg[3])
            for nm, d in (('thigh', th), ('shin', sh), ('hock', ho), ('foot', ft)): W[r[f'{s}_{nm}']] = d @ R[r[f'{s}_{nm}']]
            a, f, h, cl = (r[f'{s}_{q}'] for q in ('arm', 'fore', 'hand', 'clav')); W[cl] = C @ R0[cl]; v = lambda q: n(np.array([q[0], -q[1], q[2]*z]))
            A = turn(C @ (self.P0[f]-self.P0[a]), v(arm[0])) @ C; Fo = n(self.P0[h]-self.P0[f]); T = v(arm[1]); in0 = np.array([0, 0, -z])-Fo*(Fo @ [0, 0, -z]); w_ = v(arm[2]); w_ = w_-T*(w_ @ T)
            Q = frame(T, w_) @ frame(Fo, in0).T; swing = turn(A @ Fo, T) @ A; W[a] = A @ R0[a]; W[f] = swing @ taunt.part_(swing.T @ Q, .6) @ R0[f]; W[h] = Q @ R0[h]
            js = self.tips[s+'_fingers']; tip = [j for j in js if not [q for q in self.info['kids'][j] if q in js]]; mid = np.mean([self.P0[j] for j in tip], 0)
            for t in tip:
                b = self.par[t]; d = n(self.P0[t]-self.P0[b]); to = mid-self.P0[t]; to = n(to-d*(d @ to)); ax = np.cross(d, to); g1 = M(*(ax*grip*.45)); W[b] = Q @ g1 @ R0[b]; W[t] = Q @ g1 @ M(*(ax*grip*.75)) @ R0[t]
        return self.local(W)

    def pose(self, at, root):
        """Bone frames in his own space; root = where the body bone is, in the same space."""
        W, T = {}, {}
        for j, p in enumerate(self.par):
            l = at.get(j, self.L[j]); W[j] = l if p < 0 else W[p] @ l; T[j] = self.off[j].copy() if p < 0 else root.copy() if j == self.body else T[p]+W[p] @ self.off[j]
        return W, T


class Pose_:                       # what the renderer wants
    def __init__(s, W, T): s.rotation, s.translation = quat(W), tuple(T)


def make(r, f):
    P = r.P; torso = lord_torso(r); path = lambda t: spline([(a, np.array(b)) for a, b in ROOT], t, np.zeros(3), np.zeros(3)); fist, hand = r.fingers('ma10', 36, .9), r.fingers('1tl0', 0, 1.)
    def lord(t):
        D = torso(t); root = path(t); L, st = lord_legs(r, t, D, root); D.update(L); return D, root, st
    fore = lambda t: (lambda D, root: (lambda T: T[70]+D[70] @ (FORE-P[70]))(body(r, D, root, None)[2]['T']))(*lord(t)[:2])
    # Ifrit's joints, each on its own delay
    rest = {j: f.L[j] for j in f.used}; C = Curves([(0, rest)]+[(k[0], f.key(k)) for k in FIEND], joints=f.used)
    def limbs(t):
        ease = one([(0, 0), (8, 1), (END-8, 1), (END, 1)], t); out = {}
        for L in set(f.lag.values()): q = C.at(max(t-L*ease, 0)); out.update({j: q[j] for j in f.used if f.lag[j] == L})
        if t > HIT:                    # the blow itself: the head and neck snap back at once, then ease off
            q = (t-HIT)/2.8; snap = q*math.exp(1-q)
            for nm, a in (('head', -32), ('neck3', -7), ('neck2', -7), ('neck1', -6)): j = f.role[nm]; out[j] = out[j] @ (f.R[j].T @ M(0, 0, a*snap) @ f.R[j])
        return out
    hd = f.head; world_ = lambda p: F_ @ p+[GAP, 0, 0]; local_ = lambda p: F_ @ (p-[GAP, 0, 0]); zero = f.P[f.body]
    def head_at(t, root): W, T = f.pose(limbs(t), root); return world_(T[hd]), F_ @ (W[hd] @ f.R0[hd].T) @ F_      # position, turn (both in the world)
    p0 = head_at(0, zero)[0]; c = fore(HIT); v = (fore(HIT)-fore(HIT-2))/2; _, Rh = head_at(HIT, zero); hit = c-Rh @ (F_ @ (BROW-f.P0[hd]))
    def held(t, q):                    # head position that puts the grip this far (ahead, down, left) from his left shoulder
        D, root, _ = lord(t); Rt = head_at(t, zero)[1]; return body(r, D, root, None)[2]['T'][52]+q-Rt @ (F_ @ (HORN-f.P0[hd]))
    HEAD = [(0, p0), (9, p0+[.05, .01, 0]), (GRAB, p0+[.06, -.02, .02]), *[(t, held(t, np.array(q))) for t, q in ((20, (1.88, -.18, -.42)), (24, (1.86, -.80, -.46)))], (HIT, hit)]
    headp = lambda t: spline(HEAD, t, np.zeros(3), np.array([.05, 0, 0]))
    roots = {}
    for t in range(HIT+1): roots[t] = zero+local_(headp(t))-local_(head_at(t, zero)[0])
    # knocked loose: his body flies on one arc, then rests on whatever part of him is lowest
    m = Model(f.data, f.secs); G = .032; start = roots[HIT]; v0 = np.array([-.40, -.075, 0]); before = (roots[HIT]-roots[HIT-1]); low = {}
    for t in range(HIT+1, END+1):
        W, T = f.pose(limbs(t), zero); low[t] = zero[1]-float(m.skin([Pose_(W[j], T[j]) for j in range(len(f.par))])[0][:, 1].max())      # body bone height that just touches the floor
    ker = lambda t: sum(low[min(max(t+i, HIT+1), END)]*w for i, w in zip(range(-3, 4), (1, 3, 6, 8, 6, 3, 1)))/28
    x, y = start[0], start[1]; vx, vy = v0[0], v0[1]; hit_ = None; hop = lambda u, h: h*4*u*(1-u) if 0 < u < 1 else 0.
    for t in range(HIT+1, END+1):
        k = min((t-HIT)/1.5, 1); x += vx*k; y += vy*k; vy += G; fl = ker(t)+.03; roots[t] = np.array([x, 0, start[2]]); s = .06; gap_ = (fl-y)/s
        if hit_ is None and y > fl: hit_ = t; print('lands at', t, 'having flown', round(start[0]-x, 2))
        b = 0. if hit_ is None else hop((t-hit_)/9, .34)+hop((t-hit_-9)/5, .07)      # slams down, bounces, skids
        roots[t][1] = fl-b if y > fl+.8 else y-s*math.log1p(math.exp(min(-gap_, 40)))-b
        if hit_ is not None: vx *= .90 if t < hit_+9 else .74
    print('comes to rest after', round(start[0]-x, 2))
    B_ = np.diag([1., 1, 1]); base_ = frame(F_ @ ALONG, np.array([0, 1., 0])); inv = frame(AXIS_L, np.array([1., 0, 0])).T
    def grip_(sign, a): c_, s_ = math.cos(a), math.sin(a); return base_ @ np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]]) @ np.diag([sign, 1, sign]) @ inv
    def arm(To, Rw, g_, K=None):
        WL = Rw @ (GRIP[0] if K is None else K); wrist = g_-WL @ FIST_L; v_ = wrist-To[52]; d_ = np.linalg.norm(v_); wrist = To[52]+v_/d_*(d_ if d_ < 1.92 else 1.92+.22*(1-math.exp(-(d_-1.92)/.22))); l0 = n(P[56]-P[52]); p_ = P[53]-P[52]; p_ = p_-l0*(p_ @ l0); ln_ = n(wrist-To[52]); want = np.array([-.1, .75, .65]); want = want-ln_*(want @ ln_)
        E52, E53 = r.leg(L_ARM, To[52], wrist, turn(p_, want), {})[:2]; return E52, E53, WL, wrist, To[52]+E52 @ (P[53]-P[52])
    def spot(t): W_, T_ = f.pose(limbs(t), roots[t]); Rw = F_ @ (W_[hd] @ f.R0[hd].T) @ F_; return Rw, world_(T_[hd])+Rw @ (F_ @ (HORN-f.P0[hd]))
    AX = n(P[56]-P[53])
    def about(a): x, y, z = AX; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); a = math.radians(a); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K @ K
    def wrist_(E53, WL):               # how far the hand turns round the forearm, and how far it bends off it
        R_ = E53.T @ WL; q = quat(R_); tw = (math.degrees(2*math.atan2(float(np.dot(q[:3], AX)), q[3]))+180) % 360-180; return tw, math.degrees(math.acos(np.clip(AX @ R_ @ AX, -1, 1)))
    GRIP = [None]; seen = [(body(r, *lord(t)[:2], None)[2]['T'], *spot(t)) for t in (GRAB, 18, 20, 22, 24, HIT)]
    def cost(K): b = [wrist_(o[1], o[2]) for o in (arm(T, Rw, g_, K) for T, Rw, g_ in seen)]; return max(q[1]+.35*max(abs(q[0])-40, 0) for q in b)+.3*np.mean([q[1] for q in b]), b
    best = min(((sg, a) for sg in (1, -1) for a in np.radians(range(0, 360, 10))), key=lambda k: cost(grip_(*k))[0]); GRIP[0] = grip_(*best); print('grip', best[0], round(math.degrees(best[1])), 'wrist', np.round(cost(GRIP[0])[1]))
    frames = []
    for t in range(END+1):
        at = limbs(t); W, T = f.pose(at, roots[t]); D, root, st = lord(t); w = one([(6, 0), (GRAB, 1), (FREE, 1), (FREE+9, 0)], t); inf = {}
        cl = one([(GRAB-4, 0), (GRAB+1, 1), (FREE-1, 1), (FREE+2, 0)], t); op = one([(3, 0), (9, 1), (FREE+4, 1), (56, 0)], t); base = {j: qmat(r.local0[j].rotation) for j in fist}
        mixq = lambda a, b, k: qmat(X.quat_nlerp(quat(a), quat(b), k)); fing = {j: mixq(mixq(base[j], hand[j], op), fist[j], cl) for j in fist}
        o = body(r, D, root, fing)
        if w > 0:
            tt = min(t, FREE); W_, T_ = f.pose(limbs(tt), roots[tt]); Rw = F_ @ (W_[hd] @ f.R0[hd].T) @ F_; g_ = world_(T_[hd])+Rw @ (F_ @ (HORN-f.P0[hd])); u = Rw @ (F_ @ ALONG); To = o[2]['T']; elbow = To[53]
            E52, E53, WL, wrist, elbow = arm(To, Rw, g_)
            inf = dict(miss=float(np.linalg.norm(elbow+E53 @ (P[56]-P[53])-wrist)), twist=wrist_(E53, WL)[0], bend=wrist_(E53, WL)[1], reach=float(np.linalg.norm(wrist-To[52])))
            E53 = E53 @ about(inf['twist']*.6)
            for j, E in ((52, E52), (53, E53), (56, WL)): D[j] = mixq(D[j], E, w)
            o = body(r, D, root, fing)
        o[2].update(stretch=st, arm=inf, w=w); frames.append((o, (at, {f.body: f.Rp.T @ (roots[t]-f.Tp)}), (W, T)))
    return frames


def lord_clip(r, fr, data=None, name='hdb0'):
    data = r.data if data is None else data; data = inject(data, X.parse_sections(data), name, r.entries([a[0][:2] for a in fr]), len(fr), 1.0)
    return data, X.parse_animation(data, next(s for s in X.parse_sections(data) if s.type_code == 0x2B and s.name.startswith(name)))


def fiend_clip(f, fr, data=None, name='hdb0'): return taunt.clip(f, name, data, [a[1] for a in fr])[:2]


if __name__ == '__main__' and sys.argv[1:2] in ([], ['sheet']):
    r, f = Leap(), Fiend(); fr = make(r, f); _, a = lord_clip(r, fr); _, b = fiend_clip(f, fr); hr, hf = Leap(hd=True), Fiend(True); D = Duo(Model(hr.data, hr.secs), Model(hf.data, hf.secs))
    TGT, DIST = ((5, -2.4, 0), 23) if len(sys.argv) < 5 else (tuple(map(float, sys.argv[4].split(','))), float(sys.argv[5]))
    ts = list(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else [0, 5, 10, 13, 16, 18, 20, 22, 24, 27, 29, 31, 33, 36, 40, 44, 49, 54, 62, 90]; ims = []
    for y in map(int, sys.argv[3].split(',')) if len(sys.argv) > 3 else (68, -50):
        for t in ts: ims.append(shot(D, (world(r.joints, a, t), world(f.joints, b, t), GAP), y, size=(420, 250), target=TGT, dist=DIST, pitch=8, label=f't{t}'))
    k = (len(ts)+1)//2; sheet(ims[:k]+ims[len(ts):len(ts)+k]+ims[k:len(ts)]+ims[len(ts)+k:], k).save('out/_c.png' if len(sys.argv) < 5 else 'out/_z.png')
    print('hand', [(t, round(q[0][2]['arm']['reach'], 2), round(q[0][2]['arm']['miss'], 2), round(q[0][2]['arm']['twist']), round(q[0][2]['arm']['bend'])) for t, q in enumerate(fr) if q[0][2]['arm'] and t % 3 == 0]); print('leg stretch', round(max(q[0][2]['stretch'] for q in fr), 3))


def near(a, b, cell=.35):
    """Closest distance between two point clouds (capped at one cell)."""
    from collections import defaultdict
    g = defaultdict(list)
    for q in b: g[tuple((q//cell).astype(int))].append(q)
    best = cell
    for q in a:
        c = (q//cell).astype(int)
        for d in np.ndindex(3, 3, 3):
            v = g.get((c[0]+d[0]-1, c[1]+d[1]-1, c[2]+d[2]-1))
            if v: best = min(best, float(np.linalg.norm(np.array(v)-q, axis=1).min()))
    return best


if __name__ == '__main__' and sys.argv[1:] == ['check']:
    import smooth
    r, f = Leap(), Fiend(); fr = make(r, f); _, a = lord_clip(r, fr); _, b = fiend_clip(f, fr); ml, mf = Model(r.data, r.secs), Model(f.data, f.secs); hd = f.head; rows = []; feet = []; slip = []
    H = ml.j0 >= 69; Hf = np.isin(mf.j0, [f.role[k] for k in ('head', 'jaw')]); larm = np.isin(ml.j0, range(50, 68))
    for t in range(END+1):
        ga, gb = world(r.joints, a, t), world(f.joints, b, t); p, q = ml.skin(ga)[0], mf.skin(gb)[0]*[-1, 1, -1]+[GAP, 0, 0]; feet.append([ga[10].translation, ga[19].translation]); row = [t, round(float(p[~ml.wep][:, 1].max()), 2), round(float(p[ml.wep][:, 1].max()), 2), round(float(q[:, 1].max()), 2)]
        if t % 2 == 0 and t < 100:
            u = lambda v: np.unique(v.round(2), axis=0); row += [round(near(u(p[ml.wep]), u(q)), 2), round(near(u(p[H & ~ml.wep]), u(q[Hf])), 2), round(near(u(p[~H & ~larm & ~ml.wep]), u(q)), 2)]
        rows.append(row)
        if GRAB <= t < FREE:            # the fist against the horn, read back from the finished clips
            Rh = F_ @ (qmat(gb[hd].rotation) @ f.R0[hd].T) @ F_; g_ = F_ @ np.array(gb[hd].translation)+[GAP, 0, 0]+Rh @ (F_ @ (HORN-f.P0[hd])); fist_ = np.array(ga[56].translation)+qmat(ga[56].rotation) @ r.R[56].T @ FIST_L; slip.append(float(np.linalg.norm(g_-fist_)))
    print('fist to horn, worst gap', round(max(slip), 4), 'at', GRAB+int(np.argmax(slip))); print('lord below floor', [(x[0], x[1]) for x in rows if x[1] > .06], 'sword', [(x[0], x[2]) for x in rows if x[2] > .02], 'ifrit', [(x[0], x[3]) for x in rows if x[3] > .06]); print('ifrit height off the floor once down', [x[3] for x in rows[LAND-4::3]])
    for i, nm in ((4, 'sword to Ifrit'), (5, 'head to head'), (6, 'body and legs to Ifrit')): print(nm, [(x[0], x[i]) for x in rows if len(x) > 4 and x[i] < .3])
    fo = [np.array(world(r.joints, a, t)[70].translation)+qmat(world(r.joints, a, t)[70].rotation) @ r.R[70].T @ (FORE-r.P[70]) for t in range(HIT-4, HIT+9)]; br = [F_ @ (np.array(world(f.joints, b, t)[hd].translation)+qmat(world(f.joints, b, t)[hd].rotation) @ f.R0[hd].T @ (BROW-f.P0[hd]))+[GAP, 0, 0] for t in range(HIT-4, HIT+9)]; print('brow ahead of forehead', [(HIT-4+i, (y-x).round(2).tolist()) for i, (x, y) in enumerate(zip(fo, br))])
    F = np.array(feet); print('slip right', np.ptp(F[:, 0], axis=0).round(3), 'left planted', np.ptp(F[L_DOWN+1:L_UP, 1], axis=0).round(3))
    for nm, rr, c, names in (('lord', r, a, {}), ('ifrit', f, b, {v: k for k, v in f.role.items()})):
        l, w, p = smooth.measure(rr, c, False); print(nm, 'jolts', [(float(l[k].max().round(1)), int(k+1), names.get(int(l[k].argmax()), int(l[k].argmax()))) for k in np.argsort(-l.max(1))[:14]])
        g0, g1, i = world(rr.joints, c, 0), world(rr.joints, c, END), world(rr.joints, rr.clips['idl0'], 0); print('   start and end off idle by', [round(max(float(np.linalg.norm(np.array(x.translation)-y.translation)) for x, y in zip(g, i)), 3) for g in (g0, g1)])


def gif_frame(t, cache={}):
    if not cache:
        r, f = Leap(hd=True), Fiend(True); fr = make(r, f); cache.update(D=Duo(Model(r.data, r.secs), Model(f.data, f.secs)), r=r, f=f, a=lord_clip(r, fr)[1], b=fiend_clip(f, fr)[1])
    c = cache; g = (world(c['r'].joints, c['a'], t), world(c['f'].joints, c['b'], t), GAP); k = min(max((t-HIT+1)/27, 0), 1); k = k*k*(3-2*k)      # one side view that eases back and across as he flies
    return shot(c['D'], g, 76, size=(880, 496), target=(2.4+4.7*k, -2.95+.6*k, 0), dist=12.4+5.6*k, pitch=7)


if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from multiprocessing import Pool
    with Pool(4) as pool: ims = pool.map(gif_frame, range(END+1), chunksize=6)
    ims += [ims[-1]]*10; pal = sheet([ims[0], ims[16], ims[36], ims[100]], 2).quantize(240, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/headbutt.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*80)[:len(q)], loop=0)
if __name__ == '__main__' and sys.argv[1:] == ['write']:       # each model's own file, with the motions made for it before
    same = lambda src, d, new: [(s.name, src.data[s.start:s.start+s.size]) for s in src.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in new]
    for hd in (False, True):
        r, f = Leap(hd=hd), Fiend(hd); fr = make(r, f); x = '_HD' if hd else ''; old = (H/f'shadow_lord/out/shadow_lord_custom{x}.DAT').read_bytes(); d = lord_clip(r, fr, old)[0]; p = Path('out')/f'shadow_lord_custom{x}.DAT'; p.write_bytes(d); print(p, len(d), 'everything else unchanged:', same(r, d, ('jmp', 'hrn', 'lep', 'spn', 'hdb')))
        old = (H/f'ifrit/out/ifrit_custom{x}.DAT').read_bytes(); d = fiend_clip(f, fr, old)[0]; p = Path('out')/f'ifrit_custom{x}.DAT'; p.write_bytes(d); print(p, len(d), 'everything else unchanged:', same(f, d, ('tnt', 'hdb')))
