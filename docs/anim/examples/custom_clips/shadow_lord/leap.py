"""Run into a leap and land, as one unbroken movement: his run (titan_run) sinks through its last strides, the left foot plants far
ahead and he vaults over it into a long bound, the sword goes up into both hands behind his head, he lands on the right foot, and the speed
carries him through one more step as the blade comes down into the ground in front of him. Then the left hand lets go and he rises.
leap.py [sheet|close|check|gif|write]
The body and arms run on single smooth curves through the whole move, so nothing stops or restarts between the parts; only the legs know
about the ground. The clip stays on the spot: the floor passes under him (floor_x) and slows to a stop after the landing."""
import jump
from titan_run import *
from render import Model

SINK, FREE_, PLANT, OFF = 32, 44, 51, 61       # starts to sink, right foot leaves (end of the run clip), last left step, take-off
LAND, STEP2, DRAG, REST, END = 95, 101, 119, 134, 156      # right foot, left foot, right foot leaves and comes up beside, idle
GR = 8*jump.RISE/(jump.LAND-jump.OFF)**2       # the pull downwards of his standing jump
FLY, BRAKE = .36, 17                   # floor speed in the leap; ticks to come to rest
BODY = (2, 22, 23, 69, 70, 27, 29, 30, 33, 50, 52, 53, 56, 4, 5, 8, 10, 13, 14, 17, 19)
FEET = (4, 5, 13, 14)
UPPER, ON_CHEST = (2, 22, 23), (69, 70, 27, 29, 30, 33, 50, 52, 53, 56)
L_ARM, R_ARM = dict(thigh=52, shin=53, foot=56), dict(thigh=29, shin=30, foot=33)
TAKE, HOLD, HIT, LET, DONE = 63, 78, 101, 122, 144       # the left hand goes for the hilt, has it, the blade hits, lets go, arms back to normal
HELD = np.array([.25, 0, -.13])         # the middle of the hilt in his right hand
RIGHT = 1.30                           # how far ahead the right foot comes down
BITE = .40                             # how deep the edge goes into the ground
# the hilt in the right hand's own axes (direction to the blade, direction of the cutting edge), where the left hand goes on it, and how a fist holds it
HILT = np.array([.374, .879, .301]); EDGE = np.array([.927, -.34, -.16]); GRIP_L = np.array([.05, -.50, -.30]); FIST_L, AXIS_L = np.array([.36, .02, .11]), np.array([.374, .879, -.301])


class Leap(Titan):
    dy = bend = 0
    def extra(self, u): return super().extra(u)+[0, self.dy, 0]

    def style(self, D, u):
        super().style(D, u)
        for j in (23,)+ON_CHEST: D[j] = M(0, 0, self.bend) @ D[j]
        D[22] = M(0, 0, self.bend*.6) @ D[22]; D[70] = M(0, 0, -self.bend*.7) @ D[70]


def com(r, T): return sum(m*(T[j]+.4*(T[KID[j]]-T[j]) if j in KID else T[j]) for j, m in MASS.items())/sum(MASS.values())
def turns(r, f): return {j: f[2]['W'][j] @ r.R[j].T for j in BODY}


def floor_x(t):
    a = SPEED*min(t, PLANT)+(SPEED+FLY)/2*min(max(t-PLANT, 0), OFF-PLANT)+FLY*min(max(t-OFF, 0), LAND-OFF)
    return a+FLY*BRAKE/2.5*(1-(1-min(max(t-LAND, 0), BRAKE)/BRAKE)**2.5)


def body(r, D, root, g):
    """A whole pose from bone turns and where the hips are."""
    D = dict(D); D[3] = D[12] = D[21] = np.eye(3)
    for h, (drv, k) in FOLLOW.items(): D[h] = D[r.par[h]] @ part(D[r.par[h]].T @ D[drv], k)
    for G_ in (R_LEG, L_LEG): D[G_['dead']] = D[G_['shin']]; D[G_['cap']] = D[G_['thigh']] @ part(D[G_['thigh']].T @ D[G_['shin']], .4)
    return r.solve(D, {j: r.P[2]+root+D[2] @ (r.P[j]-r.P[2]) for j in (2, 3, 12, 21)}, g, {'stretch': 0})


