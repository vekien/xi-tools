"""The Shadow Lord against Ifrit, big sword against fists. Ifrit beats his chest, bounds in under a swing, and lands an uppercut, a hook and a two-fisted smash;
the Shadow Lord cuts him away, charges and chops; Ifrit catches the arm, throws it aside and kicks him off with both feet. They face off and are back where they began, so it loops.
Two clips (both fgt0) made together: start both at once, face to face, GAP apart.      fight.py [sheet [ticks] [yaws] [x,y,z] [dist] [cols] [name]|check|gif|write]
Stage = the Shadow Lord's own space (he faces +x, y is down, his left is +z). The Shadow Lord is worked out first; at every blow Ifrit is then put where his fist
(or feet, or the blade that cuts him) really touches."""
import smash as SM
from smash import *
GAP, END = 7.5, 252
UPB = np.array([0, -1., 0])


# ================================================================ The Shadow Lord
# arms: where the upper arm, forearm and blade point, seen from his chest (ahead, down, left)
def A(ru, rf, bl, lu, lf): return dict(ru=ru, rf=rf, blade=bl, lu=lu, lf=lf)


GUARD_L = ((.25, .72, .62), (.86, .10, -.10))
LORD = [  # tick; hips (ahead, down, left); lean of hips, waist, chest; twist to his right; tilt to his right; nod; look to his right; arms
    (9, (.05, .16, -.08), (4, 5, 4), 6, 2, 2, 0, A((-.35, .80, -.55), (.20, .92, -.35), (.60, .65, -.45), (-.15, .86, .50), (.45, .86, .20))),
    (18, (.22, .42, -.05), (2, -4, -8), 24, 4, -8, -4, A((-.50, .30, -.82), (.05, .25, -.97), (.30, .10, -.95), (.10, .75, .66), (.70, .55, .30))),
    (26, (.20, .34, .0), (-4, -10, -13), 4, 0, -20, 0, A((-.10, -.10, -.99), (.10, -.80, -.55), (-.05, -.85, -.50), (-.15, .35, .92), (.35, .10, .93))),
    (33, (.28, .56, .0), (10, 8, 5), 10, 0, 4, 0, A((.05, .45, -.89), (.72, -.35, -.60), (.80, -.55, -.10), *GUARD_L)),
    (40, (.30, .66, -.05), (13, 10, 7), 22, 4, 6, -6, A((-.25, .30, -.92), (.30, -.62, -.72), (-.05, -.90, -.40), *GUARD_L)),
    (46, (.34, .70, -.14), (8, 4, 0), 50, 8, 4, -14, A((-.55, .12, -.82), (-.35, -.42, -.84), (-.75, -.50, -.42), (.55, .60, .55), (.90, .10, -.30))),
    (50, (.72, .76, -.05), (16, 13, 8), 30, 6, 6, -8, A((-.15, .16, -.97), (.10, -.05, -.99), (-.30, -.15, -.94), (.35, .60, .70), (.70, .25, .40))),
    (53, (1.08, .82, .04), (22, 18, 12), -4, 0, 8, 0, A((.62, .20, -.75), (.88, -.10, -.47), (.83, -.20, -.52), (.0, .55, .83), (.35, .40, .80))),
    (56, (1.24, .84, .12), (24, 20, 13), -34, -6, 8, 10, A((.86, .24, -.20), (.86, -.08, .48), (.50, -.20, .85), (-.30, .50, .80), (.10, .45, .88))),
    (61, (1.26, .78, .18), (22, 18, 12), -52, -8, 6, 24, A((.78, .30, .30), (.35, .16, .92), (-.30, .0, .95), (-.45, .50, .74), (-.10, .55, .82))),
    # uppercut on the jaw at 66
    (66, (1.18, .66, .16), (17, 13, 7), -42, -4, -2, 20, A((.70, .40, .30), (.45, .25, .85), (-.10, .10, .98), (-.40, .55, .72), (.05, .60, .80))),
    (69, (.95, .46, .06), (-6, -14, -20), -12, 10, -46, 4, A((.35, .05, -.90), (.50, -.15, -.80), (.45, -.80, -.25), (-.15, .10, .98), (.40, -.25, .88))),
    (74, (.52, .44, -.10), (-9, -15, -17), 14, 12, -30, -8, A((-.20, .15, -.96), (.35, -.30, -.88), (.20, -.75, -.60), (.05, .30, .95), (.60, -.05, .80))),
    (79, (.26, .58, -.10), (6, 4, 2), 12, 4, 4, -4, A((-.10, .45, -.88), (.62, -.10, -.78), (.55, -.60, -.55), *GUARD_L)),
    # hook in the right ribs at 83
    (83, (.22, .62, -.06), (10, 8, 5), 6, 6, 8, 2, A((-.10, .35, -.92), (.55, -.10, -.82), (.50, -.50, -.70), *GUARD_L)),
    (86, (.02, .82, .30), (16, 20, 20), -14, 30, 16, 14, A((.10, .55, -.82), (.62, .50, -.60), (.80, -.25, -.55), (.10, .40, .91), (.55, .35, .75))),
    (92, (-.10, .80, .22), (18, 19, 16), -10, 14, 4, 6, A((.05, .70, -.70), (.55, .40, -.72), (.45, -.30, -.84), (.30, .60, .74), (.80, .20, .30))),
    # both fists on his head at 97
    (97, (-.04, .82, .14), (16, 16, 12), -6, 4, 2, 4, A((.0, .65, -.76), (.45, .40, -.80), (.40, -.25, -.88), (.30, .62, .72), (.82, .20, .25))),
    (100, (.10, 1.18, .12), (34, 34, 28), 8, -2, 36, -2, A((-.10, .65, -.76), (.25, .45, -.86), (.20, -.35, -.91), (.10, .60, .78), (.45, .70, .50))),
    (104, (.16, 1.12, .06), (30, 28, 20), 36, 6, 14, -14, A((-.45, .35, -.82), (-.15, .15, -.98), (-.40, -.25, -.88), (.30, .60, .74), (.80, .40, .40))),
    # the cut that catches him at 108, from low on his left to high on his right
    (107, (.44, .92, .10), (20, 16, 9), 18, 4, 2, -8, A((.45, .35, -.82), (.72, .20, -.66), (.45, -.05, -.89), (.0, .50, .86), (.45, .45, .77))),
    (109, (.66, .76, .10), (12, 7, 2), -10, 0, -4, 0, A((.86, .05, -.45), (.98, -.10, .05), (.90, -.22, .30), (-.25, .40, .88), (.10, .40, .90))),
    (112, (.76, .62, .10), (6, 0, -5), -38, -6, -6, 12, A((.80, -.22, .30), (.62, -.45, .62), (.10, -.65, .75), (-.45, .35, .82), (-.10, .20, .97))),
    (118, (.80, .56, .02), (4, -2, -7), -10, 2, -4, 2, A((.40, -.70, -.55), (.20, -.96, .10), (-.25, -.90, .35), (-.05, .55, .83), (.60, .15, .75))),
    # the charge and the chop at 144
    (126, (1.60, .50, .06), (18, 13, 7), 20, 2, 4, -8, A((-.40, .25, -.88), (.10, -.45, -.88), (-.35, -.75, -.55), (.45, .62, .64), (.92, -.10, -.10))),
    (134, (2.95, .42, -.04), (10, 3, -4), 26, 4, -2, -8, A((-.05, -.60, -.80), (-.25, -.92, -.28), (-.80, -.55, -.20), (.60, .45, .66), (.92, -.30, .10))),
    (139, (3.55, .32, .0), (0, -9, -14), 22, 2, -8, -6, A((.05, -.88, -.46), (-.50, -.85, .10), (-.90, -.15, .40), (.50, .30, .80), (.85, -.40, .30))),
    (144, (4.15, .70, .04), (20, 18, 12), -2, 0, 10, 0, A((.50, -.76, -.42), (.74, -.66, -.05), (.55, -.83, -.05), (-.10, .55, .83), (.40, .45, .80))),
    (147, (4.18, .76, .04), (21, 19, 13), -4, 0, 10, 0, A((.52, -.74, -.42), (.77, -.63, -.02), (.58, -.81, -.05), (.0, .60, .80), (.60, .35, .72))),
    (154, (4.32, .98, .02), (27, 25, 18), -8, -2, 14, 2, A((.46, -.78, -.42), (.62, -.78, .02), (.38, -.92, -.05), (.10, .60, .79), (.75, .30, .60))),
    (160, (4.24, .80, .0), (20, 16, 10), -2, 0, 6, 0, A((.52, -.74, -.42), (.74, -.67, .0), (.50, -.86, -.10), (.05, .55, .83), (.65, .20, .73))),
    (166, (4.08, .52, -.04), (5, -2, -7), 14, 4, -8, -4, A((.72, -.44, -.52), (.88, -.30, -.30), (.45, -.80, -.40), (-.10, .40, .91), (.45, .05, .89))),
    (171, (4.02, .50, -.10), (2, -5, -9), 40, 12, -4, -26, A((-.10, .05, -.99), (.25, .15, -.95), (.10, .10, -.99), (.0, .30, .95), (.45, .0, .90))),
    # both feet in his chest at 177
    (177, (3.98, .52, -.06), (4, -2, -5), 20, 4, 2, -10, A((-.10, .10, -.99), (.35, -.10, -.93), (.30, -.40, -.87), (-.15, .15, .98), (.20, -.10, .97))),
    (180, (3.45, .56, .0), (10, 14, 22), 2, -2, 34, 0, A((.40, .0, -.91), (.62, -.05, -.78), (.45, -.30, -.84), (.72, .0, .69), (.93, -.12, .30))),
    (185, (2.60, .56, .04), (-9, -13, -12), -6, -6, -4, 4, A((.35, -.20, -.91), (.62, -.60, -.50), (.45, -.85, -.25), (.30, -.15, .94), (.60, -.55, .58))),
    (192, (1.62, .62, -.04), (-6, -12, -12), 10, 6, 0, -4, A((-.25, .10, -.96), (.20, -.40, -.89), (.0, -.75, -.66), (-.10, .10, .99), (.30, -.35, .88))),
    (200, (.72, .74, .04), (12, 10, 8), 4, -2, 6, 0, A((-.20, .50, -.84), (.35, .45, -.82), (.45, .10, -.88), (.0, .55, .83), (.60, .30, .74))),
    (209, (.34, .62, -.02), (16, 14, 10), 6, 0, 2, 0, A((-.15, .60, -.78), (.55, .35, -.75), (.75, -.05, -.65), *GUARD_L)),
    (218, (.22, .34, .0), (-3, -9, -13), 2, 0, -22, 0, A((-.10, -.15, -.98), (.12, -.85, -.50), (.0, -.92, -.38), (-.10, .20, .97), (.30, -.45, .84))),
    (226, (.20, .32, .0), (-4, -11, -14), -3, 0, -24, 0, A((-.05, -.22, -.97), (.12, -.90, -.40), (.0, -.95, -.30), (-.05, .12, .99), (.30, -.55, .78))),
    (236, (.12, .22, -.02), (3, 1, -2), 6, 0, 2, 0, A((-.30, .62, -.72), (.25, .72, -.64), (.62, .45, -.62), (-.10, .75, .65), (.50, .72, .45))),
    (END, (0, 0, 0), (0, 0, 0), 0, 0, 0, 0, None)]
