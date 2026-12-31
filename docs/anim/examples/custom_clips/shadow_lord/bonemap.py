"""Labelled skeleton picture -> out/shadow_lord_skeleton.png"""
from pose import *
from render import Model, shot
from PIL import Image, ImageDraw, ImageFont
r = Rig(hd=True); m = Model(r.data, r.secs)
F = lambda s, b=False: ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if b else 'segoeui.ttf'), s)
COL = dict(spine=(255, 214, 92), head=(255, 150, 70), rarm=(255, 92, 110), larm=(80, 200, 255), rleg=(255, 130, 220),
           lleg=(110, 235, 150), sword=(235, 235, 245), helper=(170, 150, 255))
GROUP = {}
for k, v in dict(spine=(0, 1, 2, 3, 12, 21, 22, 23, 24, 68, 75), head=(69, 70, 71, 72, 73, 74), rarm=(27, 28, 29, 30, 31, 32, 33, 34, *range(35, 43)),
                 larm=(50, 51, 52, 53, 54, 55, 56, 57, *range(58, 66)), rleg=(4, 5, 6, 8, 9, 10), lleg=(13, 14, 15, 17, 18, 19),
                 sword=(43, 44, 45), helper=(7, 11, 16, 20, 25, 26, 46, 47, 48, 49, 66, 67)).items():
    for j in v: GROUP[j] = k
assert sorted(GROUP) == list(range(76))


def view(ctrl, yaw, size, target, dist, pitch=2, fov=30, joints=None):
    rot, tra, info = r.pose(ctrl)
    g = X.compute_global_transforms([X.Joint(j.index, j.parent_index, quat(rot[j.index]) if j.index in rot else j.rotation,
        tuple(map(float, tra[j.index])) if j.index in tra else j.translation) for j in r.joints])
    im = shot(m, g, yaw, size=size, target=target, dist=dist, pitch=pitch, fov=fov)
    im = Image.blend(im, Image.new('RGB', size, (20, 22, 28)), .5)
    a, e = math.radians(yaw), math.radians(pitch)
    c = np.array([math.cos(a)*math.cos(e), -math.sin(e), math.sin(a)*math.cos(e)]); rt = np.array([-math.sin(a), 0, math.cos(a)])
    u = np.cross(rt, c); u = u if u[1] < 0 else -u
    v = np.array([x.translation for x in g])-(np.array(target)+c*dist); foc = size[1]/2/math.tan(math.radians(fov/2)); z = -(v @ c)
    return im, np.stack([size[0]/2+foc*(v @ rt)/z, size[1]/2-foc*(v @ u)/z], 1)


def bones(im, P, only=None, dot=5, nums=False, skip=()):
    S = 2; ov = im.resize((im.width*S, im.height*S)); d = ImageDraw.Draw(ov)
    order = [j for j in range(76) if (only is None or j in only) and j not in skip]
    for j in order:
        p = r.par[j]
        if p >= 0 and (only is None or p in only) and p not in (0,) and (GROUP[j] != 'helper' or GROUP[p] == 'helper'):
            a, b = P[p]*S, P[j]*S; n = np.array([b[1]-a[1], a[0]-b[0]]); L = np.linalg.norm(n)
            if L < 4: continue
            n = n/L*min(L*.09, 13); mid = a+(b-a)*.18
            d.polygon([tuple(a), tuple(mid+n), tuple(b), tuple(mid-n)], fill=COL[GROUP[p]], outline=(15, 15, 20))
    for j in order:
        x, y = P[j]*S; q = dot*S*(.7 if GROUP[j] == 'helper' else 1)
        d.ellipse([x-q, y-q, x+q, y+q], fill=COL[GROUP[j]], outline=(10, 10, 14), width=3)
    return ov.resize(im.size, Image.LANCZOS)


def labels(im, P, left, right, xl, xr, size=21, gap=31):
    """left/right: [(text, joint)] sorted down the page, pushed apart, joined to the bone by a line."""
    d = ImageDraw.Draw(im); f = F(size, True)
    for items, x, side in ((left, xl, 'l'), (right, xr, 'r')):
        items = sorted(items, key=lambda i: P[i[1]][1]); ys = [P[j][1] for _, j in items]
        for _ in range(400):
            for i in range(len(ys)-1):
                o = gap-(ys[i+1]-ys[i])
                if o > 0: ys[i] -= o/2; ys[i+1] += o/2
        for (t, j), y in zip(items, ys):
            w = d.textlength(t, font=f); col = COL[GROUP[j]]
            tx = x-w if side == 'l' else x
            ex = x+8 if side == 'l' else x-8; kx = ex+22 if side == 'l' else ex-22
            d.line([(ex, y), (kx, y), tuple(P[j])], fill=col, width=2); d.text((tx, y), t, font=f, fill=col, anchor='lm')