class Curves:
    """One smooth curve per bone through (tick, turns) keys, starting at the speed it already has."""
    def __init__(self, keys, before=None, after=None, joints=None, kb=1., ka=.35):
        self.k = {}
        for j in joints or keys[0][1]:
            q = [np.array(quat(k[1][j])) for k in keys]
            for i in range(1, len(q)): q[i] = q[i]*(1 if q[i] @ q[i-1] >= 0 else -1)
            near = lambda m, a: (lambda x: x*(1 if x @ a >= 0 else -1))(np.array(quat(m)))
            self.k[j] = ([(k[0], x) for k, x in zip(keys, q)], kb*(q[0]-near(before[j], q[0])) if before else q[0]*0, ka*(near(after[j], q[-1])-q[-1]) if after else q[0]*0)

    def at(self, t): return {j: qmat(tuple(n(spline(k, t, a, b)))) for j, (k, a, b) in self.k.items()}


def ctl(lean, twist, tilt, rc, ra, rf, rh, lc, la, lf, lh):
    """Torso lean spread over hips, waist and chest; the head keeps looking ahead."""
    p, w, c = lean; a = sum(lean)
    return dict(pelvis=(tilt*.4, twist*.3, p), waist=(tilt*.3, twist*.3, w), chest=(tilt*.3, twist*.4, c), neck=(0, -twist*.45, -.36*a), head=(-tilt*.6, -twist*.35, -.26*a),
                r_clav=rc, r_arm=ra, r_fore=(0, 0, rf), r_hand=rh, l_clav=lc, l_arm=la, l_fore=(0, 0, lf), l_hand=(0, 0, lh))


ACT = [  # tick, (hips, waist, chest) lean, twist to his right, tilt; right collar, arm, elbow, hand; left collar, arm, elbow, hand
    (52, (4, 5, 2), 13, 3, (3, 0, 8), (-30, 10, 32), -26, (0, 18, -16), (-4, 0, 6), (24, 0, 46), -20, 8),
    (57, (15, 14, 7), 6, 4, (2, 0, 6), (-30, 14, 22), -24, (0, 16, -14), (-2, 0, 4), (24, 0, 32), -26, 12),
    (64, (10, 0, -5), -7, -2, (-6, 0, -6), (-46, 28, -14), -14, (0, 10, 6), (8, 0, -8), (36, 0, -40), -26, 12),
    (72, (12, -3, -9), -8, -4, (-9, 0, -8), (-62, 36, -32), -16, (0, 10, 12), (10, 0, -10), (54, 0, -58), -24, 2),
    (81, (8, -10, -15), -4, 0, (-8, 0, -5), (-74, 40, -24), -20, (0, 14, 8), (9, 0, -6), (64, 0, -40), -30, -8),
    (87, (6, -14, -20), -3, 0, (-7, 0, -1), (-78, 38, -8), -18, (0, 16, 4), (8, 0, -2), (66, 0, -24), -28, -12),
    (91, (9, -7, -10), -2, 0, (-5, 0, 0), (-72, 34, 0), -18, (0, 17, 2), (6, 0, -1), (58, 0, -20), -26, -12),
    (95, (18, 10, 5), 2, 0, (-1, 0, 4), (-60, 28, 8), -20, (0, 19, -2), (2, 0, 4), (42, 0, -14), -20, -8),
    (98, (29, 26, 15), 5, 1, (1, 0, 9), (-50, 22, 14), -24, (0, 21, -6), (0, 0, 9), (30, 0, -10), -16, -2),
    (101, (37, 36, 23), 7, 1, (2, 0, 10), (-42, 18, 18), -28, (0, 22, -10), (0, 0, 10), (22, 0, -8), -12, 2),
    (105, (42, 40, 26), 8, 0, (3, 0, 11), (-38, 15, 22), -30, (0, 23, -13), (0, 0, 11), (15, 0, -5), -10, 6),
    (111, (37, 33, 17), 6, -1, (1, 0, 5), (-36, 14, 22), -30, (0, 23, -13), (0, 0, 6), (15, 0, -5), -10, 6),
    (119, (36, 34, 20), 4, -2, (2, 0, 7), (-34, 13, 20), -28, (0, 21, -12), (0, 0, 8), (14, 0, -3), -10, 6),
    (130, (18, 16, 7), 1, -2, (1, 0, 2), (-22, 9, 14), -20, (0, 14, -8), (0, 0, 2), (11, 0, 0), -10, 4),
    (144, (3, 2, 0), -2, 0, (0, 0, 0), (-6, 2, 3), -6, (0, 4, -2), (0, 0, 0), (4, 0, 0), -4, 0),
    (END, (0, 0, 0), 0, 0, (0, 0, 0), (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), (0, 0, 0), 0, 0)]