# feet: lifts, lands, where (ahead, left), how high
L0, R0_ = (.50, .68), (-.37, -.79)
LFEET = dict(L=[(6, 15, .95, 1.15, .30), (85, 91, .30, 1.35, .22), (113, 121, 2.55, .95, .40), (133, 141, 5.10, 1.05, .45), (180, 187, 2.10, 1.15, .30), (193, 199, .95, 1.10, .25), (238, 247, *L0, .20)],
             R=[(17, 25, -.75, -1.15, .28), (45, 52, 1.55, -1.10, .35), (67, 74, -.85, -1.20, .30), (120, 129, 3.35, -1.05, .42), (178, 184, 2.35, -1.15, .22), (187, 193, .25, -1.15, .28), (201, 208, -.75, -1.10, .22), (229, 238, *R0_, .20)])
LAGS = {23: 0, 22: 0, 2: 0, 69: .3, 70: .7, 27: .1, 29: .1, 30: .4, 33: .9, 50: .4, 52: .5, 53: 1.1, 56: 1.6}


class Lord:
    def __init__(self, r):
        self.r = r; P = r.P; W0 = world(r.joints, r.clips['idl0'], 0); sk = Model(r.data, r.secs); sw = sk.skin(W0)[0][sk.wep]; self.blade0 = n(sw[np.linalg.norm(sw-P[33], axis=1).argmax()]-P[33])
        rel = lambda D: {**{j: D[j] for j in UPPER}, **{j: D[23].T @ D[j] for j in ON_CHEST}}; O = (0, 0, 0)
        def one_(k):
            t, root, (p, w, c), tw, ti, nod, look, a_ = k; a = p+w+c
            q = dict(pelvis=(ti*.4, tw*.3, p), waist=(ti*.3, tw*.3, w), chest=(ti*.3, tw*.4, c), neck=(-ti*.2, -tw*.45+look*.5, -.36*a+nod*.4), head=(-ti*.4, -tw*.35+look*.5, -.26*a+nod*.6))
            return self.arms(rel(turns(r, r.pose({c_: np.array(v, float) for c_, v in q.items()}))), a_)
        keys = [(0, O, O, 0, 0, 0, 0, None)]+LORD; self.up = Curves([(k[0], one_(k)) for k in keys], joints=UPPER+ON_CHEST); self.path = [(k[0], np.array(k[1], float)) for k in keys]
        self.fist, self.hand = r.fingers('ma10', 36, .9), r.fingers('1tl0', 0, 1.)

    def arms(self, D, a_):
        if a_ is None: return D
        P = self.r.P; q = {k: n(np.array(v, float)) for k, v in a_.items()}
        for a, f_, h, u, v in ((29, 30, 33, q['ru'], q['rf']), (52, 53, 56, q['lu'], q['lf'])):
            u0, v0 = n(P[f_]-P[a]), n(P[h]-P[f_]); D[a] = frame(u, np.cross(u, v)) @ frame(u0, np.cross(u0, v0)).T; D[f_] = frame(v, np.cross(u, v)) @ frame(v0, np.cross(u0, v0)).T; D[h] = D[f_]
        up = max(-q['ru'][1], 0), max(-q['lu'][1], 0); D[27], D[50] = M(4+9*up[0], 0, 0), M(-4-9*up[1], 0, 0); b = D[30] @ self.blade0; ang = math.degrees(math.acos(np.clip(b @ q['blade'], -1, 1)))
        D[33] = part(turn(b, q['blade']), min(1, 55/max(ang, 1e-3))) @ D[30]; return D

    def feet(self, s, t):
        """where the ball of this foot is, how far through a step, and how far it has left his idle stance"""
        P = self.r.P; L = L_LEG if s == 'L' else R_LEG; x = np.array(P[L['toe']]); x0 = x.copy(); st = 0
        for a, b, px, pz, h in LFEET[s]:
            if t <= a: break
            k = min((t-a)/(b-a), 1); k_ = k*k*(3-2*k); x = x+(np.array([px, x0[1], pz])-x)*k_
            if k < 1: x = x-[0, h*math.sin(math.pi*k)**1.5, 0]; st = k
        return x, st

    def at(self, t):
        r, P = self.r, self.r.P; cache = {}; get = lambda s: cache.setdefault(s, self.up.at(min(max(t-s, 0), END)))
        D = {j: get(LAGS[j])[j] for j in UPPER+ON_CHEST}
        if t > END-8: k = one([(END-8, 0), (END, 1)], t); D = {j: qmat(X.quat_nlerp(quat(D[j]), quat(get(0)[j]), k)) for j in D}
        D = {**{j: D[j] for j in UPPER}, **{j: D[23] @ D[j] for j in ON_CHEST}}; root = spline(self.path, t, np.zeros(3), np.zeros(3)); st = 0; wide = one([(8, 0), (22, 1), (230, 1), (246, 0)], t)
        for s, L, z in (('L', L_LEG, 1), ('R', R_LEG, -1)):
            ball, k = self.feet(s, t); fwd = P[L['toe']]-P[L['foot']]; ya = math.atan2(fwd[2], fwd[0]); hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2]); Y = M(0, -z*20*wide, 0); flat = ball+Y @ (P[L['foot']]-P[L['toe']]); far = np.linalg.norm(flat-hip)
            roll = 34*one([(2.72, 0), (3.2, 1)], far)*wide+20*math.sin(math.pi*k); Df = Y @ M(*(np.array([-math.sin(ya), 0, math.cos(ya)])*roll)); inf = {}
            Dt, Ds, _ = r.leg(L, hip, ball+Df @ (P[L['foot']]-P[L['toe']]), M(0, -z*28*wide, 0), inf); D.update({L['thigh']: Dt, L['shin']: Ds, L['foot']: Df, L['toe']: Y}); st = max(st, inf['stretch'])
        for _ in range(3):          # the sword stays off the floor: wrist and elbow lift it
            bl = D[33] @ self.blade0; el = P[2]+root+D[2] @ (P[22]-P[2])+D[22] @ (P[23]-P[22])+D[23] @ (P[27]-P[23])+D[27] @ (P[29]-P[27])+D[29] @ (P[30]-P[29]); ha = el+D[30] @ (P[33]-P[30]); deep = (ha+bl*3.33)[1]+.60; push = deep if deep > .2 else 0 if deep < -.2 else (deep+.2)**2/.8
            if push < 1e-3: break
            new = n(np.array([bl[0], (bl[1]*3.33-push)/3.33, bl[2]])); Q = turn(bl, new); D[30] = part(Q, .45) @ D[30]; D[33] = Q @ D[33]
        op = one([(4, 0), (12, 1), (238, 1), (250, 0)], t); cl = one([(24, 0), (32, .8), (48, .3), (60, .2), (76, .8), (96, .4), (118, .9), (176, .6), (188, .1), (206, .8), (224, .9), (240, 0)], t); mixq = lambda a, b, k: qmat(X.quat_nlerp(quat(a), quat(b), k)); base = {j: qmat(r.local0[j].rotation) for j in self.fist}
        o = body_(r, D, root, {j: mixq(mixq(base[j], self.hand[j], op), self.fist[j], cl) for j in self.fist}); o[2]['stretch'] = st; o[2]['blade'] = D[33] @ self.blade0; o[2]['D'] = D; return o


