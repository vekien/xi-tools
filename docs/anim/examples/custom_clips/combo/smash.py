"""The Shadow Lord takes Ifrit by the ankle and beats the floor with him: to his left, across to his right, right again, then he holds him up by the leg and looks
at him, and goes again: left, right, right, lets go, and flexes over him. The first three slams and the hold are timed on the 63-frame film clip (25 frames a second; film frame g = tick 24+1.2g),
mirrored because the sword is in his right hand; the second round repeats the same slams faster.
Two clips (both smh0) made together: start both at once, face to face, GAP apart.      smash.py [sheet [ticks] [yaws] [x,y,z dist]|check|gif|write]
World = the Shadow Lord's own space (he faces +x, y is down, his left is +z). His arm leads: it carries the fist, the fist carries the ankle, and the rest of Ifrit hangs
from that on springs (flop): each part is thrown about by the one before it, falls, and bounces off the floor."""
import headbutt as HB
from headbutt import *
GAP, END, GRAB, FREE = 4.6, 280, 14, 167

# ---- The Shadow Lord: tick; lean of hips, waist, chest; twist to his right; tilt to his right; nod; look to his right; right arm, elbow, hand; left arm, elbow
LORD = [
    (6, (2, 0, -4), -20, 0, 4, 0, (-16, 0, 8), -8, (28, 4, 0), (24, 0, 30), -46), (GRAB, (24, 22, 14), 38, -8, -6, 0, (-40, 0, 44), -12, (28, 22, 0), (14, 0, -50), -8),
    (19, (8, 4, -4), 42, 4, 4, 0, (-52, 0, 38), -14, (28, 24, 0), (14, 0, -50), -30), (24, (0, -4, -8), 42, 8, 6, 10, (-56, 0, 30), -16, (28, 26, 0), (14, 0, -80), -30), (27.5, (-4, -8, -12), 15, 4, -6, 0, (-60, 0, 24), -16, (28, 26, 0), (14, 0, -120), -20),
    (29.5, (9, 7, 3), -14, -24, 4, -8, (-66, 0, 18), -14, (28, 24, 0), (40, 0, -80), -10), (31.5, (28, 24, 16), -34, -58, 14, -14, (-74, 0, 12), -12, (28, 22, 0), (40, 0, -30), -10), (35, (29, 25, 17), -34, -56, 14, -14, (-88, 0, 0), -14, (28, 22, 0), (30, 0, -20), -10),
    (41, (15, 12, 4), -20, -26, 6, -10, (-104, 0, -8), -16, (28, 22, 0), (30, 0, -20), -20), (47, (-3, -7, -11), -10, -4, -8, 0, (-86, 0, 6), -14, (28, 22, 0), (50, 0, -90), -20), (51, (2, 2, 0), 8, 8, 0, 4, (-58, 0, 30), -14, (28, 24, 0), (20, 0, -110), -10),
    (53.5, (16, 16, 14), 24, 18, 8, 8, (-50, 0, 52), -14, (28, 24, 0), (14, 0, -80), -10), (55.5, (34, 34, 26), 40, 30, 12, 10, (-50, 0, 66), -14, (28, 24, 0), (14, 0, -50), -10), (59, (32, 30, 22), 34, 27, 12, 8, (-56, 0, 60), -16, (28, 24, 0), (14, 0, -40), -10),
    (64, (6, 2, -3), -12, -4, 2, -8, (-72, 0, 22), -16, (28, 24, 0), (50, 0, -60), -20), (68, (-5, -9, -13), -12, -2, -8, 0, (-64, 0, 16), -14, (28, 24, 0), (40, 0, -110), -10), (72, (4, 4, 2), 12, 10, 0, 0, (-54, 0, 30), -14, (28, 24, 0), (20, 0, -110), -10),
    (74, (18, 18, 16), 24, 14, 8, 4, (-52, 0, 48), -14, (28, 24, 0), (14, 0, -80), -10), (76, (36, 36, 28), 32, 20, 14, 6, (-52, 0, 62), -14, (28, 24, 0), (14, 0, -50), -10), (82, (35, 33, 24), 22, 14, 14, 4, (-52, 0, 54), -16, (28, 24, 0), (14, 0, -40), -10),
    (91, (9, 5, 0), -14, -6, 14, -44, (-40, 0, 26), -16, (28, 18, 0), (40, 0, -30), -20), (98, (0, -4, -7), -14, -2, 20, -84, (-30, 0, 14), -14, (28, 12, 0), (44, 0, -34), -30), (110, (0, -5, -8), -15, -3, 22, -88, (-28, 0, 12), -14, (28, 11, 0), (44, 0, -34), -30),
    (115, (3, 0, -3), -22, -8, 8, -40, (-40, 0, 16), -14, (28, 18, 0), (44, 0, -60), -30)]
# the flex: where the upper arms, forearms and the blade point, seen from his chest (ahead, down, left)
def arms(ru, rf, blade, lu, lf): return dict(ru=ru, rf=rf, blade=blade, lu=lu, lf=lf)


LOW, WIDE = arms((-.25, .80, -.62), (.42, .74, -.52), (.86, .18, -.48), (-.15, .80, .62), (.45, .80, .45)), arms((-.05, .30, -.95), (.30, .10, -.95), (.55, -.10, -.80), (.0, .30, .95), (.35, .10, .93))
FLEX = arms((.08, -.22, -.97), (.16, -.96, .22), (.10, -.98, -.10), (.08, -.22, .97), (.16, -.96, -.26)); PUMP = arms((.12, -.05, -.99), (.24, -.86, .46), (.12, -.98, .05), (.12, -.05, .99), (.24, -.86, -.50))
O3 = (0, 0, 0)
LATER = [(176, (20, 17, 9), 12, 6, 14, 20, (-46, 0, 34), -16, (28, 20, 0), (30, 0, -14), -24), (186, (8, 6, 4), 4, 0, 26, 26, O3, 0, O3, O3, 0, LOW), (192, (3, 2, 0), 0, 0, 14, 8, O3, 0, O3, O3, 0, WIDE), (199, (-4, -9, -12), 0, 0, -14, 0, O3, 0, O3, O3, 0, FLEX), (206, (-2, -6, -8), 0, 0, -6, -4, O3, 0, O3, O3, 0, FLEX),
         (212, (3, 3, 2), -16, -5, 6, -26, O3, 0, O3, O3, 0, PUMP), (219, (-3, -7, -9), -13, -3, -4, -24, O3, 0, O3, O3, 0, FLEX), (226, (4, 4, 3), 20, 6, 10, 26, O3, 0, O3, O3, 0, PUMP), (233, (-3, -7, -10), 16, 4, 6, 24, O3, 0, O3, O3, 0, FLEX), (240, (-3, -7, -9), 14, 4, 14, 22, O3, 0, O3, O3, 0, FLEX),
         (248, (1, -1, -3), 6, 1, 14, 14, O3, 0, O3, O3, 0, WIDE), (255, (3, 1, -1), 2, 0, 12, 8, O3, 0, O3, O3, 0, LOW), (266, (2, 0, -2), 0, 0, 7, 3, (-6, 0, 3), -3, (12, 2, 0), (6, 0, 2), -5), (END, (0, 0, 0), 0, 0, 0, 0, (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), 0)]


