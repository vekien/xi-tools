"""The Galka run pushed towards a giant robot's: torso thrown over each landing foot, chest down and forward, big shoulder twist,
upper arms far out with the forearms hanging, a hard drop on every step. titan_run.py [sheet|gif|write]"""
import galka_run as G
from galka_run import *

LEN = 36
LEAN, ROLL, TWIST, SWAY, DROP = 9, 9, 13, .16, .13      # extra forward lean, side roll, shoulder twist (degrees); sideways shift, extra drop (yalms)
WIDE_R, WIDE_L, ELBOW = 30, 34, 14                       # upper arms out, extra elbow bend


def wave(u, peak):
    return math.cos(2*math.pi*(u-peak))


class Titan(Runner):
    def frame(self, u, fist=None):
        self.u = u % 1; return super().frame(u, fist)

    def extra(self, u):
        """Hips: sideways over the landing foot, and down hard just after it lands (two landings a loop)."""
        s = wave(u, .05); d = (math.exp(1.6*math.cos(4*math.pi*(u-.045)))-1.75)/4.95      # sharp dip, slow recovery
        return np.array([0, DROP*d, -SWAY*s])

    def style(self, D, u):
        s, lag, late = wave(u, .05), wave(u, .085), wave(u, .12)         # + over the right foot; chest and arms follow later
        tw = wave(u, .80)                                                  # right shoulder back / left forward peak
        D[2] = M(ROLL*.35*s, 0, LEAN*.3) @ D[2]
        w = M(ROLL*.7*s, TWIST*.4*tw, LEAN*.7); c = M(ROLL*lag, TWIST*tw, LEAN+2.5*math.cos(4*math.pi*(u-.09)))
        for j in (27, 29, 30, 33, 50, 52, 53, 56): D[j] = c @ D[j]
        D[22] = w @ D[22]; D[23] = c @ D[23]
        D[69] = M(ROLL*.5*lag, TWIST*.4*tw, LEAN*.2) @ D[69]; D[70] = M(ROLL*.2*late, 0, -LEAN*.5) @ D[70]
        inn = lambda j, x, y, z: D[23] @ M(0, y, 0) @ M(x, 0, 0) @ M(0, 0, z) @ D[23].T @ D[j]
        lift = 5*math.cos(4*math.pi*(u-.30))                               # arms float up between steps and sag on impact
        D[29], D[30] = inn(29, -WIDE_R-lift, 0, 4), inn(30, -WIDE_R*.62-lift, 12, -ELBOW*.5)
        D[52], D[53] = inn(52, WIDE_L+lift, 0, 4), inn(53, WIDE_L*.5+lift, 0, -ELBOW); D[56] = inn(56, WIDE_L*.5+lift, 0, -ELBOW)
        if not hasattr(self, 'mid'):
            self.mid = np.eye(3); F = []
            for x in np.linspace(0, 1, 16, endpoint=False):
                E = {j: R @ self.src.R0[k].T @ self.A[j] for R, j, k in ((self.src.at(x)[1][k], j, k) for j, k in MAP.items())}
                self.style(E, x); F.append(quat(E[30]))
            F = np.array(F); F *= np.sign(F @ F[0])[:, None]; f = F.mean(0); self.mid = qmat(tuple(f/np.linalg.norm(f)))
        D[33] = part(D[30] @ self.mid.T, FREE) @ M(*BLADE)


def run(r):
    return [r.frame(t/LEN, r.fingers('ma10', 36, .85)) for t in range(LEN+1)]


G.frames = run


def gif_frame(t, cache={}):
    from render import Model, shot, sheet
    if not cache:
        h = Titan(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h)[1])
    g = world(cache['r'].joints, cache['c'], t)
    return sheet([shot(cache['m'], g, y, size=(420, 400), target=(.5, -2.9, 0), dist=16, pitch=2, scroll=t*SPEED) for y in (-22, -90)], 2)


if __name__ == '__main__' and sys.argv[1:] == ['write']:       # the motions to keep, in one DAT
    import jump
    for hd in (False, True):
        q = Titan(hd=hd); d = clip(q, data=jump.clip(q)[0])[0]
        d = clip(Runner(hd=hd), 'gkr0', d)[0]          # the plain Galka version beside it, to compare
        f = Path('out')/('shadow_lord_custom_HD.DAT' if hd else 'shadow_lord_custom.DAT'); f.write_bytes(d)
        print(f, len(d), 'everything else unchanged:', [(s.name, q.data[s.start:s.start+s.size]) for s in q.secs] == [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if s.name[:3] not in ('jmp', 'hrn', 'gkr')])
if __name__ == '__main__' and sys.argv[1:] == ['gif']:
    from render import sheet
    from multiprocessing import Pool
    with Pool(3) as pool: ims = pool.map(gif_frame, range(LEN), chunksize=4)
    pal = sheet([ims[0], ims[12], ims[24]], 3).quantize(192); q = [i.quantize(palette=pal, dither=0) for i in ims]
    q[0].save('out/shadow_lord_run_titan.gif', save_all=True, append_images=q[1:], duration=([30, 30, 40]*LEN)[:LEN], loop=0)
    sheet([ims[int(i*LEN/12)] for i in range(12)], 3).resize((1680, 1066)).save('out/_chk.png')
if __name__ == '__main__' and sys.argv[1:] in ([], ['sheet']):
    from render import *
    r = Titan(); _, c = clip(r); m = Model(r.data, r.secs); ims = []
    for y in (-90, -12):
        for k in range(8):
            t = LEN*k/8; g = world(r.joints, c, t); p, _ = m.skin(g)
            ims.append(shot(m, g, y, size=(300, 300), target=(.5, -3.0, 0), dist=16, pitch=2, label=f't{t:.0f} body {-p[~m.wep][:,1].max():.2f} sword {-p[m.wep][:,1].max():.2f}'))
    sheet(ims, 8).save('out/titan_sheet.png')