def spot(r, o, j, p): return o[2]['T'][j]+o[2]['W'][j] @ r.R[j].T @ (np.array(p)-r.P[j])      # a point of him, given where it is in his idle pose


JAW, SKULL, RIBS, BREAST = (.62, -5.00, 0), (.30, -5.62, 0), (.30, -3.85, -.55), (.86, -4.30, .05)


# ================================================================ Ifrit
def I(t, x, h, z, lean, neck=0, head=0, jaw=10, tw=0, look=0, B=(0, 0, 0), ra=None, la=None, grip=0, leg=None, hit=None): return dict(t=t, x=x, h=h, z=z, lean=lean, neck=neck, head=head, jaw=jaw, tw=tw, look=look, B=B, ra=ra or DOWN, la=la or DOWN, grip=grip, leg=leg or (STAND, STAND), hit=hit)


# arms: upper arm, forearm, inner side of the claws (ahead, up, outward), before his chest turns.   legs in the air: thigh (swing, spread), shin, hock, foot
DOWN = ((.15, -.86, .48), (.60, -.78, .10), (.2, .1, -.9)); KNUCK = ((.50, -.82, .30), (.35, -.93, .05), (-.8, -.1, -.5)); WIDE_ = ((-.25, -.05, .97), (.15, .45, .88), (.7, -.2, -.5)); BEAT = ((.30, -.45, .84), (.62, .30, -.72), (-.6, 0, -.7)); BACK = ((-.75, -.35, .56), (.20, -.55, .80), (.3, .2, -.9))
JAB = ((.86, .10, .30), (.97, .12, -.10), (.0, -.9, -.3)); UPPER_ = ((.62, .74, .20), (.45, .89, -.05), (-.8, .4, -.3)); HOOK = ((.72, .0, .68), (.88, .05, -.46), (-.3, -.8, -.4)); HAMMER = ((.10, .97, .25), (-.35, .92, -.10), (.8, .3, -.5)); SLAM = ((.88, .30, .22), (.96, -.10, -.22), (.1, -.95, -.2)); CATCH = ((.66, .62, .42), (.72, .68, -.12), (.6, -.5, -.6)); FLAIL = ((.10, .55, .83), (.55, .62, .55), (.4, -.6, -.6))
STAND = ((0, 6), 0, 0, 0); TUCK = ((62, 14), -50, 20, 10); TRAIL = ((-28, 8), 22, 10, -30); KICK = ((78, 4), 40, 25, 10); SPLIT = ((36, 14), -28, 10, 0)
FIEND = [
    I(6, 7.5, .30, 0, (8, 4, 2), 0, 2, 8, ra=DOWN, la=DOWN), I(11, 7.5, .62, 0, (24, 16, 8), 4, 6, 10, ra=KNUCK, la=KNUCK),
    I(17, 7.46, .05, 0, (-6, -8, -10), -6, -8, 22, tw=-8, ra=BEAT, la=WIDE_, grip=16), I(20.5, 7.46, .06, 0, (-6, -8, -10), -6, -10, 26, tw=8, ra=WIDE_, la=BEAT, grip=16), I(24, 7.46, .04, 0, (-6, -9, -11), -7, -12, 32, tw=-8, ra=BEAT, la=WIDE_, grip=16), I(27.5, 7.46, .04, 0, (-6, -9, -11), -7, -14, 36, tw=8, ra=WIDE_, la=BEAT, grip=16),
    I(33, 7.40, .0, 0, (-6, -10, -12), -8, -12, 40, ra=WIDE_, la=WIDE_, grip=-10), I(38, 7.30, .95, 0, (46, 34, 22), -12, -14, 16, ra=BACK, la=BACK),
    I(43, 6.35, .10, 0, (52, 40, 30), -14, -16, 20, ra=JAB, la=JAB, leg=(TRAIL, TRAIL)), I(48, 5.35, .98, .05, (60, 52, 40), -16, -18, 14, ra=KNUCK, la=KNUCK, leg=(TUCK, TUCK)), I(54, 4.85, 1.36, .05, (66, 64, 54), -16, -14, 8, tw=16, ra=BACK, la=KNUCK), I(60, 4.15, 1.14, .05, (50, 44, 34), -14, -16, 10, tw=34, ra=BACK, la=JAB, grip=20),
    I(63.5, 3.75, .45, .05, (14, 8, 2), -4, -10, 24, tw=14, ra=JAB, la=DOWN, grip=26), I(66, 0, 0, 0, (-4, -10, -14), -4, -14, 34, tw=-32, look=18, ra=UPPER_, la=BACK, grip=28, leg=(TRAIL, SPLIT), hit=('r', JAW)), I(70, 3.95, -1.05, .10, (-8, -14, -16), 0, -8, 30, tw=-46, look=26, ra=UPPER_, la=BACK, grip=26, leg=(TRAIL, TUCK)),
    I(76, 3.50, .55, .05, (22, 16, 8), -4, -8, 12, tw=-22, look=10, ra=DOWN, la=WIDE_, leg=(SPLIT, SPLIT)), I(79.5, 3.35, .72, .0, (22, 14, 8), -4, -8, 14, tw=-42, look=24, ra=((.5, .1, .5), (.7, .6, -.2), (0, -.5, -.8)), la=BACK, grip=24), I(83, 0, 0, 0, (14, 10, 6), -4, -6, 26, tw=30, look=-18, ra=BACK, la=HOOK, grip=28, hit=('l', RIBS)),
    I(86.5, 3.0, .52, -.10, (16, 14, 8), -4, -4, 18, tw=52, look=-30, ra=BACK, la=((.75, .1, -.2), (.4, .2, -.9), (-.5, -.6, 0)), grip=20), I(90, 3.25, .98, .0, (36, 24, 12), -10, -14, 12, tw=8, ra=BACK, la=BACK), I(94, 3.15, -.70, .02, (-10, -18, -22), -4, -10, 34, ra=HAMMER, la=HAMMER, grip=26, leg=(TUCK, TUCK)),
    I(97, 0, 0, 0, (22, 20, 14), -4, -6, 40, ra=SLAM, la=SLAM, grip=26, leg=(SPLIT, TRAIL), hit=('b', SKULL)), I(102, 3.6, .80, .05, (44, 36, 22), -8, -10, 14, ra=KNUCK, la=KNUCK, leg=(TUCK, TUCK)), I(105.5, 3.95, .35, .05, (6, 0, -6), -6, -10, 28, tw=30, look=-14, ra=((-.3, .55, .75), (-.1, .9, .35), (.6, .2, -.7)), la=JAB, grip=18),
    I(108.4, 0, 0, 0, (26, 24, 20), 12, 14, 34, tw=4, B=(-10, -14, 0), ra=FLAIL, la=FLAIL, grip=-8, leg=(SPLIT, SPLIT), hit=('cut', None)), I(111, 5.30, -.40, .25, (30, 26, 22), 14, 14, 36, B=(-24, -95, -8), ra=FLAIL, la=FLAIL, grip=-10, leg=(SPLIT, KICK)), I(114, 6.55, -.55, .50, (24, 22, 18), 8, 6, 34, B=(-20, -200, -10), ra=FLAIL, la=FLAIL, leg=(TUCK, SPLIT)), I(117, 7.55, .05, .62, (34, 28, 20), -4, -4, 24, B=(-8, -300, 0), ra=WIDE_, la=WIDE_, leg=(SPLIT, SPLIT)),
    I(121, 8.35, 1.02, .60, (58, 48, 34), -16, -14, 18, B=(0, 360, 0), tw=8, ra=KNUCK, la=WIDE_, leg=(SPLIT, SPLIT)), I(127, 9.05, 1.10, .50, (58, 46, 32), -14, -10, 10, B=(0, 360, 0), tw=4, ra=KNUCK, la=KNUCK), I(131, 9.05, .95, .35, (46, 36, 24), -10, -8, 12, B=(0, 360, 0), tw=-10, look=22, ra=KNUCK, la=KNUCK), I(135, 8.75, .85, .0, (38, 28, 18), -8, -10, 20, B=(0, 360, 0), tw=8, look=-14, ra=DOWN, la=DOWN),
    I(140, 8.1, 0.62, -0.55, (18, 8, 0), -8, -16, 26, B=(0, 360, 0), tw=-6, ra=((.6, .1, .75), (.75, .6, .2), (.6, -.4, -.7)), la=((.6, .1, .75), (.75, .6, .2), (.6, -.4, -.7)), grip=-12), I(144, 7.55, 0.36, -0.9, (8, 0, -6), -8, -16, 30, B=(0, 360, 0), tw=-4, ra=CATCH, la=CATCH, hit=('arm', None)), I(147, 7.6, 0.42, -0.9, (12, 4, -4), -8, -16, 34, B=(0, 360, 0), tw=-4, ra=CATCH, la=CATCH, hit=('arm', None)),
    I(154, 7.72, 0.66, -0.9, (20, 8, 0), -10, -20, 38, B=(0, 360, 0), tw=-4, ra=CATCH, la=CATCH, hit=('arm', None)), I(160, 7.62, 0.42, -0.9, (12, 2, -6), -8, -16, 44, B=(0, 360, 0), tw=-4, ra=CATCH, la=CATCH, hit=('arm', None)), I(166, 7.45, 0.0, -0.8, (0, -8, -12), -4, -10, 44, B=(0, 360, 0), tw=-4, ra=CATCH, la=CATCH, hit=('arm', None)),
    I(170, 7.35, .62, -.45, (24, 16, 8), -6, -8, 16, B=(0, 360, 0), tw=34, look=-20, ra=WIDE_, la=((.7, -.1, -.1), (.5, -.1, -.8), (0, -.8, -.3))), I(173, 7.2, -.10, -.20, (16, 10, 4), 0, 0, 22, B=(0, 360, -30), tw=6, ra=BACK, la=BACK, leg=(TUCK, TUCK)), I(177, 0, 0, 0, (4, 0, 0), 12, 14, 36, B=(0, 360, -76), ra=WIDE_, la=WIDE_, leg=(KICK, KICK), hit=('feet', BREAST)),
    I(180, 6.35, -.90, .0, (10, 10, 8), 10, 10, 30, B=(0, 360, -118), ra=WIDE_, la=WIDE_, leg=(KICK, SPLIT)), I(184, 7.05, -1.05, .0, (30, 26, 20), 14, 16, 20, B=(0, 360, -212), ra=JAB, la=JAB, leg=(TUCK, TUCK)), I(188, 7.45, -.25, .0, (34, 28, 20), 0, 0, 18, B=(0, 360, -310), ra=WIDE_, la=WIDE_, leg=(SPLIT, SPLIT)),
    I(192, 7.60, 1.0, 0, (52, 42, 28), -14, -14, 14, B=(0, 360, -360), ra=KNUCK, la=KNUCK, leg=(SPLIT, SPLIT)), I(199, 7.62, .98, 0, (48, 38, 24), -14, -16, 14, B=(0, 360, -360), ra=KNUCK, la=KNUCK), I(207, 7.52, .04, 0, (-6, -9, -11), -7, -12, 36, B=(0, 360, -360), ra=WIDE_, la=WIDE_, grip=10),
    I(210.5, 7.5, .06, 0, (-6, -8, -10), -6, -10, 34, tw=-8, B=(0, 360, -360), ra=BEAT, la=WIDE_, grip=16), I(214, 7.5, .06, 0, (-6, -8, -10), -6, -10, 34, tw=8, B=(0, 360, -360), ra=WIDE_, la=BEAT, grip=16), I(217.5, 7.5, .04, 0, (-6, -9, -11), -7, -12, 38, tw=-8, B=(0, 360, -360), ra=BEAT, la=WIDE_, grip=16), I(221, 7.5, .04, 0, (-6, -9, -11), -7, -14, 40, tw=8, B=(0, 360, -360), ra=WIDE_, la=BEAT, grip=16),
    I(227, 7.5, .06, 0, (-4, -7, -8), -6, -10, 36, B=(0, 360, -360), ra=WIDE_, la=WIDE_), I(237, 7.5, .34, 0, (10, 6, 3), 0, 2, 12, B=(0, 360, -360), ra=DOWN, la=DOWN)]