def again(K, start, later=()):
    """The second round: the slams of the first one, played again at other ticks (first the left one, then the two to the right, a little faster)."""
    out = [k for k in K]
    for lo, hi, a, b in ((start, 35, (27, 35), (120, 128)), (35.01, 59, (35, 55.5, 59), (128, 143.5, 147)), (59.01, 82, (59, 76, 82), (147, 162, 167))): out += [(float(np.interp(k[0], a, b)), *k[1:]) for k in K if lo <= k[0] <= hi]
    return out+list(later)


LORD = again(LORD, 27.5, LATER)
ROOT = again([(0, (0, 0, 0)), (6, (-.15, .20, -.10)), (GRAB, (1.0, .78, .85)), (19, (.5, .38, .30)), (24, (.35, .26, -.25)), (27.5, (.40, .30, .0)), (31.5, (.60, 1.10, .92)), (35, (.60, 1.14, .92)), (41, (.50, .62, .55)), (47, (.45, .32, .20)), (51, (.45, .36, .05)),
        (55.5, (.66, 1.12, -.45)), (59, (.56, 1.05, -.42)), (64, (.42, .36, .05)), (68, (.40, .28, .10)), (72, (.42, .36, 0)), (76, (.68, 1.18, -.25)), (82, (.62, 1.14, -.20)), (91, (.45, .40, 0)), (99, (.40, .27, -.16)), (110, (.40, .26, -.16)), (115, (.40, .34, .05))], 27.5,
        [(176, (.5, .62, -.12)), (186, (.40, .34, -.06)), (192, (.40, .34, -.04)), (199, (.36, .20, -.04)), (206, (.38, .24, -.04)), (212, (.42, .38, .02)), (219, (.38, .24, .0)), (226, (.42, .40, -.08)), (233, (.38, .24, -.06)), (240, (.36, .24, -.06)), (250, (.32, .25, -.03)), (258, (.20, .20, .06)), (269, (.03, .06, -.02)), (END, (0, 0, 0))])
# fist from his left shoulder: which way (ahead, down, left), how far
ARM = again([(GRAB, (.75, .60, .10), 2.3), (19, (.80, .30, -.45), 2.0), (24, (.62, -.05, -.62), 1.75), (26.5, (.45, -.80, -.30), 2.0), (29, (.25, -.70, .65), 2.4), (30.3, (.30, .05, .95), 2.45), (31.5, (.30, .78, .60), 2.4), (35, (.28, .85, .45), 2.3), (39.5, (.25, .66, .62), 2.0), (43.5, (.20, -.20, .97), 1.9),
       (48, (.20, -.97, .15), 2.2), (51, (.55, -.82, -.05), 2.4), (53.5, (.90, .05, -.40), 2.45), (55.5, (.52, .78, -.42), 2.4), (59, (.42, .86, -.28), 2.25), (62, (.60, .55, .55), 2.0), (64, (.15, .0, .98), 2.0), (66, (.12, -.70, .70), 2.1), (68.5, (.20, -.97, .08), 2.2), (71.5, (.66, -.74, -.12), 2.4), (74, (.92, .12, -.34), 2.45), (76, (.58, .78, -.30), 2.4),
       (82, (.45, .87, -.10), 2.25), (90, (.46, -.34, 1.0), 2.15), (99, (.48, -.40, 1.0), 2.25), (110, (.48, -.40, 1.0), 2.25), (114, (.38, -.48, 1.0), 2.25), (118, (.20, -.85, .55), 2.3)], 29, [(178, (.50, .70, .15), 1.9)])
# feet: tick, (ahead, left) from where they stand in his idle; he lifts them in between
FEET = dict(L=((6, 13, .95, .75), (247, 258)), R=((17, 23, -.15, -.60), (258, 269)))

# ---- Ifrit: which way the line from the fist to his head points, and which way his chest faces (ahead, down, left)
WAY = again([(GRAB, (0, -1, 0), (-1, 0, 0)), (17, (.85, -.40, -.10), (-.4, -.9, 0)), (20, (.88, -.10, -.45), (0, -1, 0)), (24, (.25, -.22, -1), (0, -1, 0)), (26, (.05, -.60, -.80), (0, -.8, .6)), (28, (0, -1, 0), (0, 0, 1)), (30, (.10, -.60, .80), (0, .8, .6)), (31.6, (.20, .05, .98), (0, 1, 0)), (35, (.18, .05, .98), (0, 1, 0)),
       (39, (.16, .22, .96), (0, 1, -.2)), (42, (.08, .55, .83), (0, .83, -.55)), (44.3, (.05, .70, .70), (0, .7, -.7)), (46.2, (.08, .05, 1), (0, 1, 0)), (47.7, (.10, -.75, .65), (0, .65, .75)), (49.5, (.12, -1, 0), (.2, 0, 1)), (51.5, (.42, -.86, -.30), (.2, -.3, .93)), (53.7, (.66, -.30, -.70), (.2, -.93, .2)), (55.6, (.45, .05, -.89), (0, -1, 0)), (59, (.45, .08, -.89), (0, -1, 0)),
       (61.3, (.88, .36, -.10), (.2, -1, 0)), (63.3, (.50, .40, .76), (-.3, -.9, .2)), (65, (.10, .05, .99), (-.7, -.7, 0)), (66.7, (.05, -.75, .65), (-1, -.1, 0)), (69, (.10, -1, 0), (-1, 0, 0)), (72, (.60, -.76, -.25), (-.75, -.65, 0)), (74.2, (.88, -.22, -.42), (-.2, -1, 0)), (76.1, (.82, .06, -.57), (0, -1, 0)), (82, (.84, .08, -.50), (0, -1, 0)),
       (87.5, (.66, .70, .10), (.7, -.66, 0)), (91, (.25, .95, .08), (.95, -.25, 0)), (94, (.04, 1, .30), (1, 0, 0)), (100, (.12, 1, .16), (1, 0, 0)), (105, (.06, 1, .24), (1, 0, .1)), (110, (.08, 1, .20), (1, 0, .1)), (114.5, (.10, .55, .83), (.9, -.2, .1)), (117, (.10, -.10, .99), (.7, .1, .1)), (119.3, (.05, -.86, .50), (.5, .3, .8))], 28, [(t, (.84, .05, -.50), (0, -1, 0)) for t in (170, 175, 185, END)])