def build(r):
    P = r.P; fist, hand = r.fingers('ma10', 36, .85), lambda k: r.fingers('1tl0', 0, k)
    raw = lambda t: Titan.frame(r, t/LEN, fist)
    def run(t):                        # his run, sinking and leaning in over the last strides
        k = max(0, t-SINK); r.dy = .19*(k/12)**2*(3-2*min(k/12, 1)) if k < 12 else .19; r.bend = 6*(k/12)**2 if k > 0 else 0
        f = Leap.frame(r, t/LEN, fist); r.dy = r.bend = 0; return f
    fr = [run(t) for t in range(FREE_+1)]; A, A0 = turns(r, fr[-1]), turns(r, fr[-2])
    rel = lambda D: {**{j: D[j] for j in UPPER}, **{j: D[23].T @ D[j] for j in ON_CHEST}}
    up = Curves([(FREE_, rel(A))]+[(k[0], rel(turns(r, r.pose({c: np.array(v, float) for c, v in ctl(*k[1:]).items()})))) for k in ACT], before=rel(A0))
    def torso(t):
        D = up.at(t); return {**{j: D[j] for j in UPPER}, **{j: D[23] @ D[j] for j in ON_CHEST}}
    y = lambda t: fr[t][2]['T'][2]-P[2]
    V = GR*(LAND-OFF)/2; v = y(FREE_)-y(FREE_-1); zR, zL = raw(LEN)[2]['T'][10][2], raw(LEN+LEN//2)[2]['T'][19][2]
    push = [(FREE_, y(FREE_)), (PLANT, np.array([-.10, .46, .04])), (55.5, np.array([.0, 1.04, .05])), (OFF, np.array([.08, .47, .02]))]
    sink = [(LAND, np.array([-.10, .20, -.04])), (98, np.array([.02, 1.10, -.02])), (HIT, np.array([.14, 1.44, .0])), (105, np.array([.22, 1.62, .02])), (111, np.array([.15, 1.40, .02])), (119, np.array([.17, 1.42, 0])), (127, np.array([.10, .85, 0])), (135, np.array([.04, .34, 0])), (145, np.array([0, .05, 0])), (END, np.zeros(3))]
    far = lambda t: floor_x(END)-floor_x(t)
    def planted(L, ball, roll, D, root, knee=0, flat=1., yaw=0):
        """Leg down to a foot fixed on the floor; roll + lifts the heel, - lifts the toes."""
        fwd = P[L['toe']]-P[L['foot']]; ya = math.atan2(fwd[2], fwd[0]); ax = np.array([-math.sin(ya), 0, math.cos(ya)])*roll; Df = M(0, yaw, 0) @ M(*ax)
        hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2]); inf = {}
        back = P[L['foot']]-P[L['toe']]-n(np.array([fwd[0], 0, fwd[2]]))*.22; back[1] = 0; heel = back-Df @ back if roll < 0 else np.zeros(3)      # toes up: he turns about the heel
        Dt, Ds, _ = r.leg(L, hip, ball+heel+Df @ (P[L['foot']]-P[L['toe']]), M(0, knee+yaw, 0), inf)
        return {L['thigh']: Dt, L['shin']: Ds, L['foot']: Df, L['toe']: M(0, yaw, 0) @ M(*(ax*(1-flat))) if roll >= 0 else Df}, inf['stretch']
    def hips(t):
        return spline(push, t, v, np.array([.0, -V, 0])) if t <= OFF else spline(sink, t, np.array([.02, V, 0]), np.zeros(3))
    c1 = lambda keys, t: float(curve(keys, t)[0])
    bL = np.array([1.95, P[19][1], zL])
    def left1(t): return planted(L_LEG, bL-[floor_x(t)-floor_x(PLANT), 0, 0], c1([(PLANT, -14), (PLANT+3, 0), (56, 3), (OFF, 66)], t), torso(t), hips(t), -4)
    def right(t): return planted(R_LEG, np.array([RIGHT-(floor_x(t)-floor_x(LAND)), P[10][1], zR+(P[10][2]-zR)*.9]), c1([(LAND, -14), (LAND+3, 0), (LAND+5, 8), (HIT+3, 44), (DRAG, 54)], t), torso(t), hips(t), 6, yaw=c1([(LAND, 0), (LAND+9, 12)], t))
    def left2(t): return planted(L_LEG, P[19]+[far(t), 0, 0], c1([(STEP2, -12), (STEP2+3, 0)], t), torso(t), hips(t), c1([(STEP2, -8), (107, -16), (142, 0)], t))
    def right2(t): return planted(R_LEG, P[10]+[far(t), 0, 0], c1([(REST, 16), (REST+5, 0)], t), torso(t), hips(t), c1([(REST, 4), (146, 0)], t))
    def ang(L, th, kn, tip, out=4):    # thigh forward, knee bend, toes tipped down
        t0, k0 = r.angles(L, P); s = -1 if L is R_LEG else 1
        return {L['thigh']: M(out*s, 0, 0) @ M(0, 0, t0-th), L['shin']: M(out*s*.6, 0, 0) @ M(0, 0, (t0-k0)-(th-kn)), L['foot']: M(0, 0, kn-th+tip), L['toe']: M(0, 0, kn-th+tip*1.3)}
    legR, legL = (4, 5, 8, 10), (13, 14, 17, 19); S = lambda t, js: {j: turns(r, raw(t))[j] for j in js}
    # each leg: smooth free swings between the steps
    freeR = Curves([(FREE_, A), (48, S(48, legR)), (53, S(52.5, legR)), (57, ang(R_LEG, 50, 124, -6)), (63, ang(R_LEG, 84, 110, 0)), (72, ang(R_LEG, 80, 100, 18)), (81, ang(R_LEG, 56, 98, 24)), (89, ang(R_LEG, 50, 52, 2)), (LAND, right(LAND)[0])], A0, right(LAND+1)[0], legR)
    freeL = Curves([(FREE_, A), (48, ang(L_LEG, 50, 52, 2)), (PLANT, left1(PLANT)[0])], A0, left1(PLANT+1)[0], legL)
    flyL = Curves([(OFF, left1(OFF)[0]), (64.5, ang(L_LEG, -40, 14, 52)), (71, ang(L_LEG, -46, 50, 48)), (80, ang(L_LEG, -36, 96, 42)), (90, ang(L_LEG, -12, 104, 34)), (96.5, ang(L_LEG, 56, 116, 0)), (STEP2, left2(STEP2)[0])], left1(OFF-1)[0], left2(STEP2+1)[0], legL, kb=.3)
    def dragR(t):                      # the back foot comes up beside him low over the floor, led by the knee
        u = (t-DRAG)/(REST-DRAG); e = u*u*u*(10-15*u+6*u*u); a = np.array([RIGHT-(floor_x(DRAG)-floor_x(LAND)), P[10][1], zR+(P[10][2]-zR)*.9])
        ball = a*(1-e)+P[10]*e-[0, .24*math.sin(math.pi*u**.8)**2, 0]
        return planted(R_LEG, ball, c1([(DRAG, 54), (DRAG+4, 60), (REST, 16)], t), torso(t), hips(t), 6-2*e, flat=1-.8*math.sin(math.pi*u)**2, yaw=12*(1-e))
    out = []
    def legs(t):
        a, s1 = (freeR.at(t), 0) if t < LAND else right(t) if t <= DRAG else dragR(t) if t < REST else right2(t)
        b, s2 = (freeL.at(t), 0) if t < PLANT else left1(t) if t <= OFF else (flyL.at(t), 0) if t < STEP2 else left2(t)
        return {**a, **b}, max(s1, s2)
    fing = lambda t: {j: qmat(X.quat_nlerp(quat(fist[j]), quat(hand(c1([(66, 1), (LET, .8), (DONE, .2), (END, 0)], t))[j]), c1([(56, 0), (66, 1), (71, 1), (HOLD-1, 0), (LET, 0), (LET+7, 1)], t))) for j in fist}
    # both hands: hilt position from between the shoulders (ahead, down, to his left) and how far the blade has swung (0 straight up, 90 straight ahead)
    HANDS = [(TAKE, (.75, -1.0, -.75), 20), (71, (.45, -1.75, -.35), -8), (80, (.05, -1.84, -.12), -70), (86, (-.05, -1.74, -.08), -106), (91, (.42, -1.84, -.08), -66), (95, (1.46, -1.42, -.12), 0), (98, (1.92, -.52, -.20), 58), (HIT, (1.56, .92, -.30), 114), (105, (1.10, 1.42, -.34), 112), (112, (1.20, 1.28, -.34), 116), (LET, (1.20, 1.34, -.34), 114), (DONE, (.95, .85, -.5), 112)]
    path = lambda t: spline([(k[0], np.array([*k[1], k[2]/60])) for k in HANDS], t, np.zeros(4), np.zeros(4))
    wv = Model(r.data, r.secs); wv = (lambda p: (p[wv.wep]-P[33]) @ r.R[33])(wv.skin(world(r.joints, r.clips['idl0'], 0))[0])      # sword points in the hand's axes
    frame3 = lambda a, b: (lambda a, b: np.stack([a, b, np.cross(a, b)], 1))(n(a), n(b-n(a)*(b @ n(a))))
    def sword(th): a = math.radians(th); return frame3(np.array([math.sin(a), -math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])) @ frame3(HILT, EDGE).T
    def two_hands(t, f, D):
        T = f[2]['T']; q = path(t); mid = (T[29]+T[52])/2+q[:3]; th = q[3]*60
        if t >= HIT-3:                 # the edge stops in the ground
            deep = lambda a: float((mid[1]+((wv-HELD) @ sword(a).T)[:, 1]).max()); lim = BITE*c1([(HIT-1, .5), (105, 1), (112, .9), (LET, .8), (LET+7, -.3)], t); lo_, hi_ = th-60, th
            if deep(th) > lim:
                for _ in range(24): a = (lo_+hi_)/2; lo_, hi_ = (a, hi_) if deep(a) <= lim else (lo_, a)
                th = lo_
        W = sword(th); fist_r = mid-W @ HELD; D = dict(D)
        def reach(A, wrist, side):
            a_, b_, c_ = A['thigh'], A['shin'], A['foot']; l0 = n(P[c_]-P[a_]); p0 = P[b_]-P[a_]; p0 = p0-l0*(p0 @ l0); ln_ = n(wrist-T[a_]); want = np.array([.1, .45, side*1.]); want = want-ln_*(want @ ln_)
            return r.leg(A, T[a_], wrist, turn(p0, want), {})[:2]
        D[29], D[30] = reach(R_ARM, fist_r, -1); D[33] = W @ r.R[33].T
        u, g_ = W @ HILT, fist_r+W @ GRIP_L; elbow = T[53]
        for _ in range(4):
            WL = frame3(u, g_-elbow) @ frame3(AXIS_L, np.array([1., 0, 0])).T; wrist = g_-WL @ FIST_L; D[52], D[53] = reach(L_ARM, wrist, 1); elbow = T[52]+D[52] @ (P[53]-P[52])
        D[56] = WL @ r.R[56].T; miss = [np.linalg.norm(T[a]+D[a] @ (P[b]-P[a])+D[b] @ (P[c]-P[b])-w_) for (a, b, c), w_ in (((29, 30, 33), fist_r), ((52, 53, 56), wrist))]
        bend = [math.degrees(math.acos(np.clip((np.trace(D[a].T @ D[b])-1)/2, -1, 1))) for a, b in ((30, 33), (53, 56))]
        return D, dict(miss=miss, bend=bend, th=th)
    def pose(t, root):
        D = torso(t); L, st = legs(t); D.update(L); g = fing(t); f = body(r, D, root, g)
        for G_, spans in ((R_LEG, ((FREE_, LAND),)), (L_LEG, ((FREE_, PLANT), (OFF, STEP2)))):       # a swinging foot clears the floor
            for a, b in spans:
                if a < t < b:
                    T = f[2]['T']; ball, tip = T[G_['toe']], P[G_['toe']]-P[G_['foot']]; tip = n(np.array([tip[0], 0, tip[2]]))*.5
                    an = P[G_['foot']]; heel = np.array([an[0], P[G_['toe']][1], an[2]])-tip*.6-an; low = max(ball[1], (ball+D[G_['toe']] @ tip)[1], (T[G_['foot']]+D[G_['foot']] @ heel)[1])-P[G_['toe']][1]+.10; k = .10; up_ = k*math.log1p(math.exp(min(low/k, 50)))*c1([(0, 0), (4, 1)], min(t-a, b-t))
                    if up_ > .002:
                        h_, k_, a_ = (G_[x] for x in ('thigh', 'shin', 'foot')); goal = T[a_]-[0, up_, 0]; l0 = n(P[a_]-P[h_]); p0 = P[k_]-P[h_]; now = T[k_]-T[h_]
                        aim = lambda to: r.leg(G_, T[h_], to, turn(p0-l0*(p0 @ l0), now-n(to-T[h_])*(now @ n(to-T[h_]))), {})[:2]      # the knee keeps pointing where it was
                        (t0_, s0_), (t1_, s1_) = aim(T[a_]), aim(goal); D[h_], D[k_] = t1_ @ t0_.T @ D[h_], s1_ @ s0_.T @ D[k_]; f = body(r, D, root, g)
        w = c1([(TAKE, 0), (HOLD, 1), (LET, 1), (DONE, 0)], t)
        if w > 0:
            E, inf = two_hands(t, f, D)
            for j in (29, 30, 33, 52, 53, 56): D[j] = qmat(X.quat_nlerp(quat(D[j]), quat(E[j]), w))
            f = body(r, D, root, g); f[2]['two'] = dict(inf, w=w)
        f[2]['stretch'] = st; return f
    for t in range(FREE_+1, OFF+1): fr.append(pose(t, hips(t)))
    last, first = com(r, fr[-1][2]['T']), com(r, pose(LAND, hips(LAND))[2]['T']); N_ = LAND-OFF
    for t in range(OFF+1, LAND):       # in the air his weight stays on one falling arc
        u = (t-OFF)/N_; want = last*(1-u)+first*u; want[1] -= GR*N_*N_*u*(1-u)/2; root = np.zeros(3)
        for _ in range(2): f = pose(t, root); root = root+want-com(r, f[2]['T'])
        fr.append(f)
    return fr+[pose(t, hips(t)) for t in range(LAND, END+1)]