if __name__ == '__main__':
    A = dict(r_arm=(-34, 0, 6), l_arm=(34, 0, 0), r_hand=(28, 0, 0))
    W, H = 1420, 1120
    im, P = view(A, 0, (W, H), (0, -3.05, .1), 15)
    im = bones(im, P, skip=[*range(58, 66), *range(35, 43)])
    labels(im, P,
        [('Neck 69', 69), ('Collarbone 27', 27), ('Shoulder armour 47', 47), ('Upper arm 29', 29), ('Biceps 46', 46), ('Forearm 30', 30), ('Right hand 33', 33),
         ('Right hip 3', 3), ('Thigh 4', 4), ('Kneecap 11', 11), ('Shin 5', 5), ('Foot 8', 8), ('Toes 10', 10), ('Sword 43, 44', 44)],
        [('Head 70', 70), ('Collarbone 50', 50), ('Shoulder armour 67', 67), ('Upper arm 52', 52), ('Biceps 66', 66), ('Forearm 53', 53), ('Left hand 56', 56),
         ('Chest 23', 23), ('Waist 21, lower torso 22', 22), ('Pelvis 2', 2), ('Left hip 12', 12), ('Thigh 13', 13), ('Kneecap 20', 20), ('Shin 14', 14), ('Foot 17', 17), ('Toes 19', 19), ('Root 0', 0)],
        230, W-250)
    w2 = 700
    sd, Q = view({}, -90, (w2, 640), (.35, -3.0, 0), 15)
    sd = bones(sd, Q, skip=[*range(58, 66), *range(35, 43), 50, 51, 52, 53, 54, 55, 56, 57, 48, 49, 66, 67], dot=4)
    labels(sd, Q, [('Chest 23', 23), ('Pelvis 2', 2), ('Hips 3, 12', 3), ('Shin 5', 5), ('Foot 8', 8)],
           [('Head 70', 70), ('Neck 69', 69), ('Sword 43, 44', 44), ('Toes 10', 10)], 165, w2-155, size=18, gap=27)
    hands = []
    for title, hand, rng, yaw, pit in (('Right hand (grips the sword)', 33, range(35, 43), -40, 5), ('Left hand (opens and closes)', 56, range(58, 66), 20, 0)):
        rot, tra, info = r.pose({}); c = np.mean([info['T'][j] for j in (hand, *rng)], 0)
        hi, hp = view({}, yaw, (w2//2, 440), tuple(c), 5.2, pitch=pit, fov=19)
        hi = bones(hi, hp, only=[hand, *rng, r.par[hand]], dot=5)
        d = ImageDraw.Draw(hi); ctr = np.mean([hp[j] for j in rng], 0)
        ring = sorted((hand, *rng), key=lambda j: math.atan2(*(hp[j]-ctr)[::-1])); y0 = ctr
        for k, side in ((0, -1), (1, 1)):
            js = sorted([j for j in (hand, *rng) if (hp[j][0] >= np.median([hp[q][0] for q in (hand, *rng)])) == bool(k)], key=lambda j: hp[j][1])
            for i, j in enumerate(js):
                x = 42 if k == 0 else w2//2-42; y = 110+i*62
                d.line([(x-side*20, y), tuple(hp[j])], fill=COL[GROUP[j]], width=2)
                d.text((x, y), str(j), font=F(20, True), fill=COL[GROUP[j]], anchor='mm')
        d.text((14, 12), title, font=F(19, True), fill=(235, 235, 240)); hands.append(hi)
    top, foot = 74, 62
    out = Image.new('RGB', (W+w2, H+top+foot), (20, 22, 28)); d = ImageDraw.Draw(out)
    out.paste(im, (0, top)); out.paste(sd, (W, top)); out.paste(hands[0], (W, top+680-0)); out.paste(hands[1], (W+w2//2, top+680))
    d.rectangle([W, top+640, W+w2, top+680], fill=(20, 22, 28))
    ImageDraw.Draw(out).text((W+14, top+10), 'Side view, idle pose', font=F(19, True), fill=(235, 235, 240))
    for a in ((W, top, W, top+H), (W, top+660, W+w2, top+660), (W+w2//2, top+660, W+w2//2, top+H)): d.line(a, fill=(70, 74, 86), width=2)
    d.text((24, 16), 'The Shadow Lord: skeleton (76 bones)', font=F(32, True), fill=(245, 245, 250))
    x = 24
    for k, t in (('spine', 'Hips and spine'), ('head', 'Neck and head'), ('rarm', 'Right arm'), ('larm', 'Left arm'), ('rleg', 'Right leg'), ('lleg', 'Left leg'),
                 ('sword', 'Sword'), ('helper', 'Follows another bone (armour, biceps, kneecaps)')):
        y = top+H+foot//2; d.ellipse([x, y-8, x+16, y+8], fill=COL[k]); d.text((x+25, y), t, font=F(21), fill=(225, 225, 232), anchor='lm')
        x += 60+d.textlength(t, font=F(21))
    out.save('out/shadow_lord_skeleton.png'); print(out.size)