LATE = dict(hock=0, foot=.4, shin=.3, thigh=.6, pelvis=1., waist=1.4, chest=1.9, neck1=2.3, neck2=2.6, neck3=2.9, head=3.2, jaw=3.4, clav=2.1, arm=2.8, fore=3.4, hand=4., claw=4.4); LATE = {k: v*.45 for k, v in LATE.items()}      # the springs do the rest
# limbs, given as if he stood upright: neck bend, head; jaw; free leg (thigh z, x), shin, hock, foot; upper arm, forearm, claws' inner side; claws closed
WHIP = ((.05, .70, .70), (.15, .95, .30), (.4, .2, -.9)); SPLAT = ((.0, .35, .94), (.1, .75, .65), (.9, .1, -.3)); HANG = ((.16, .90, .36), (.30, .95, .02), (.3, .1, -.9))
LIMBS = again([(GRAB, -4, 0, 20, ((-10, 6), 6, -2, 8), WHIP, -10), (19, 6, 14, 30, ((-34, 16), 30, 0, 20), ((.6, .3, .7), (.8, .6, .2), (.4, .2, -.9)), -24), (24, -8, -10, 26, ((-10, 20), 24, 0, 24), WHIP, -20), (31.6, -12, -16, 24, ((10, 22), -8, 0, 26), WHIP, -16), (34, -4, 8, 32, ((-14, 26), 16, 0, 20), SPLAT, -26),
         (42, -8, -8, 22, ((-26, 20), 34, 0, 20), HANG, -10), (49, -12, -14, 20, ((4, 22), 6, 0, 26), WHIP, -14), (55.6, -12, -16, 24, ((10, 20), -8, 0, 26), WHIP, -16), (58, -4, 8, 32, ((-16, 28), 18, 0, 20), SPLAT, -26), (63, -8, -6, 22, ((-20, 20), 26, 0, 20), HANG, -10), (69, -12, -12, 20, ((-8, 24), 14, 0, 26), WHIP, -14),
         (76.1, -10, -12, 24, ((-30, 22), 26, 0, 26), WHIP, -16), (79, -14, -18, 34, ((-56, 24), 40, 0, 20), SPLAT, -26), (85, -12, -10, 20, ((-24, 26), 30, 0, 18), SPLAT, -10), (94, -10, -8, 16, ((-44, 22), 46, 2, 16), HANG, 4), (102, -8, -4, 12, ((-52, 24), 52, 2, 14), HANG, 10), (110, -8, -4, 12, ((-50, 24), 50, 2, 14), HANG, 10), (118, -10, -12, 22, ((-10, 22), 16, 0, 22), WHIP, -14)], 31.6,
         [(172, -14, -14, 30, ((-44, 22), 38, 0, 18), SPLAT, -20), (184, -15, -8, 14, ((-28, 14), 28, 0, 14), SPLAT, 0), (200, -16, -8, 9, ((-28, 14), 27, 0, 14), SPLAT, 10), (END, -16, -8, 7, ((-28, 14), 27, 0, 14), SPLAT, 12)])


def torso_(r):
    rel = lambda D: {**{j: D[j] for j in UPPER}, **{j: D[23].T @ D[j] for j in ON_CHEST}}
    def ctl(k):
        _, (p, w, c), tw, ti, nod, look, ra, rf, rh, la, lf = k[:11]; a = p+w+c
        return dict(pelvis=(ti*.4, tw*.3, p), waist=(ti*.3, tw*.3, w), chest=(ti*.3, tw*.4, c), neck=(-ti*.2, -tw*.45+look*.5, -.36*a+nod*.4), head=(-ti*.4, -tw*.35+look*.5, -.26*a+nod*.6), r_arm=ra, r_fore=(0, 0, rf), r_hand=rh, l_arm=la, l_fore=(0, 0, lf))
    zero = (0, (0, 0, 0), 0, 0, 0, 0, (0, 0, 0), 0, (0, 0, 0), (0, 0, 0), 0)
    P = r.P; W0 = world(r.joints, r.clips['idl0'], 0); sk = Model(r.data, r.secs); sw = sk.skin(W0)[0][sk.wep]; blade0 = n(sw[np.linalg.norm(sw-P[33], axis=1).argmax()]-P[33])
    def flexed(D, k):
        if len(k) < 12: return D
        q = {a: n(np.array(b, float)) for a, b in k[11].items()}
        for a, f_, h, u, v in ((29, 30, 33, q['ru'], q['rf']), (52, 53, 56, q['lu'], q['lf'])):
            u0, v0 = n(P[f_]-P[a]), n(P[h]-P[f_]); D[a] = frame(u, np.cross(u, v)) @ frame(u0, np.cross(u0, v0)).T; D[f_] = frame(v, np.cross(u, v)) @ frame(v0, np.cross(u0, v0)).T; D[h] = D[f_]
        D[27], D[50] = M(9, 0, 0), M(-9, 0, 0); b = D[30] @ blade0; full = turn(b, q['blade']); a = math.degrees(math.acos(np.clip(b @ q['blade'], -1, 1))); D[33] = part(full, min(1, 50/max(a, 1e-3))) @ D[30]; return D
    up = Curves([(k[0], flexed(rel(turns(r, r.pose({c: np.array(v, float) for c, v in ctl(k).items()}))), k)) for k in [zero]+LORD], joints=UPPER+ON_CHEST)
    def at(t): D = up.at(t); return {**{j: D[j] for j in UPPER}, **{j: D[23] @ D[j] for j in ON_CHEST}}
    return at


