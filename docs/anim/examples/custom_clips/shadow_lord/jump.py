"""Standing jump. Ticks are 30 per second. Run: jump.py [sheet|check|write]"""
from pose import *

OFF, LAND, END = 30, 58, 104          # feet leave, feet touch, back in idle
RISE = 2.6                             # how far his centre of mass goes up
V = 4*RISE/(LAND-OFF)                  # matching speed at take-off and landing, per tick
z = (0, 0, 0)
UPOFF, UPLAND = (-.16, -.22, 0), (-.18, -.08, 0)      # root at take-off (on his toes) and at touch-down

KEYS = {
    # x forward, y down, z left
    'root':   [(0, z), (6, (.03, .02, 0)), (20, (-.14, 1.22, 0)), (24, (-.12, 1.30, 0)), (OFF, UPOFF, (0, -V, 0)),
               (LAND, UPLAND, (0, V, 0)), (66, (-.12, 1.32, 0)), (71, (-.10, 1.38, 0)), (93, (0, .0, 0)), (END, z)],
    'pelvis': [(0, z), (6, (0, 0, -3)), (20, (0, 0, 24)), (24, (0, 0, 26)), (OFF, (0, 0, 2)), (42, (0, 0, 14)), (LAND-4, (0, 0, 4)),
               (66, (0, 0, 26)), (71, (0, 0, 27)), (92, (0, 0, -2)), (END, z)],
    'waist':  [(0, z), (6, (0, 0, -4)), (21, (0, 8, 26)), (25, (0, 8, 28)), (OFF+1, (0, 0, -9)), (42, (0, -4, 14)), (LAND-3, (0, 0, 8)),
               (67, (0, 7, 28)), (72, (0, 7, 31)), (94, (0, 0, -3)), (END, z)],
    'chest':  [(0, z), (7, (0, 0, -4)), (22, (0, 6, 10)), (26, (0, 5, 10)), (OFF+2, (0, 0, -9)), (44, (0, -3, 5)), (LAND-2, (0, 0, 3)),
               (68, (0, 6, 12)), (74, (0, 5, 12)), (96, (0, 0, -3)), (END, z)],
    'neck':   [(0, z), (8, (0, 0, 3)), (22, (0, -8, -20)), (26, (0, -8, -20)), (OFF+2, (0, 0, -2)), (44, (0, 3, -8)), (LAND, (0, 0, -4)),
               (69, (0, -6, -22)), (76, (0, -6, -25)), (97, (0, 0, 2)), (END, z)],
    'head':   [(0, z), (8, (0, 0, 2)), (23, (0, -4, -20)), (27, (0, -4, -20)), (OFF+3, (0, 0, -6)), (45, (0, 2, -2)), (LAND, (0, 0, 2)),
               (70, (0, -4, -8)), (78, (0, -4, -20)), (98, (0, 0, 1)), (END, z)],
    # sword arm
    'r_clav': [(0, z), (22, (4, 0, 8)), (OFF+1, (-9, 0, -8)), (44, (-6, 0, -4)), (LAND, (-7, 0, 0)), (67, (2, 0, 4)), (END, z)],
    'r_arm':  [(0, z), (7, (-3, 0, -4)), (22, (-22, 10, 26)), (26, (-22, 10, 28)), (OFF+2, (-46, 30, -10)), (44, (-60, 38, 4)), (LAND, (-52, 34, 2)),
               (68, (-34, 16, 10)), (74, (-32, 16, 10)), (95, (-2, 0, 0)), (END, z)],
    'r_fore': [(0, z), (19, (0, 0, -34)), (26, (0, 0, -36)), (OFF+3, (0, 0, -8)), (45, (0, 0, -20)), (LAND+1, (0, 0, -14)), (69, (0, 0, -34)), (75, (0, 0, -34)), (END, z)],
    'r_hand': [(0, z), (20, (0, 20, -24)), (27, (0, 20, -24)), (OFF+4, (0, 10, 12)), (46, (0, 14, 6)), (LAND+2, (0, 18, 0)), (70, (0, 24, -12)), (77, (0, 22, -12)), (END, z)],
    # free arm
    'l_clav': [(0, z), (22, (-4, 0, 8)), (OFF+1, (10, 0, -10)), (44, (8, 0, -4)), (LAND, (8, 0, 0)), (67, (0, 0, 4)), (END, z)],
    'l_arm':  [(0, z), (7, (3, 0, -5)), (22, (18, 0, 40)), (26, (18, 0, 43)), (OFF+2, (34, 0, -46)), (44, (52, 0, -14)), (LAND, (54, 0, -10)),
               (68, (30, 0, -4)), (74, (27, 0, -2)), (95, (2, 0, -1)), (END, z)],
    'l_fore': [(0, z), (22, (0, 0, -22)), (26, (0, 0, -24)), (OFF+3, (0, 0, -18)), (45, (0, 0, -34)), (LAND+1, (0, 0, -24)), (69, (0, 0, -30)), (75, (0, 0, -28)), (END, z)],
    'l_hand': [(0, z), (23, (0, 0, 10)), (OFF+4, (0, 0, 14)), (46, (0, 0, -8)), (LAND+2, (0, 0, -14)), (70, (0, 0, 8)), (END, z)],
    # feet: extra offset while in the air (on top of the rise), heel roll, knees apart
    'r_foot': [(OFF, z), (43, (.30, -.95, -.08)), (LAND-3, (.03, -.05, 0)), (LAND, z)],
    'l_foot': [(OFF, z), (44, (.42, -1.25, .10)), (LAND-3, (.03, -.05, 0)), (LAND, z)],
    'r_roll': [(0, 0), (20, 0), (25, 3), (OFF, 48), (38, 58), (LAND-2, 26), (LAND, 20), (LAND+3, 0), (END, 0)],
    'l_roll': [(0, 0), (20, 0), (25, 3), (OFF, 48), (38, 52), (LAND-2, 26), (LAND, 20), (LAND+3, 0), (END, 0)],
    'r_flat': [(0, 1), (OFF, 1), (OFF+4, .15), (LAND-3, .5), (LAND, 1)],
    'l_flat': [(0, 1), (OFF, 1), (OFF+4, .15), (LAND-3, .5), (LAND, 1)],
    'r_knee': [(0, 0), (24, 8), (OFF, 0), (43, 6), (LAND, 0), (71, 10), (END, 0)],
    'l_knee': [(0, 0), (24, -10), (OFF, 0), (43, -6), (LAND, 0), (71, -12), (END, 0)],
    'open':   [(0, 0), (OFF, .9), (LAND, 1), (72, .8), (END, 0)],
}