FAST = 142                             # length it is played at: the 156 ticks above, 10% faster


def faster(fr, n=FAST):
    out = []
    for i in range(n+1):
        x = i*(len(fr)-1)/n; k = min(int(x), len(fr)-2); u = x-k; a, b = fr[k], fr[k+1]
        out.append(({j: qmat(X.quat_nlerp(quat(a[0][j]), quat(b[0][j]), u)) for j in a[0]}, {j: a[1][j]*(1-u)+b[1][j]*u for j in a[1]}))
    return out


def clip(r, name='lep0', data=None, fast=False):
    data = r.data if data is None else data; fr = build(r)
    if fast: fr = faster(fr)
    data = inject(data, X.parse_sections(data), name, r.entries([f[:2] for f in fr]), len(fr), 1.0)
    return data, X.parse_animation(data, next(s for s in X.parse_sections(data) if s.type_code == 0x2B and s.name.startswith(name))), fr


if __name__ == '__main__' and sys.argv[1:2] == ['close']:
    from render import *
    r = Leap(); _, c, fr = clip(r); m = Model(r.data, r.secs); ims = []
    for y in (-90, -30, -150):
        for t in map(int, sys.argv[2].split(',')):
            g = world(r.joints, c, t); q = g[2].translation; ims.append(shot(m, g, y, size=(330, 330), target=(q[0]+(.8 if len(sys.argv) > 3 else 0), q[1]-.3, 0), dist=float((sys.argv+[13])[3]), pitch=2, scroll=floor_x(t), label=f't{t}'))
    sheet(ims, len(ims)//3).save('out/_c.png')
if __name__ == '__main__' and sys.argv[1:] in ([], ['sheet']):
    from render import *
    r = Leap(); _, c, fr = clip(r); m = Model(r.data, r.secs); ims = []
    print('knee stretch', [(i, round(f[2]['stretch'], 3)) for i, f in enumerate(fr) if f[2]['stretch'] > .02])
    ts = [40, 44, 48, 51, 53, 55, 58, 61, 65, 70, 76, 82, 88, 92, 95, 98, 100, 102, 104, 108, 112, 118, 124, 132, 156]
    for y in (-90, -30):
        for t in ts:
            g = world(r.joints, c, t); p, _ = m.skin(g)
            ims.append(shot(m, g, y, size=(230, 290), target=(0, -4.6, 0), dist=22, pitch=2, scroll=floor_x(t), label=f't{t} b{-p[~m.wep][:,1].max():.2f} s{-p[m.wep][:,1].max():.2f}'))
    sheet(ims[:13]+ims[25:38]+ims[12:25]+ims[37:50], 13).save('out/leap_sheet.png')


def gif_frame(t, cache={}):
    from render import Model, shot, sheet
    if not cache:
        h = Leap(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h, fast=True)[1])
    g = world(cache['r'].joints, cache['c'], t); return sheet([shot(cache['m'], g, y, size=(400, 420), target=(.8, -5.3, 0), dist=27, pitch=2, scroll=floor_x(t*END/FAST)) for y in (-28, -90)], 2)