def legs_(r, t, D, root):
    P, out, st = r.P, {}, 0
    for s, L, z in (('L', L_LEG, 1), ('R', R_LEG, -1)):
        (a, b, dx, dz), (c, d) = FEET[s]; k = one([(a, 0), (b, 1), (c, 1), (d, 0)], t); ball = P[L['toe']]+[dx*k, 0, dz*k]
        for lo, hi, h in ((a, b, .28), (c, d, .22)):
            if lo < t < hi: ball[1] -= h*math.sin(math.pi*(t-lo)/(hi-lo))**2
        fwd = P[L['toe']]-P[L['foot']]; ya = math.atan2(fwd[2], fwd[0]); hip = P[2]+root+D[2] @ (P[L['thigh']]-P[2]); yaw = -z*20*k; Y = M(0, yaw, 0)
        flat = ball+Y @ (P[L['foot']]-P[L['toe']]); far = np.linalg.norm(flat-hip); roll = 26*one([(2.75, 0), (3.15, 1)], far)*k+(18*math.sin(math.pi*min(max((t-a+2)/(b-a), 0), 1))+18*math.sin(math.pi*min(max((t-c+2)/(d-c), 0), 1)))      # the heel comes up when the hips are too far away
        Df = Y @ M(*(np.array([-math.sin(ya), 0, math.cos(ya)])*roll)); inf = {}; A, B, _ = r.leg(L, hip, ball+Df @ (P[L['foot']]-P[L['toe']]), M(0, -30*k if z > 0 else 6+24*k, 0), inf)
        out.update({L['thigh']: A, L['shin']: B, L['foot']: Df, L['toe']: Y}); st = max(st, inf['stretch'])
    return out, st


def body_(r, D, root, g):
    """body(), but the plates on his left shoulder follow where the arm points, not how it is rolled, so they never flip over."""
    P = r.P; mine = {h: v for h, v in FOLLOW.items() if v[0] == 52}; keep = dict(FOLLOW); D = dict(D)
    for h, (_, k) in mine.items(): del FOLLOW[h]; p = r.par[h]; D[h] = D[p] @ part(turn(P[53]-P[52], D[p].T @ D[52] @ (P[53]-P[52])), k*.65)
    try: return body(r, D, root, g)
    finally: FOLLOW.clear(); FOLLOW.update(keep)


def spin_(u, a): x, y, z = u; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K @ K


# how each part hangs from the one before it: natural pace (radians a tick), damping, how much it keeps to the path he is swung on, how far it may swing off, half its thickness
SPRING = dict(shin=(1.1, .7, .9, 14, .16), thigh=(.90, .5, .75, 20, .24), pelvis=(.70, .42, .5, 28, .38), waist=(.50, .26, .25, 38, .40), chest=(.46, .24, .15, 42, .42), neck1=(.52, .24, 0, 28, .30), neck2=(.52, .24, 0, 28, .28), neck3=(.52, .24, 0, 28, .28), head=(.46, .24, 0, 42, .30),
              arm=(.32, .20, .05, 100, .16), fore=(.36, .20, 0, 62, .13), hand=(.42, .24, 0, 46, .08), l_thigh=(.32, .20, .05, 80, .20), l_shin=(.38, .22, 0, 54, .13), l_hock=(.46, .26, 0, 36, .13), l_foot=(.50, .28, 0, 32, .08))
G, STEPS, SOFT = .032, 4, 1.1