# feet on the floor (stage x, z), stepping or sliding there between two ticks; in AIR they hang from the hips instead
FFEET = dict(r=[(40, 48, 5.05, -.42, 0), (56, 60, 4.35, -.45, .15), (63, 77, 3.5, -.48, 0), (85, 88, 3.4, -.48, .1), (91, 102, 3.85, -.48, 0), (107, 121, 8.55, -1.05, 0), (121, 128, 9.20, -.95, 0), (134, 139, 7.95, .35, .16), (147, 155, 8.15, .35, 0), (167, 170, 7.7, -.1, .1), (172, 191, 7.55, -.45, 0)],
             l=[(40, 48, 5.55, .45, 0), (49, 53, 4.85, .50, .15), (63, 77, 4.0, .48, 0), (78, 81, 3.5, .52, .1), (91, 102, 3.6, .48, 0), (107, 121, 8.10, -.10, 0), (121, 128, 8.85, 0, 0), (130, 134, 8.70, .60, .14), (138.5, 143, 7.45, 1.35, .16), (147, 155, 7.62, 1.35, 0), (172, 191, 7.80, .45, 0)])
AIR = [(0, 1), (7, 0), (40, 0), (43.5, 1), (46, 1), (48.5, 0), (62.5, 0), (65, 1), (74, 1), (77, 0), (91, 0), (93, 1), (99, 1), (102, 0), (106.5, 0), (108.5, 1), (117.5, 1), (120.5, 0), (171, 0), (173, 1), (188, 1), (191, 0), (239, 0), (250, 1)]
FLAG = dict(waist=0, chest=.1, neck1=.3, neck2=.5, neck3=.6, head=.8, jaw=.9, clav=.1, arm=.1, fore=.4, hand=.8, claw=1.2, pelvis=0, thigh=0, shin=.2, hock=.4, foot=.6)