if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from render import sheet
    from multiprocessing import Pool
    with Pool(4) as pool: ims = pool.map(gif_frame, range(0, FAST+1), chunksize=6)
    ims += [ims[-1]]*12; pal = sheet([ims[0], ims[66], ims[102]], 3).quantize(224, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/shadow_lord_leap_slam_fast.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*80)[:len(q)], loop=0)
if __name__ == '__main__' and sys.argv[1:] == ['check']:
    import render, smooth
    r = Leap(); _, c, fr = clip(r); m = render.Model(r.data, r.secs); lo = []; sw = []; feet = []
    CAPS = [(4, 5), (5, 8), (13, 14), (14, 17), (22, 23), (23, 69), (52, 53), (53, 55)]; near = []
    for t in range(END+1):
        g = world(r.joints, c, t); p, _ = m.skin(g); T = np.array([x.translation for x in g]); w = p[m.wep].reshape(-1, 3, 3).mean(1); lo.append(p[~m.wep][:, 1].max()); sw.append(p[m.wep][:, 1].max()); feet.append(T[[10, 19]])
        for a, b in CAPS:
            d = T[b]-T[a]; u = np.clip((w-T[a]) @ d/(d @ d), 0, 1); near.append((float(np.linalg.norm(w-T[a]-u[:, None]*d, axis=1).min()), (a, b), t))
    feet = np.array(feet); i = lambda a: (round(float(max(a)), 3), int(np.argmax(a)))
    print('body below .06', [(t, round(float(x), 2)) for t, x in enumerate(lo) if x > .06], 'body lowest', i(lo), 'sword lowest', i(sw), 'sword closest to a bone', min(near), 'airborne ticks', [[t for t in range(a, b) if lo[t] < -.03][::k] for a, b, k in ((OFF-1, LAND+2, 99),)])
    W_ = feet[:, :, 0]+np.array([floor_x(t) for t in range(END+1)])[:, None]
    for k, i0, i1, lab in ((1, PLANT+1, OFF-1, 'left, last step'), (0, LAND+1, DRAG-1, 'right, landing'), (1, STEP2+1, END, 'left, after'), (0, REST+1, END, 'right, at rest')): print('  planted foot slips on the floor:', lab, np.ptp(W_[i0:i1+1, k]).round(3), 'height', np.ptp(feet[i0:i1+1, k, 1]).round(3))
    hipx = np.array([f[2]['T'][2][0] for f in fr])+np.array([floor_x(t) for t in range(END+1)]); print('forward speed every 6 ticks', np.diff(hipx)[::6].round(2).tolist()); print('hands', [(t, [round(float(x), 2) for x in f[2]['two']['miss']], [round(x) for x in f[2]['two']['bend']], round(f[2]['two']['th'])) for t, f in enumerate(fr) if 'two' in f[2] and t % 4 == 0]); print('leg stretch', [(i, round(float(f[2]['stretch']), 2)) for i, f in enumerate(fr) if f[2]['stretch'] > .02])
    print('own weight on one arc', [round(float(np.abs(np.diff([com(r, f[2]['T'])[1] for f in fr[a:b+1]], 2)-GR).max()), 4) for a, b in ((OFF, LAND),)])
    print('end vs idle deg', max(2*math.degrees(math.acos(min(1, abs(sum(x*y for x, y in zip(a.rotation, b.rotation)))))) for a, b in zip(world(r.joints, c, END), world(r.joints, r.clips['idl0'], 0))))
    print('start vs run deg', max(2*math.degrees(math.acos(min(1, abs(sum(x*y for x, y in zip(a.rotation, b.rotation)))))) for a, b in zip(world(r.joints, c, 0), world(r.joints, G.clip(Titan())[1], 0))))
    l, w, p = smooth.measure(r, c, False)
    for k in np.argsort(-l.max(1))[:10]: print('  jolt', l[k].max().round(1), 'tick', k+1, 'bone', int(l[k].argmax()))
    print('  position jolts', [(int(k+1), p[k].max().round(3), int(p[k].argmax())) for k in np.argsort(-p.max(1))[:6]])
if __name__ == '__main__' and sys.argv[1:] == ['write']:       # every motion to keep, in one DAT
    for hd in (False, True):
        q = Leap(hd=hd); d = jump.clip(q)[0]; d = G.clip(Titan(hd=hd), 'hrn0', d)[0]; d = clip(q, data=d, fast=True)[0]
        f = Path('out')/('shadow_lord_custom_HD.DAT' if hd else 'shadow_lord_custom.DAT'); f.write_bytes(d)
        print(f, len(d), 'everything else unchanged:', [(s.name, q.data[s.start:s.start+s.size]) for s in q.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in ('jmp', 'hrn', 'lep')])
if __name__ == '__main__' and sys.argv[1:] == ['legs']:        # thigh and knee angles, tick by tick, to spot kinks
    r = Leap(); fr = build(r)
    for L, nm in ((R_LEG, 'right'), (L_LEG, 'left')):
        a = np.array([r.angles(L, f[2]['T']) for f in fr]).round(0).astype(int)
        for lo_, hi_ in ((44, 66), (88, 142)): print(nm, lo_, 'thigh', a[lo_:hi_, 0].tolist(), '\n      knee', a[lo_:hi_, 1].tolist())
