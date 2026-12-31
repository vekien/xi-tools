"""Works out which bone is which on any two-armed, two-legged model, from the file alone.
detect.py [ROM/97/68] [--test]     prints the bone map; --test checks the method against The Shadow Lord, whose map was made by hand.
How: every joint is paired with its mirror image across the body, the ones left in the middle are the spine and head. Of the paired limbs, the
one that reaches the floor is the legs and the heaviest one left above it is the arms. Down each limb, joints stacked on the same spot count as one
(the one that carries mesh and turns in his own motions), and where a limb splits up is a hand or foot. The toes say which way he faces, and that gives left and right."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'shadow_lord'))
from render import *


def detect(data, secs, joints, clips, m=None):
    m = m or Model(data, secs); N = len(joints); par = [j.parent_index if j.parent_index != j.index else -1 for j in joints]; kids = [[c for c in range(N) if par[c] == i] for i in range(N)]
    P = np.array([g.translation for g in world(joints)]); body_ = ~m.wep      # a weapon's mesh doesn't count
    w = np.bincount(m.j0[body_], m.w[body_, 0], N)+np.bincount(m.j1[body_], m.w[body_, 1], N); sub = w.copy(); low = np.where(w > 0, P[:, 1], -99.); mean = P*w[:, None]
    for i in reversed(range(N)):
        if par[i] >= 0: sub[par[i]] += sub[i]; mean[par[i]] += mean[i]; low[par[i]] = max(low[par[i]], low[i])
    used = P[w > 0]; tall = float(np.ptp(used[:, 1])); eps = .03*tall; turn = np.zeros(N)
    for c in clips.values():
        for j, t in c.tracks.items():
            q = np.array(t.rotations); q = q/np.linalg.norm(q, axis=1, keepdims=True); turn[j] = max(turn[j], 2*np.degrees(np.arccos(np.clip(abs(q @ q[0]), 0, 1))).max())
    # mirror pairs, from the root down
    mean = np.where(sub[:, None] > 0, mean/np.maximum(sub, 1e-9)[:, None], P); mir = [1, 1, -1]; mate = {0: 0}; todo = [(0, 0)]
    while todo:
        a, b = todo.pop(); A, B = kids[a], list(kids[b])
        cost = sorted((float(np.linalg.norm(P[x]*mir-P[y])+np.linalg.norm(mean[x]*mir-mean[y]))+(0 if (sub[x] > 0) == (sub[y] > 0) else tall)+abs(sub[x]-sub[y])/max(sub[x]+sub[y], 1)*.2*tall+(.02*tall if x == y and abs(P[x, 2]) > .01*tall else 0), x, y) for x in A for y in B)
        for d, x, y in cost:
            if x in mate or y in mate or d > .3*tall: continue
            mate[x] = y; mate[y] = x; todo.append((x, y))
    mid = [i for i in range(N) if mate.get(i) == i and abs(P[i, 2]) < .06*tall]; limbs = [i for i in range(N) if mate.get(i, i) != i and par[i] in mid]
    # a limb = both sides; the pair's own subtree
    pairs = {tuple(sorted((i, mate[i]))) for i in limbs}; legs = max(pairs, key=lambda p: low[p[0]]+low[p[1]])
    up = lambda i: [i]+(up(par[i]) if par[i] >= 0 else [])
    arms = max((p for p in pairs if p != legs and P[p[0], 1] < P[legs[0], 1]), key=lambda p: sub[p[0]])

    def chain(i):
        """Down the heaviest branch: [(spot, joints on it)], stops where it splits into fingers or toes."""
        out = [[i]]; ends = []
        while True:
            k = sorted((c for c in kids[i] if sub[c] > 0), key=lambda c: -sub[c])
            if not k: break
            far = [c for c in k if sub[c] > .3*sub[k[0]] and len(k) > 1]
            if len(far) > 1 and all(np.linalg.norm(P[c]-P[i]) < .35*tall for c in far) and not any(kids[c] and np.linalg.norm(P[max(kids[c], key=lambda q: sub[q])]-P[c]) > .15*tall for c in far): ends = k; break
            n_ = k[0]; (out[-1].append(n_) if np.linalg.norm(P[n_]-P[i]) < eps and not (w[i] > 0 and turn[i] > 3) else out.append([n_])); i = n_
        return [next((q for q in reversed(o) if w[q] > 0), o[-1]) for o in out if any(w[q] > 0 for q in o)], ends
    side = lambda p: p if mean[p[0], 2] < 0 else p[::-1]
    role = {}; tips = {}
    lc, le = chain(side(legs)[0]); ac, ae = chain(side(arms)[0])
    if not le and len(lc) > 3: le = [lc.pop()]                                    # one toe piece
    names = ['thigh', 'shin', 'foot'] if len(lc) <= 3 else ['thigh', 'shin', 'hock', 'foot']; lc = lc[:1]+lc[-(len(names)-1):]
    anames = ['clav', 'arm', 'fore', 'hand'] if len(ac) >= 4 else ['arm', 'fore', 'hand']; ac = ac[:len(anames)-3]+ac[-3:] if len(ac) >= len(anames) else ac
    toe = np.mean([P[c] for c in le], 0) if le else P[lc[-1]]; ahead = float(toe[0]-P[lc[-1], 0]); s = 'r' if ahead > 0 else 'l'; o = 'l' if s == 'r' else 'r'
    for nm, js in ((names, lc), (anames, ac)):
        for a, j in zip(nm, js): role[f'{s}_{a}'] = j; role[f'{o}_{a}'] = mate[j]
    def deep(j): return [j]+[q for c in kids[j] for q in deep(c)]
    for nm, e in (('toes', le), ('fingers', ae)):
        js = [q for c in e for q in deep(c) if w[q] > 0]; tips[f'{s}_{nm}'] = js; tips[f'{o}_{nm}'] = [mate[q] for q in js if q in mate]
    # the middle: from the bottom of the spine to the head
    root = [i for i in up(side(arms)[0]) if i in mid]; common = next(i for i in root if i in up(side(legs)[0]))
    chest = next(i for i in root if w[i] > 0); role['chest'] = chest
    waist = [i for i in root[root.index(chest)+1:root.index(common)+1] if w[i] > 0 and i != common]
    if waist: role['waist'] = waist[0]
    pel = [i for i in mid if w[i] > 0 and i not in (chest, *waist) and chest not in up(i) and np.linalg.norm(P[i]-P[side(legs)[0]]) < .3*tall]
    role['pelvis'] = max(pel, key=lambda i: w[i]) if pel else common
    ups = [i for i in mid if chest in up(i) and i != chest and w[i] > 0]; head = max(ups, key=lambda i: w[i]); role['head'] = head
    neck = [i for i in up(head)[1:] if i in ups]
    for k, i in enumerate(reversed(neck)): role['neck'+('' if len(neck) == 1 else str(k+1))] = i
    jaw = [i for i in ups if par[i] == head and turn[i] > 8]
    if jaw: role['jaw'] = max(jaw, key=lambda i: w[i])
    # the lowest bone above everything that moves in his own motions = carries the whole body
    slide = {j: max(float(np.ptp(np.array(c.tracks[j].translations), axis=0).max()) for c in clips.values() if j in c.tracks) for j in range(N) if any(j in c.tracks for c in clips.values())}
    body = [j for j, v in slide.items() if v > .02*tall]
    info = dict(P=P, weight=w, turn=turn, par=par, kids=kids, mate=mate, tall=tall, faces='+X' if ahead > 0 else '-X', body=body, spare=[i for i in range(N) if w[i] == 0 and turn[i] < .5])
    return role, tips, info


if __name__ == '__main__':
    if '--test' in sys.argv:
        role, tips, info = detect(*load('ROM/7/80'))
        hand = dict(pelvis=2, waist=22, chest=23, neck=69, head=70, r_thigh=4, r_shin=5, r_foot=8, l_thigh=13, l_shin=14, l_foot=17, r_clav=27, r_arm=29, r_fore=30, r_hand=33, l_clav=50, l_arm=52, l_fore=53, l_hand=56)
        for k, v in hand.items(): print(f'{k:8} by hand {v:3}  found', role.get(k), '' if role.get(k) == v else '   <-- differs')
        print(sum(role.get(k) == v for k, v in hand.items()), 'of', len(hand), 'tips', tips, 'extra', {k: v for k, v in role.items() if k not in hand}, 'faces', info['faces'], 'body', info['body'])
    else:
        spec = next((a for a in sys.argv[1:] if a[0] != '-'), 'ROM/97/68'); role, tips, info = detect(*load(spec, '--hd' in sys.argv))
        print(spec, len(info['par']), 'joints, faces', info['faces'], 'whole body moves on', info['body'])
        for k, v in role.items(): print(f'  {k:8} {v:3}  mesh {info["weight"][v]:6.0f}  turns up to {info["turn"][v]:4.0f}')
        print(' ', tips); print('  spacers', info['spare'])