def flop(f, ats, grips):
    """Ifrit on springs. The hand-made pose says where each part wants to be; from there it is thrown about by its own weight and speed, and it bounces off the floor."""
    ro, P0, R0 = f.role, f.P0, f.R0; n_ = len(ats); zero = f.P[f.body]; hk = ro['r_hock']; grip0 = P0[hk]+.5*(P0[ro['r_foot']]-P0[hk]); mean = lambda k: np.mean([P0[j] for j in f.tips[k]], 0)
    seg = [('shin', ro['r_shin'], hk, ro['r_hock'], P0[ro['r_shin']]), ('thigh', ro['r_thigh'], ro['r_shin'], ro['r_shin'], P0[ro['r_thigh']]), ('pelvis', ro['pelvis'], ro['r_thigh'], ro['r_thigh'], P0[ro['waist']]), ('waist', ro['waist'], ro['pelvis'], ro['waist'], P0[ro['chest']]), ('chest', ro['chest'], ro['waist'], ro['chest'], P0[ro['neck1']])]
    ch = ['chest', 'neck1', 'neck2', 'neck3', 'head']; seg += [(b, ro[b], ro[a], ro[b], P0[ro[c]] if c else P0[ro['head']]+np.array([.55, .15, 0])) for a, b, c in zip(ch, ch[1:], ch[2:]+[None])]
    for s in 'rl': seg += [(k, ro[f'{s}_{k}'], ro[p], ro[f'{s}_{k}'], e) for k, p, e in (('arm', 'chest', P0[ro[s+'_fore']]), ('fore', s+'_arm', P0[ro[s+'_hand']]), ('hand', s+'_fore', mean(s+'_fingers')))]
    seg += [('l_'+k, ro['l_'+k], ro[p], ro['l_'+k], e) for k, p, e in (('thigh', 'pelvis', P0[ro['l_shin']]), ('shin', 'l_thigh', P0[ro['l_hock']]), ('hock', 'l_shin', P0[ro['l_foot']]), ('foot', 'l_hock', mean('l_toes')))]
    main = {hk}|{q[1] for q in seg}; lead = {}
    for j in f.used:
        if j in main: continue
        p = f.par[j]
        while p >= 0 and p not in main: p = f.par[p]
        lead[j] = p if p >= 0 else ro['pelvis']
    Wt = [f.pose(a, zero)[0] for a in ats]; Qt = [{j: W[j] @ R0[j].T for j in main} for W in Wt]; qq = [{j: quat(Q[j]) for j in main} for Q in Qt]; mix = lambda a, b, k: qmat(X.quat_nlerp(a, b, k)); tip, old, joint, out = {}, {}, {}, []; UP3 = np.array([0, 1., 0])
    for t in range(n_):
        for h in range(1, STEPS+1) if t > GRAB else [STEPS]:
            k = h/STEPS; Q = {j: mix(qq[t-1][j], qq[t][j], k) if k < 1 else Qt[t][j] for j in main} if t > GRAB else Qt[t]; g = grips[t-1]*(1-k)+grips[t]*k if t > GRAB else grips[max(t, GRAB)]
            new = {hk: Q[hk]}; at = {hk: g-Q[hk] @ (grip0-P0[hk])}; dt = 1/STEPS
            for nm, j, prev, frm, end in seg:         # short parts swing like longer ones (far), or they would flick round
                w, z, own, lim, rad = SPRING[nm]; calm = one([(FREE+4, 0), (FREE+16, 1)], t); z = z+(1.1-z)*calm; base = new[prev] @ Q[prev].T @ Q[j]
                if own: base = mix(quat(base), quat(Q[j]), own)
                # where this part starts: a joint carried by the part before it
                if prev == hk: o = at[hk]
                elif nm in ('thigh', 'pelvis'): o = joint[prev]
                else: o = at[prev]+new[prev] @ (P0[j]-P0[prev])
                a0 = P0[hk] if nm == 'shin' else P0[frm]; r_ = end-a0; L = np.linalg.norm(r_); d = base @ (r_/L); far = max(L, 1.); xt = o+far*d; key = (nm, j)
                if t <= GRAB: x = xt; v = np.zeros(3); dd = d
                else:
                    x, v = tip[key]; vt = (xt-old[key])/dt; v = v+dt*(w*w*(xt-x)-2*z*w*(v-.8*vt)+G*UP3); x0 = x; x = x+dt*v; dd = n(x-o); c = float(np.clip(dd @ d, -1, 1)); a = math.acos(c); m = math.radians(lim)
                    soft = m*math.tanh(a/m)
                    if a > 1e-4: s_ = n(dd-d*c); dd = d*math.cos(soft)+s_*math.sin(soft)
                    y = o[1]+L*dd[1]; hit = y > -rad
                    if hit: dy = float(np.clip((-rad-o[1])/L, -1, 1)); hz = np.array([dd[0], 0, dd[2]]); hl = np.linalg.norm(hz); hz = hz/hl if hl > 1e-3 else np.array([1., 0, 0]); dd = hz*math.sqrt(max(1-dy*dy, 0))+UP3*dy
                    x = o+far*dd; vin = v[1]; v = (x-x0)/dt
                    if hit: v = np.array([v[0]*.75, -.32*(1-calm)*vin if vin > .12 else min(v[1], 0), v[2]*.75])
                joint[j] = o+L*dd; old[key] = xt; tip[key] = (x, v); new[j] = turn(d, dd) @ base
                at[j] = o+new[j] @ (P0[j]-a0)
        W = {j: new[j] @ R0[j] for j in main}; W.update({j: new[p] @ Qt[t][p].T @ Wt[t][j] for j, p in lead.items()}); out.append(W)
    Qs = np.array([[quat(W[j]) for j in f.used] for W in out])                       # no flicks: each part's turn is evened out over a few ticks
    for t in range(1, n_): Qs[t] *= np.where((Qs[t]*Qs[t-1]).sum(1, keepdims=True) < 0, -1, 1)
    ker = np.exp(-.5*(np.arange(-5, 6)/SOFT)**2); ker /= ker.sum(); pad = np.concatenate([Qs[:1]]*5+[Qs]+[Qs[-1:]]*5); sm = sum(w*pad[i:i+n_] for i, w in enumerate(ker)); sm /= np.linalg.norm(sm, axis=2, keepdims=True); hold = {hk, ro['r_foot'], *f.tips['r_toes']}
    return [{j: out[t][j] if t <= GRAB or j in hold else mix(quat(out[t][j]), sm[t][i], one([(GRAB, 0), (GRAB+5, 1)], t)) for i, j in enumerate(f.used)} for t in range(n_)]


def even(x, dil, sig):
    x = np.max([np.roll(x, i) for i in range(-dil, dil+1)], 0); k = np.exp(-.5*(np.arange(-8, 9)/sig)**2); return np.convolve(np.pad(x, 8, 'edge'), k/k.sum(), 'valid')


def make(r, f, tries=6):
    fr, info, ats, grips = make_(r, f); ro = f.role; hk = ro['r_hock']; stay = {hk, ro['r_foot'], *f.tips['r_toes']}; m = Model(f.data, f.secs); zero = f.P[f.body]; grip0 = f.P0[hk]+.5*(f.P0[ro['r_foot']]-f.P0[hk])
    ws = flop(f, ats, grips); up = np.zeros(END+1); kids = lambda a: {j for j in f.used if j == a or a in chain(j)}
    def chain(j):
        out = set()
        while f.par[j] >= 0: j = f.par[j]; out.add(j)
        return out
    limb = {k: kids(ro[k]) for k in ('l_thigh', 'r_arm', 'l_arm')}; fix = {k: np.zeros(END+1) for k in ('body', *limb)}; own = {}
    for k, js in limb.items(): full = {j for j in range(len(f.par)) if j == ro[k] or ro[k] in chain(j)}; own[k] = np.isin(m.j0, list(full))
    own['body'] = ~(own['l_thigh'] | own['r_arm'] | own['l_arm'])
    flat = lambda v: np.array([v[0], 0, v[2]])
    def posed(t):              # what would be in the floor is turned up: the body about the fist, a limb about its own root
        W = ws[t]
        if t <= GRAB: at = ats[t]
        else:
            W0, T0 = f.pose(f.local(W), zero); W = {j: W0[j] for j in f.used}; line = n(flat(T0[ro['chest']]-T0[hk])+1e-6)
            if fix['body'][t] > 0: Rf = spin_(n(np.cross(line, [0, -1., 0])), fix['body'][t]); W = {j: W[j] if j in stay else Rf @ W[j] for j in f.used}
            for k, js in limb.items():
                if fix[k][t] > 0: e = max(js & {ro[q] for q in (k[:2]+'foot', k[:2]+'hand') if q in ro}, default=ro[k]); h = n(flat(T0[e]-T0[ro[k]])+.35*line); Rl = spin_(n(np.cross(h, [0, -1., 0])), fix[k][t]); W.update({j: Rl @ W[j] for j in js})
            at = f.local(W)
        W0, T0 = f.pose(at, zero); a = T0[hk]+W0[hk] @ f.R0[hk].T @ (grip0-f.P0[hk]); return at, zero+(grips[t]-a)+[0, up[t], 0] if t >= GRAB else zero.copy()
    for i in range(tries):
        P_ = [posed(t) for t in range(END+1)]
        if i == tries-1: break
        need, low = {k: np.zeros(END+1) for k in fix}, np.zeros(END+1)
        for t in range(GRAB+4, END+1):
            W, T = f.pose(*P_[t]); v = m.skin([Pose_(W[j], T[j]) for j in range(len(f.par))])[0]; low[t] = v[:, 1].max()-.03
            if t > FREE+3: continue
            for k in fix:
                g = grips[t] if k == 'body' else T[ro[k]]; q = v[own[k]]-g; e = v[own[k]][:, 1]-.03; b = (e > 0) & (np.hypot(q[:, 0], q[:, 2]) > 1.6) if k == 'body' else e > 0
                if b.any(): L = np.linalg.norm(q[b], axis=1); need[k][t] = min(float((np.arcsin(np.clip(q[b][:, 1]/L, -1, 1))-np.arcsin(np.clip((q[b][:, 1]-e[b])/L, -1, 1))).max()), .5)
        for k in fix: fix[k] = np.minimum(fix[k]+even(need[k], 1, 1.)*.9, 1.4)
        if i > 0: up = up-even(low, 0, 1.3)*np.array([one([(FREE+1, 0), (FREE+8, 1)], t) for t in range(END+1)])      # once he is let go he simply lies on the floor
    make.fix = fix
    return [(fr[t], (P_[t][0], {f.body: f.Rp.T @ (P_[t][1]-f.Tp)}), None) for t in range(END+1)], info