class Kong:
    def __init__(self, f, lord):
        self.f, self.lord = f, lord; ro, P0 = f.role, f.P0; self.low = {ro['l_'+q] for q in ('thigh', 'shin', 'hock', 'foot')} | {ro['r_'+q] for q in ('thigh', 'shin', 'hock', 'foot')} | set(f.tips['r_toes']) | set(f.tips['l_toes'])
        self.idle = {j: f.L[j] for j in f.used}; self.keys = [(0, self.idle)]+[(k['t'], self.key(k)) for k in FIEND]+[(END, self.idle)]; self.C = Curves(self.keys, joints=f.used); self.lag = {j: FLAG.get(k[2:] if k[:2] in ('r_', 'l_') else k, .5) for k, j in ro.items()}
        for s in 'rl': self.lag.update({j: FLAG['claw'] for j in f.tips[s+'_fingers']})
        self.zero = np.array([0., 0, 0]); self.mid = {s: np.mean([P0[ro[s+'_hand']]]+[P0[j] for j in f.tips[s+'_fingers']], 0) for s in 'rl'}
        keys = [(0, f.P[f.body].copy())]
        for k in FIEND: keys.append((k['t'], self.touch(k) if k['hit'] and k['hit'][0] != 'arm' else np.array([GAP-k['x'], f.P[f.body][1]+k['h'], -k['z']])))
        keys.append((END, f.P[f.body].copy())); self.path = keys

    def key(self, k):
        f, ro = self.f, self.f.role; lean = np.array(k['lean'], float); s_ = lean.sum(); s2 = 42+(s_-42)*.26 if s_ > 42 else -18+(s_+18)*.4 if s_ < -18 else s_; p, w, c = lean*(s2/s_ if s_ else 1)
        want = np.clip(s2+3*k['neck']+k['head'], -30, 14); more = want-s2; k = {**k, 'neck': more*.22, 'head': more*.34}      # wherever his back points, he looks at the other one
        sg = [((-g[0][0], g[0][1]*z), -g[1], -g[2], -g[3]) for g, z in zip(k['leg'], (-1, 1))]; L = f.key((k['t'], (p, p+w, p+w+c, k['neck'], k['head']), 0, k['look'], k['jaw'], sg[0], sg[1], k['ra'], k['la'], k['grip'])); W, _ = f.pose(L, np.zeros(3)); up = lambda a: M(0, 0, a)
        ax = {'waist': up(p+w), 'chest': up(p+w+c)}; B = M(k['B'][0], 0, 0) @ M(0, k['B'][1], 0) @ M(0, 0, k['B'][2]); out = {}
        for j in f.used:
            T = np.eye(3)
            if j == ro['waist']: Q = ax['waist']; T = Q @ M(0, k['tw']*.45, 0) @ Q.T
            elif j != ro['pelvis'] and j not in self.low: Q = ax['chest']; T = Q @ M(0, k['tw'], 0) @ Q.T
            out[j] = B @ T @ W[j]
        return f.local(out)

    def feet(self, s, t):
        P = self.f.P; j = self.f.role[s+'_foot']; x = np.array([GAP+(.18 if s == 'r' else -.12), 0, -.42 if s == 'r' else .42]); st = 0
        x = np.array([GAP-(.22 if s == 'r' else -.32), 0, .42 if s == 'r' else -.42])
        for a, b, px, pz, h in FFEET[s]:
            if t <= a: break
            k = min((t-a)/(b-a), 1); k_ = k*k*(3-2*k) if h or b-a < 9 else 1-(1-k)**2; x = x+(np.array([px, 0, -pz])-x)*k_
            if 0 < k < 1 and h: x = x-[0, h*math.sin(math.pi*k)**1.5, 0]
        return np.array([GAP-x[0], x[1], -x[2]])      # his own space

    def two(self, a, b, c, A_, C_, pole):
        """Two bones from A_ to C_, bending towards pole."""
        P0 = self.f.P0; l1, l2 = np.linalg.norm(P0[b]-P0[a]), np.linalg.norm(P0[c]-P0[b]); v = C_-A_; d = np.linalg.norm(v); short = max(0, d-(l1+l2)*.995); d = min(max(d, abs(l1-l2)+.02), (l1+l2)*.995); ln = n(v); po = n(pole-ln*(pole @ ln)); x = (l1*l1-l2*l2+d*d)/(2*d); y = math.sqrt(max(l1*l1-x*x, 0)); K = A_+ln*x+po*y; E = A_+ln*d
        u0, v0 = n(P0[b]-P0[a]), n(P0[c]-P0[b]); u, w = n(K-A_), n(E-K); return frame(u, np.cross(u, w)) @ frame(u0, np.cross(u0, v0)).T, frame(w, np.cross(u, w)) @ frame(v0, np.cross(u0, v0)).T, E, short

    def raw(self, t):
        cache = {}; get = lambda s: cache.setdefault(s, self.C.at(min(max(t-s, 0), END))); k = one([(END-8, 1), (END, 0)], t); return {j: get(round(self.lag.get(j, .5)*k*2)/2)[j] for j in self.f.used}

    def touch(self, k):
        """Where his body bone has to be for this blow to land."""
        f, t = self.f, k['t']; at = self.raw(t); W, T = f.pose(at, np.zeros(3)); o = self.lord.at(t); r = self.lord.r; what, p = k['hit']; pt = lambda j, q: T[j]+W[j] @ f.R0[j].T @ (q-f.P0[j]); ro = f.role
        if what in 'rl': tip = pt(ro[what+'_hand'], self.mid[what])
        elif what == 'b': tip = (pt(ro['r_hand'], self.mid['r'])+pt(ro['l_hand'], self.mid['l']))/2
        elif what == 'feet': tip = (T[ro['r_foot']]+T[ro['l_foot']])/2
        elif what == 'cut': tip = pt(ro['chest'], np.array([.62, -2.05, 0]))
        if what == 'feet': return F_ @ (spot(r, o, 23, p)-[GAP, 0, 0])+[-1.95, .15, 0]
        goal = spot(r, o, 70 if p in (JAW, SKULL) else 23, p) if p else o[2]['T'][33]+o[2]['blade']*2.35
        return F_ @ (goal-[GAP, 0, 0])-tip

    def at(self, t, up=0):
        f, ro = self.f, self.f.role; at = self.raw(t); root = spline(self.path, t, np.zeros(3), np.zeros(3))-[0, up, 0]; W, T = f.pose(at, root); W = {j: W[j] for j in f.used}; P0, R0 = f.P0, f.R0; air = one(AIR, t); short = 0; mix = lambda a, b, k: qmat(X.quat_nlerp(quat(a), quat(b), k))
        if air < 1:
            pel = W[ro['pelvis']] @ R0[ro['pelvis']].T; fw = pel @ np.array([1., 0, 0]); fw = n(np.array([fw[0], 0, fw[2]])+1e-6)
            for s, z in (('r', -1), ('l', 1)):
                th, sh, ho, ft = (ro[f'{s}_{q}'] for q in ('thigh', 'shin', 'hock', 'foot')); g = self.feet(s, t); out = n(np.cross(fw, [0, -1., 0])*-z); Y = turn(np.array([1., 0, 0]), n(fw+.30*out)); lift = max(-g[1], 0); hip = T[th]; F = g+[0, -.37, 0]; far = np.linalg.norm(hip-F)
                pitch = 14+34*one([(1.1, 0), (2.1, 1)], far); toe = -40*min(lift*2, 1); H = Y @ M(0, 0, pitch*.9+toe*.3); E = F+H @ (P0[ho]-P0[ft]); A1, A2, got, sh_ = self.two(th, sh, ho, hip, E, n(fw+.45*out)); short = max(short, sh_); Fo = Y @ M(0, 0, toe*-.6)
                for j, D in ((th, A1), (sh, A2), (ho, H), (ft, Fo)): W[j] = mix(D @ R0[j], W[j], air)
                for j in (q for q in f.tips[s+'_toes'] if q in W): W[j] = mix(Fo @ R0[j], W[j], air)
        for s in 'rl':              # a fist never goes into the floor: the arm bends instead
            a, fo, h = (ro[f'{s}_{q}'] for q in ('arm', 'fore', 'hand')); fs = [j for j in f.tips[s+'_fingers'] if j in W]; T2 = {h: T[h]}
            for j in f.tips[s+'_fingers']: T2[j] = T[j]
            deep = max(q[1] for q in T2.values())+.24; push = deep if deep > .15 else 0 if deep < -.15 else (deep+.15)**2/.6
            if push > 1e-4:
                Wc = W[ro['chest']] @ R0[ro['chest']].T; pole = T[fo]-(T[a]+T[h])/2+Wc @ np.array([-.12, 0, -.16 if s == 'r' else .16]); O1, O2, *_ = self.two(a, fo, h, T[a], T[h], pole); A1, A2, *_ = self.two(a, fo, h, T[a], T[h]-[0, push, 0], pole); W[a], W[fo] = A1 @ O1.T @ W[a], A2 @ O2.T @ W[fo]
        hold = one([(140.5, 0), (144, 1), (166, 1), (169.5, 0)], t); miss = 0
        if hold > 0:
            o = self.lord.at(t); el, wr = o[2]['T'][30], o[2]['T'][33]; ln = n(wr-el)
            for s, along, side in (('r', .84, 1), ('l', .46, -1)):
                a, fo, h = (ro[f'{s}_{q}'] for q in ('arm', 'fore', 'hand')); p = el+(wr-el)*along+n(np.cross(ln, [0, -1., 0]))*.24*side+[0, .16, 0]; g = F_ @ (p-[GAP, 0, 0]); Wc = W[ro['chest']] @ R0[ro['chest']].T
                q_ = n(g-T[a]); wrist = g-q_*.30; A1, A2, got, sh_ = self.two(a, fo, h, T[a], wrist, Wc @ np.array([-.1, .55, -.85 if s == 'r' else .85])); miss = max(miss, sh_); Q = turn(A2 @ n(self.mid[s]-P0[h]), n(g-got)) @ A2
                old = {j: W[j] for j in [h]+list(f.tips[s+'_fingers']) if j in W}; dq = Q @ R0[h] @ W[h].T
                for j, D in ((a, A1 @ R0[a]), (fo, A2 @ R0[fo])): W[j] = mix(W[j], D, hold)
                for j, w0 in old.items(): W[j] = mix(w0, dq @ w0, hold)
        kick = one([(173.5, 0), (176, 1), (178, 1), (180.5, 0)], t)
        if kick > 0:
            g0 = F_ @ (spot(self.lord.r, self.lord.at(t), 23, BREAST)-[GAP, 0, 0])
            for s, z in (('r', -1), ('l', 1)):
                th, sh, ho, ft = (ro[f'{s}_{q}'] for q in ('thigh', 'shin', 'hock', 'foot')); g = g0+[-.12, .06*z, .30*z]; u = n(g-T[th]); A1, A2, got, sh_ = self.two(th, sh, ho, T[th], g-u*.5, np.array([0, -1., .3*z])); H = turn(P0[ft]-P0[ho], u); Fo = M(0, 0, -90)
                for j, D in ((th, A1), (sh, A2), (ho, H), (ft, Fo), *((q, Fo) for q in f.tips[s+'_toes'] if q in W)): W[j] = mix(W[j], D @ R0[j], kick)
        return f.local(W), root, short, miss