def build(r, step=1):
    c0 = None; frames, infos = [], []
    comrel = {}
    for t in (OFF, LAND):
        c = {k: curve(v, t) for k, v in KEYS.items()}; comrel[t] = r.pose(c)[2]['com']
    for t in np.arange(0, END+1e-6, step):
        c = {k: curve(v, t) for k, v in KEYS.items()}
        if OFF < t < LAND:              # free flight: centre of mass on a parabola, the body moves around it
            u = (t-OFF)/(LAND-OFF); want = comrel[OFF]*(1-u)+comrel[LAND]*u; want[1] -= 4*RISE*u*(1-u)
            ref = np.array(UPOFF)*(1-u)+np.array(UPLAND)*u; c['root'] = ref.copy(); rf, lf = c['r_foot'].copy(), c['l_foot'].copy()
            for _ in range(6):
                lift = c['root']-ref; c['r_foot'], c['l_foot'] = rf+lift, lf+lift
                c['root'] = c['root']+want-r.pose(c)[2]['com']
            lift = c['root']-ref; c['r_foot'], c['l_foot'] = rf+lift, lf+lift
        rot, tra, info = r.pose(c, r.fingers('1tl0', 0, float(c['open'][0])))
        frames.append((rot, tra)); info['t'] = t; infos.append(info)
    return frames, infos


def clip(r, step=1, name='jmp0'):
    fr, inf = build(r, step)
    data = inject(r.data, r.secs, name, r.entries(fr), len(fr), 1/step)
    secs = X.parse_sections(data)
    return data, X.parse_animation(data, next(s for s in secs if s.type_code == 0x2B and s.name.startswith(name))), inf


def gif_frame(t, cache={}):
    from render import Model, shot, sheet
    if not cache:
        h = Rig(hd=True); cache.update(m=Model(h.data, h.secs), r=h, c=clip(h)[1])
    g = world(cache['r'].joints, cache['c'], t)
    return sheet([shot(cache['m'], g, y, size=(360, 420), target=(0, -4.1, 0), dist=20.5) for y in (-35, -90)], 2)


if __name__ == '__main__':
    from render import *
    r = Rig(); data, c, inf = clip(r); m = Model(r.data, r.secs); out = Path('out'); mode = (sys.argv+['sheet'])[1]
    print('knee stretch max', max(i['stretch'] for i in inf), 'at', [i['t'] for i in inf if i['stretch'] > 0])
    if mode == 'sheet':
        ts = [float(x) for x in sys.argv[2].split(',')]; yaws = [float(x) for x in sys.argv[3].split(',')]
        ims = []
        for y in yaws:
            for t in ts:
                g = world(r.joints, c, t); p, _ = m.skin(g)
                ims.append(shot(m, g, y, size=(230, 290), target=(0, -4.0, 0), dist=19, label=f't{t:.0f} body {-p[~m.wep][:,1].max():.2f} sword {-p[m.wep][:,1].max():.2f}'))
        sheet(ims, len(ts)).save(out/'jump_sheet.png')
    if mode == 'write':
        for hd in (False, True):
            q = Rig(hd=hd) if hd else r
            assert np.allclose(q.P, r.P) and set(q.clips['idl0'].tracks) == set(r.clips['idl0'].tracks)
            d, _, _ = clip(q); f = out/('shadow_lord_jump_HD.DAT' if hd else 'shadow_lord_jump.DAT'); f.write_bytes(d)
            a = [(s.name, q.data[s.start:s.start+s.size]) for s in q.secs]
            b = [(s.name, d[s.start:s.start+s.size]) for s in X.parse_sections(d) if not s.name.startswith('jmp')]
            print(f, len(d), 'everything else unchanged:', a == b)
    if mode == 'gif':
        from multiprocessing import Pool
        with Pool(3) as pool:
            ims = pool.map(gif_frame, range(0, END+1), chunksize=8)
        ims += [ims[-1]]*12
        pal = sheet([ims[0], ims[44], ims[70]], 3).quantize(128)
        q = [i.quantize(palette=pal, dither=0) for i in ims]
        q[0].save(out/'shadow_lord_jump.gif', save_all=True, append_images=q[1:], duration=[30, 30, 40]*39, loop=0)
        ims[0].save(out/'last.png')