def make_(r, f):
    P = r.P; torso = torso_(r); vec = lambda K, i: lambda t: spline([(a[0], np.array(a[i], float)) for a in K], min(max(t, K[0][0]), K[-1][0]), np.zeros(3), np.zeros(3)); path = vec(ROOT, 1); way = vec(ARM, 1); fist, hand = r.fingers('ma10', 36, .9), r.fingers('1tl0', 0, 1.)
    far = lambda t: num([(a[0], a[2]) for a in ARM], min(max(t, GRAB), ARM[-1][0]))
    def lord(t): D = torso(t); root = path(t); L, st = legs_(r, t, D, root); D.update(L); return D, root, st
    # Ifrit's pose: upright limbs, then the whole of him turned the way he is being swung
    ro, P0, hk, ft = f.role, f.P0, f.role['r_hock'], f.role['r_foot']; keyW = lambda k: f.key((k[0], (0, -14, -26, k[1], k[2]), 0, 0, k[3], ((0, 0), 0, 0, 0), k[4], k[5], k[5], k[6]))
    C = Curves([(k[0], keyW(k)) for k in LIMBS], joints=f.used); S = Curves([(0, {j: f.L[j] for j in f.used})]+[(k[0], f.key(k)) for k in HB.FIEND if k[0] <= 16]+[(GRAB+8, f.key(HB.FIEND[1]))], joints=f.used)
    upr = frame(np.array([0, -1., 0]), np.array([1., 0, 0])).T; B = Curves([(k[0], {0: frame(F_ @ np.array(k[1], float), F_ @ np.array(k[2], float)) @ upr}) for k in WAY], joints=[0]); Bt = lambda t: B.at(min(max(t, GRAB), END))[0]
    late = {j: LATE.get(k[2:] if k[:2] in ('r_', 'l_') else k, 2.) for k, j in ro.items()}
    for s in 'rl': late.update({j: LATE['claw'] for j in f.tips[s+'_fingers']}); late.update({j: .5 for j in f.tips[s+'_toes']})
    for s in ('thigh', 'shin', 'hock', 'foot'): late[ro['l_'+s]] = LATE[s]+1.4
    mixq = lambda a, b, k: qmat(X.quat_nlerp(quat(a), quat(b), k)); zero = f.P[f.body]
    grip0 = P0[hk]+.5*(P0[ft]-P0[hk]); up_ = n(P0[hk]-P0[ft])
    def limbs(t):
        s = one([(GRAB, 0), (GRAB+6, 1)], t); idle = S.at(t)
        if s <= 0: return idle
        W, _ = f.pose(C.at(max(t, GRAB)), zero); g = 1.; dn = lambda x, y: n(np.array([x, y, 0.]))
        for a, b, to, to2 in (('r_thigh', 'r_shin', dn(.40, .92), dn(.62, .78)), ('r_shin', 'r_hock', dn(-.42, .90), dn(-.30, .95)), ('r_hock', 'r_foot', dn(.75, .66), dn(.30, .95))):      # the leg he hangs by is pulled out straight, the ankle turned across the fist
            W[ro[a]] = turn(P0[ro[b]]-P0[ro[a]], n(to*g+to2*(1-g))) @ f.R0[ro[a]]
        W[ft] = W[hk] @ f.R0[hk].T @ M(0, 0, 25) @ f.R0[ft]
        for j in f.tips['r_toes']: W[j] = W[ft] @ f.R0[ft].T @ f.R0[j]
        turned = {}; at = f.local({j: (turned.setdefault(late[j], Bt(t-late[j])) if j in late else Bt(t-.5)) @ W[j] for j in f.used}); at = {j: mixq(idle[j], at[j], s) for j in f.used} if s < 1 else at
        if s*g <= 0: return at
        W, _ = f.pose(at, zero); E = W[hk] @ f.R0[hk].T; d = F_ @ (Bt(t) @ np.array([0, -1., 0])); E = mixq(E, turn(E @ up_, F_ @ n(d+.8*n(way(t)))) @ E, s*one([(FREE, 1), (FREE+10, 0)], t)); Wn = {j: W[j] for j in f.used}; dE = E @ f.R0[hk] @ W[hk].T; Wn[hk] = dE @ W[hk]      # the ankle turns in the fist, towards the line of his forearm
        for j in [ft]+list(f.tips['r_toes']): Wn[j] = dE @ W[j]
        return f.local(Wn)
    def ankle(at): W, T = f.pose(at, zero); E = W[hk] @ f.R0[hk].T; return F_ @ (T[hk]+E @ (grip0-P0[hk])), n(F_ @ (E @ up_))      # where the fist goes and the line of the bone, with him standing at his own spot
    AX = n(P[56]-P[53]); hold = lambda u, d, s: frame(u, d) @ frame(AXIS_L*s, AX).T
    def reach(To, g, WL):
        w = g-WL @ FIST_L; v = w-To[52]; d = np.linalg.norm(v); w = To[52]+v/d*(d if d < 1.95 else 1.95+.20*(1-math.exp(-(d-1.95)/.20))); return w
    l0u = n(P[53]-P[52]); l0 = n(P[56]-P[52]); p0_ = P[53]-P[52]; p0_ = n(p0_-l0*(p0_ @ l0)); side = lambda v, ln: v-ln*(v @ ln)
    def arm(To, C_, w, pole, pl):
        ln = n(w-To[52]); want = side(C_ @ n(np.array([-.80, .45, .35])), ln)
        if pole is None: pole = n(want)
        else: pole = n(side(turn(pl, ln) @ pole, ln)); a = math.atan2(float(ln @ np.cross(pole, want)), float(pole @ want)); pole = n(side(spin_(ln, a*.22*float(want @ want)) @ pole, ln))
        return *r.leg(L_ARM, To[52], w, turn(p0_, pole), {})[:2], pole, ln
    ats = [limbs(t) for t in range(END+1)]; ank = [ankle(a) for a in ats]; frames = []; WL = None; info = []; pole = None; grips = {}; pf = None; slip_ = 0.; roll = None
    D, root, _ = lord(GRAB); To = body(r, D, root, None)[2]['T']; d0 = n(ank[GRAB][0]+[GAP, 0, 0]-To[52]); bend = lambda E, W: math.degrees(math.acos(np.clip((E @ AX) @ (W @ AX), -1, 1)))
    sign = min((1, -1), key=lambda s: sum(np.degrees(np.arccos(np.clip((hold(ank[t][1], n(way(t)), s) @ AX) @ n(way(t)), -1, 1))) for t in range(GRAB, FREE)))
    gone = None
    for t in range(END+1):
        D, root, st = lord(t); o = body(r, D, root, None); To = o[2]['T']; at0, u = ank[t]; at0 = at0+[GAP, 0, 0]; fo = n(way(t)) if t > GRAB else d0; inf = {}; w = one([(5, 0), (GRAB, 1), (FREE, 1), (FREE+10, 0)], t)
        fa = turn(P[56]-P[53], fo) if pf is None else turn(pf[0], fo) @ pf[1]; pf = (fo, fa)      # about how his forearm lies
        def cost(W): q = quat(fa.T @ W); a = (math.degrees(2*math.atan2(float(np.dot(q[:3], AX)), q[3]))+180) % 360-180; return bend(fa, W)**2+(.45*a)**2
        if WL is None: WL = min((spin_(u, math.radians(a)) @ hold(u, fo, s_) for s_ in (sign,) for a in range(0, 360, 10)), key=cost)
        elif t <= FREE:                # the fist works round the ankle to wherever the wrist is least bent and twisted
            WL = turn(pu, u) @ WL; a = min(range(-60, 61, 4), key=lambda a: cost(spin_(u, math.radians(a)) @ WL)); slip_ = .55*slip_+.45*min(max(.25*a, -9), 9); WL = spin_(u, math.radians(slip_)) @ WL
        pu = u; s = one([(GRAB, 0), (GRAB+5, 1)], t); g = at0*(1-s)+(To[52]+fo*far(t)+[0, 0, 0])*s; g = g-[0, .08*math.log1p(math.exp((g[1]+.66)/.08)), 0]*np.array([s]*3); wr = reach(To, g, WL)
        if t >= GRAB: g = wr+WL @ FIST_L
        if w > 0:
            E52, E53, pole, pl = arm(To, D[23], wr, pole, pl if pole is not None else None); E53b = E53; elbow = To[52]+E52 @ (P[53]-P[52]); tw = E53.T @ WL; inf = dict(reach=float(np.linalg.norm(wr-To[52])), bend=bend(E53, WL), low=float(g[1]))
            q = quat(tw); a = (math.degrees(2*math.atan2(float(np.dot(q[:3], AX)), q[3]))+180) % 360-180; roll = a if roll is None else roll+(a-roll+180) % 360-180; inf['twist'] = roll; E52 = E52 @ spin_(l0u, math.radians(roll*.33)); E53 = E53 @ spin_(AX, math.radians(roll*.66)); pf = (pf[0], turn(E53b @ AX, pf[0]) @ E53b)
            for j, E in ((52, E52), (53, E53), (56, WL)): D[j] = mixq(D[j], E, w)
        if t > FREE:                   # let go: the ankle drops and slides a little
            if gone is None: gone = [grips[FREE].copy(), np.array([-.03, 0, .02])]
            x, v = gone; v[1] += G*.6; x = x+v; v[[0, 2]] *= .85; fl = -.42
            if x[1] > fl: x[1] = fl; v[1] *= -.25
            gone[0] = x; grips[t] = x.copy()
        else: grips[t] = F_ @ (g-[GAP, 0, 0])
        cl = one([(GRAB-4, 0), (GRAB+1, 1), (FREE-1, 1), (FREE+3, 0), (188, 0), (195, 1), (242, 1), (250, 0)], t); op = one([(3, 0), (9, 1), (FREE+8, 1), (264, 0)], t); base = {j: qmat(r.local0[j].rotation) for j in fist}
        o = body_(r, D, root, {j: mixq(mixq(base[j], hand[j], op), fist[j], cl) for j in fist}); o[2].update(stretch=st, arm=inf, w=w); frames.append(o); info.append(inf)
    return frames, info, ats, grips