def part_of(q, c={}):
    """One tick of both of them (runs in several processes at once)."""
    t, up = q
    if not c: r, f = Leap(), Fiend(); L = Lord(r); c.update(r=r, f=f, L=L, K=Kong(f, L), m=Model(f.data, f.secs))
    f = c['f']; k = c['K'].at(t, up); W, T = f.pose(k[0], k[1]); low = c['m'].skin([Pose_(W[j], T[j]) for j in range(len(f.par))])[0][:, 1].max(); return c['L'].at(t), k, low


def depth_of(q, c={}):
    if not c: f = Fiend(); c.update(f=f, m=Model(f.data, f.secs))
    W, T = c['f'].pose(*q); return c['m'].skin([Pose_(W[j], T[j]) for j in range(len(W))])[0][:, 1].max()


def make(pool):
    A_ = pool.map(part_of, [(t, 0) for t in range(END+1)], chunksize=8); up = even(np.maximum(np.array([a[2] for a in A_])-.02, 0), 1, 1.); A_ = pool.map(part_of, [(t, up[t]) for t in range(END+1)], chunksize=8); f = Fiend()
    S = {}
    for j in f.used: q = np.array([quat(a[1][0][j]) for a in A_]); [q.__setitem__(i, -q[i]) for i in range(1, len(q)) if q[i] @ q[i-1] < 0]; q = np.stack([even(q[:, c_], 1, .9) for c_ in range(4)], 1); w = np.minimum(np.minimum(np.arange(END+1), END-np.arange(END+1))/4, 1)[:, None]; q0 = np.array([quat(a[1][0][j]) for a in A_]); q0 = q0*np.sign((q0*q).sum(1))[:, None]; S[j] = q*w+q0*(1-w)
    A_ = [(a[0], ({j: qmat(tuple(n(S[j][t]))) for j in f.used}, *a[1][1:]), a[2]) for t, a in enumerate(A_)]
    sunk = pool.map(depth_of, [(a[1][0], a[1][1]) for a in A_], chunksize=8); rise = even(np.maximum(np.array(sunk)-.03, 0), 1, 1.); A_ = [(a[0], (a[1][0], a[1][1]-[0, rise[t], 0], *a[1][2:]), sunk[t]-rise[t]) for t, a in enumerate(A_)]
    return [(a[0], (a[1][0], {f.body: f.Rp.T @ (a[1][1]-f.Tp)}), None) for a in A_], dict(up=up, low=[a[2] for a in A_], short=[a[1][2] for a in A_], miss=[a[1][3] for a in A_])


def skins(r, f, a, b, ml, mf, t): ga, gb = world(r.joints, a, t), world(f.joints, b, t); return ga, gb, ml.skin(ga)[0], mf.skin(gb)[0]*[-1, 1, -1]+[GAP, 0, 0]


def ready(pool=None):
    """The two clips and the notes from make(), worked out once for each version of this file."""
    import hashlib, pickle
    p = Path('out/_fight_'+hashlib.md5(Path(__file__).read_bytes()).hexdigest()[:10]+'.pkl')
    if p.exists(): return pickle.loads(p.read_bytes())
    for q in Path('out').glob('_fight_*.pkl'): q.unlink()
    r, f = Leap(), Fiend(); fr, info = make(pool); q = lord_clip(r, fr)[1], fiend_clip(f, fr)[1], {k: v for k, v in info.items() if k not in 'KL'} | dict(stretch=[x[0][2]['stretch'] for x in fr], blade=[x[0][2]['blade'] for x in fr], fr=[((x[0][0], x[0][1]), x[1]) for x in fr]); p.write_bytes(pickle.dumps(q)); return q


def picture(q, c={}):
    t, y, tgt, dist, size, label = q
    if not c: r, f = Leap(hd=True), Fiend(True); a, b, _ = ready(); c.update(r=r, f=f, a=a, b=b, D=Duo(Model(r.data, r.secs), Model(f.data, f.secs)))
    return shot(c['D'], (world(c['r'].joints, c['a'], t), world(c['f'].joints, c['b'], t), GAP), y, size=size, target=tgt, dist=dist, pitch=6, label=label)


if __name__ == '__main__' and sys.argv[1:2] in ([], ['sheet']):
    from multiprocessing import Pool
    arg = lambda i, d: sys.argv[i] if len(sys.argv) > i else d; tgt = tuple(map(float, arg(4, '4,-3,0').split(',')))
    ts = list(map(int, arg(2, '0,11,17,21,26,33,38,43,48,51,54,57,61,64,66,68,70,74,77,80,83,86,90,94,97,100,104,107,108,111,114,117,121,127,134,140,144,150,154,160,166,170,173,177,180,184,188,192,199,207,214,226').split(',')))
    with Pool(5) as pool: *_, info = ready(pool); ims = pool.map(picture, [(t, y, tgt, float(arg(5, '17')), (int(arg(8, '400')), int(int(arg(8, '400'))*.58)), f't{t}') for t in ts for y in map(int, arg(3, '76').split(','))], chunksize=4)
    sheet(ims, int(arg(6, '7'))).save(f'out/{arg(7, "_s")}.png'); say = lambda nm, v, lim: print(nm, ' '.join(f'{t}:{x:.2f}' for t, x in enumerate(v) if x > lim))
    say('Ifrit legs short', info['short'], .03); say('grip short', info['miss'], .03); say('raised', info['up'], .05); say('still low', info['low'], .05); say('leg stretch', info['stretch'], .02)