def skins(r, f, a, b, ml, mf, t): ga, gb = world(r.joints, a, t), world(f.joints, b, t); return ga, gb, ml.skin(ga)[0], mf.skin(gb)[0]*[-1, 1, -1]+[GAP, 0, 0]


if __name__ == '__main__' and sys.argv[1:2] in ([], ['sheet']):
    r, f = Leap(), Fiend(); fr, info = make(r, f); a, b = lord_clip(r, fr)[1], fiend_clip(f, fr)[1]; hr, hf = Leap(hd=True), Fiend(True); D = Duo(Model(hr.data, hr.secs), Model(hf.data, hf.secs)); ml, mf = Model(r.data, r.secs), Model(f.data, f.secs)
    ts = list(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else [14, 18, 22, 26, 29, 32, 34, 37, 41, 45, 49, 52, 54, 56, 58, 61, 63, 66, 69, 72, 74, 76, 79, 83, 88, 94, 106, 114, 118, 121, 125, 128, 132, 137, 141, 144, 147, 150, 155, 159, 162, 165, 168, 172, 178, 186, 196, 212]
    tgt = tuple(map(float, sys.argv[4].split(','))) if len(sys.argv) > 4 else (1.4, -3.9, .4); dist = float(sys.argv[5]) if len(sys.argv) > 5 else 24; c = int(sys.argv[6]) if len(sys.argv) > 6 else 8
    ims = [shot(D, (world(r.joints, a, t), world(f.joints, b, t), GAP), y, size=(360, 260), target=tgt, dist=dist, pitch=8, label=f't{t}') for t in ts for y in map(int, sys.argv[3].split(',') if len(sys.argv) > 3 else ['15'])]; sheet(ims, c).save(f'out/{sys.argv[7] if len(sys.argv) > 7 else "_s"}.png')
    print('tick reach bend twist fist-height | his lowest, sword, Ifrit lowest')
    for t in range(4, END, 4): _, _, p, q = skins(r, f, a, b, ml, mf, t); i = info[t]; print(t, *(round(i[k], 2) if i else '-' for k in ('reach', 'bend', 'twist', 'low')), '|', *(round(float(z[:, 1].max()), 2) for z in (p[~ml.wep], p[ml.wep], q)), end='   ')
    print('\nleg stretch', [(t, round(q[0][2]['stretch'], 2)) for t, q in enumerate(fr) if q[0][2]['stretch'] > .02])


if __name__ == '__main__' and sys.argv[1:2] == ['check']:       # check [part of 3]: the parts can run side by side
    r, f = Leap(), Fiend(); fr, info = make(r, f); a, b = lord_clip(r, fr)[1], fiend_clip(f, fr)[1]; ml, mf = Model(r.data, r.secs), Model(f.data, f.secs); part = int(sys.argv[2]) if len(sys.argv) > 2 else 0; hk, ft = f.role['r_hock'], f.role['r_foot']
    leg = np.isin(mf.j0, [hk, ft]+list(f.tips['r_toes'])); larm = np.isin(ml.j0, range(50, 68)); u = lambda v: np.unique(v.round(2), axis=0); sw, bo, fl, feet, slip = [], [], [], [], []
    for t in range(part, END+1, 3):
        ga, gb, p, q = skins(r, f, a, b, ml, mf, t); d1, d2 = near(u(p[ml.wep]), u(q), .3), near(u(p[~ml.wep & ~larm]), u(q), .3)
        if d1 < .2: sw.append((t, round(d1, 2)))
        if d2 < .12: inside = sorted({int(j) for j in mf.j0[[i for i in range(0, len(q), 3) if np.linalg.norm(p[~ml.wep & ~larm]-q[i], axis=1).min() < .12]]}); bo.append((t, round(d2, 2), [k for k, v in f.role.items() if v in inside]))
        lo = [float(z[:, 1].max()) for z in (p[~ml.wep], p[ml.wep], q)]; fl += [(t, nm, round(x, 2)) for nm, x, lim in zip(('him', 'sword', 'Ifrit'), lo, (.06, .02, .06)) if x > lim]
    print('sword near Ifrit', sw, '| bodies near', bo, '| under the floor', fl)
    if part == 1: print('turned up off the floor by', {k: {t: round(math.degrees(x)) for t, x in enumerate(v) if x > .09} for k, v in make.fix.items()})
    if part == 0:
        import smooth
        for t in range(GRAB, FREE+1): ga, gb = world(r.joints, a, t), world(f.joints, b, t); E = qmat(gb[hk].rotation) @ f.R0[hk].T; g_ = F_ @ (np.array(gb[hk].translation)+E @ (.5*(f.P0[ft]-f.P0[hk])))+[GAP, 0, 0]; slip.append(float(np.linalg.norm(g_-np.array(ga[56].translation)-qmat(ga[56].rotation) @ r.R[56].T @ FIST_L)))
        F = np.array([[world(r.joints, a, t)[j].translation for j in (10, 19)] for t in range(END+1)]); print('fist to ankle, worst', round(max(slip), 4), 'at', GRAB+int(np.argmax(slip)), '| foot slip while planted: left', np.ptp(F[14:247, 1], axis=0).round(3), 'right', np.ptp(F[24:258, 0], axis=0).round(3), '| leg stretch', round(max(q[0][2]['stretch'] for q in fr), 3))
        for nm, rr, c, names in (('lord', r, a, {}), ('ifrit', f, b, {v: k for k, v in f.role.items()})):
            l, w, p = smooth.measure(rr, c, False); print(nm, 'jolts', [(float(l[k].max().round(1)), int(k+1), names.get(int(l[k].argmax()), int(l[k].argmax()))) for k in np.argsort(-l.max(1))[:26]])
            i = world(rr.joints, rr.clips['idl0'], 0); print('   off idle at start and end', [round(max(float(np.linalg.norm(np.array(x.translation)-y.translation)) for x, y in zip(world(rr.joints, c, t), i)), 3) for t in (0, END)])


def gif_frame(t, cache={}, size=(880, 640)):
    if not cache:
        r, f = Leap(hd=True), Fiend(True); fr, _ = make(r, f); cache.update(D=Duo(Model(r.data, r.secs), Model(f.data, f.secs)), r=r, f=f, a=lord_clip(r, fr)[1], b=fiend_clip(f, fr)[1])
    c = cache; return shot(c['D'], (world(c['r'].joints, c['a'], t), world(c['f'].joints, c['b'], t), GAP), 14, size=size, target=(1.4, -4.35, .25), dist=24.5, pitch=6)


if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from multiprocessing import Pool
    with Pool(4) as pool: ims = pool.map(gif_frame, range(END+1), chunksize=8)
    ims += [ims[-1]]*10; pal = sheet([ims[0], ims[24], ims[56], ims[104]], 2).quantize(240, method=2); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/smash.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*100)[:len(q)], loop=0)
if __name__ == '__main__' and sys.argv[1:] == ['write']:       # on top of the files that already hold the headbutt
    same = lambda src, d, new: [(s.name, src.data[s.start:s.start+s.size]) for s in src.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in new]
    for hd in (False, True):
        r, f = Leap(hd=hd), Fiend(hd); fr, _ = make(r, f); x = '_HD' if hd else ''
        for nm, src, clip_, new in (('shadow_lord', r, lord_clip, ('jmp', 'hrn', 'lep', 'spn', 'hdb', 'smh')), ('ifrit', f, fiend_clip, ('tnt', 'hdb', 'smh'))):
            p = Path('out')/f'{nm}_custom{x}.DAT'; old = p.read_bytes(); assert not any(s.name.startswith('smh') for s in X.parse_sections(old)), 'run headbutt.py write first'
            d = clip_(src, fr, old, 'smh0')[0]; p.write_bytes(d); print(p, len(d), 'everything else unchanged:', same(src, d, new))