def depth(q, c={}):
    """How deep the sword and each body go into the other one at a tick: a point counts as inside when the nearest surface faces away from it."""
    t = q
    if not c: r, f = Leap(), Fiend(); a, b, _ = ready(); c.update(r=r, f=f, a=a, b=b, ml=Model(r.data, r.secs), mf=Model(f.data, f.secs), n=X.animation_playback_frames)
    ga, gb = world(c['r'].joints, c['a'], t), world(c['f'].joints, c['b'], t); (p, pn), (v, vn) = c['ml'].skin(ga), c['mf'].skin(gb); v = v*[-1, 1, -1]+[GAP, 0, 0]; vn = vn*[-1, 1, -1]; w = np.asarray(c['ml'].wep)
    def into(a_, b_, bn, js):
        ok = np.where(((a_ > b_.min(0)-.4) & (a_ < b_.max(0)+.4)).all(1))[0]
        if not len(ok): return 0., -1, 9.
        a_, js = a_[ok].astype('f4'), js[ok]; near_ = ((b_ > a_.min(0)-.9) & (b_ < a_.max(0)+.9)).all(1); b_, bn = b_[near_].astype('f4'), bn[near_]
        if not len(b_): return 0., -1, 9.
        d2 = (a_*a_).sum(1)[:, None]+(b_*b_).sum(1)-2*a_ @ b_.T; i = d2.argmin(1); d = np.sqrt(np.maximum(d2[np.arange(len(a_)), i], 0)); s_ = ((a_-b_[i])*bn[i]).sum(1); k = (s_ < -.02) & (d < .9); m = np.where(k)[0]; return (round(float(-s_[m].min()), 2), int(js[m[s_[m].argmin()]]), round(float(d.min()), 2)) if len(m) else (0., -1, round(float(d.min()), 2))
    body = np.ones(len(p), bool); body[w] = False; return t, into(p[w], v, vn, np.zeros(len(p), int)), into(v, p[body], pn[body], c['mf'].j0), into(p[body], v, vn, c['ml'].j0[body]), round(float(p[:, 1].max()), 2), round(float(v[:, 1].max()), 2)


if __name__ == '__main__' and sys.argv[1:] == ['check']:
    from multiprocessing import Pool
    with Pool(5) as pool: ready(pool); R = pool.map(depth, range(END+1), chunksize=8)
    f = Fiend(); nm = {j: k for k, j in f.role.items()}
    print('grip short', ' '.join(f'{t}:{x:.2f}' for t, x in enumerate(ready()[2]['miss']) if x > .05)); print('sword in Ifrit', ' '.join(f'{a[0]}:{a[1][0]}' for a in R if a[1][0])); print('sword closest', ' '.join(f'{a[0]}:{a[1][2]}' for a in R if 0 < a[1][2] < .3 and not a[1][0]))
    print('Ifrit in him', ' '.join(f'{a[0]}:{a[2][0]}({nm.get(a[2][1], a[2][1])})' for a in R if a[2][0] > .08)); print('him in Ifrit', ' '.join(f'{a[0]}:{a[3][0]}({a[3][1]})' for a in R if a[3][0] > .08)); print('under the floor', ' '.join(f'{a[0]}:{a[4]}/{a[5]}' for a in R if max(a[4], a[5]) > .06))
    a, b, _ = ready(); r = Leap()
    for who, rr, c_, mul in (('lord', r, a, 1), ('ifrit', f, b, 1)):
        G = [world(rr.joints, c_, t) for t in range(END+1)]; Q = np.array([[qmat(x.rotation) for x in g] for g in G]); P = np.array([[x.translation for x in g] for g in G], float); dv = lambda A_: np.degrees(np.arccos(np.clip((np.einsum('tjab,tjab->tj', A_[1:], A_[:-1])-1)/2, -1, 1)))
        w = np.array([[M_ for M_ in x] for x in Q]); rel = np.einsum('tjab,tjcb->tjac', w[1:], w[:-1]); vec = np.stack([rel[..., 2, 1]-rel[..., 1, 2], rel[..., 0, 2]-rel[..., 2, 0], rel[..., 1, 0]-rel[..., 0, 1]], -1)/2; s_ = np.linalg.norm(vec, axis=-1); vec = np.degrees(vec/np.maximum(s_, 1e-6)[..., None]*np.radians(dv(w))[..., None]); j_ = np.linalg.norm(np.diff(vec, axis=0), axis=-1)
        top = sorted(((round(float(j_[t, j]), 1), t+1, nm.get(j, j) if who == 'ifrit' else j) for t in range(len(j_)) for j in range(j_.shape[1]) if j in (nm if who == 'ifrit' else UPPER+ON_CHEST+(4, 5, 8, 13, 14, 17))), reverse=True, key=lambda x: x[0])[:26]; print(who, 'jolts', *[f'{b_}:{a_}({c__})' for a_, b_, c__ in top])
        print('  ends', round(float(np.abs(P[0]-P[-1]).max()), 3), 'speed max', round(float(np.linalg.norm(np.diff(P, axis=0), axis=-1).max()), 2))


def camera():
    """Follows the two of them: looks between them and backs off when they are far apart."""
    r, f = Leap(), Fiend(); a, b, _ = ready(); x = np.array([(world(r.joints, a, t)[23].translation[0], GAP-world(f.joints, b, t)[f.role['chest']].translation[0]) for t in range(END+1)]); soft = lambda v: even(v, 1, 9.)
    mid, wide = x.mean(1), np.abs(x[:, 1]-x[:, 0]); k = np.arange(END+1); w = np.minimum(np.minimum(k, END-k)/16, 1); fix = lambda v: (lambda q, e: q*w+e*(1-w))(soft(v), v[[0, -1]].mean()); return fix(mid), 11.5+.62*fix(wide)


def gif_frame(q): t, x, d = q; return picture((t, -72, (x-.4, -3.6, 0), d+1., (880, 600), None))


if __name__ == '__main__' and sys.argv[1:2] == ['gif']:
    from multiprocessing import Pool
    with Pool(5) as pool:
        ready(pool); cx, cd = camera(); ts = list(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else range(END); ims = pool.map(gif_frame, [(t, cx[t], cd[t]) for t in ts], chunksize=1 if len(ts) < 40 else 6)
    if len(ts) < 40: sheet([i.resize((440, 300)) for i in ims], 6).save('out/_g.png')
    else: pal = sheet([ims[i] for i in (0, 57, 109, 150, 177, 215)], 3).quantize(240, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]; q[0].save('out/fight.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*100)[:len(q)], loop=0)

if __name__ == '__main__' and sys.argv[1:] == ['write']:       # on top of the files that already hold the smash
    from multiprocessing import Pool
    with Pool(5) as pool: a0, b0, info = ready(pool)
    base = Leap(), Fiend()
    for hd in (False, True):
        r, f = Leap(hd=hd), Fiend(hd); x = '_HD' if hd else ''; print('same rig as the one it was made on:', *[max(float(np.abs(np.array(p.translation)-np.array(q.translation)).max()+np.abs(np.array(p.rotation)-np.array(q.rotation)).max()) for p, q in zip(m.joints, n_.joints)) for m, n_ in zip((r, f), base)])
        for nm, src, clip_ in (('shadow_lord', r, lord_clip), ('ifrit', f, fiend_clip)):
            p = Path('out')/f'{nm}_custom{x}.DAT'; old = p.read_bytes(); had = X.parse_sections(old); assert not any(s.name.startswith('fgt') for s in had), 'run headbutt.py write and smash.py write first'
            d = clip_(src, info['fr'], old, 'fgt0')[0]; p.write_bytes(d); new = X.parse_sections(d); print(p, len(d), 'everything else unchanged:', [(s.name, old[s.start:s.start+s.size]) for s in had] == [(s.name, d[s.start:s.start+s.size]) for s in new if s.name[:3] != 'fgt'])
