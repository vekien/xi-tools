"""Labelled skeleton picture from detect.py's answer -> out/ifrit_skeleton.png"""
from taunt import *
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', s)
COL = dict(spine=(255, 214, 92), head=(255, 235, 235), r_arm=(255, 110, 190), l_arm=(80, 200, 255), r_leg=(190, 150, 255), l_leg=(110, 235, 150))
WORDS = dict(clav='Collarbone', arm='Upper arm', fore='Forearm', hand='Hand', thigh='Thigh', shin='Shin', hock='Heel (hock)', foot='Foot', toes='Toes', fingers='Claws', pelvis='Pelvis', waist='Waist', chest='Chest', head='Head', jaw='Jaw')
r = Ifrit(True); m = Model(r.data, r.secs); GROUP = {}
for k, j in r.role.items(): GROUP[j] = 'head' if k in ('head', 'jaw') or k[:4] == 'neck' else 'spine' if k[1] != '_' else k[:2]+('arm' if k[2:] in ('clav', 'arm', 'fore', 'hand') else 'leg')
for k, js in r.tips.items(): GROUP.update({j: k[:2]+('arm' if k[2:] == 'fingers' else 'leg') for j in js})
up = {}
for j in GROUP:                       # nearest named bone above, skipping spacers
    p = r.par[j]
    while p >= 0 and p not in GROUP: p = r.par[p]
    up[j] = p
for s in 'rl': up[r.role[s+'_thigh']] = r.role['pelvis']
up[r.role['waist']] = r.role['pelvis']


def view(g, yaw, size, target, dist, pitch=2, fov=30):
    im = Image.blend(shot(m, g, yaw, size=size, target=target, dist=dist, pitch=pitch, fov=fov), Image.new('RGB', size, (20, 22, 28)), .5); a, e = math.radians(yaw), math.radians(pitch)
    c = np.array([math.cos(a)*math.cos(e), -math.sin(e), math.sin(a)*math.cos(e)]); rt = np.array([-math.sin(a), 0, math.cos(a)]); u = np.cross(rt, c); u = u if u[1] < 0 else -u
    v = np.array([x.translation for x in g])-(np.array(target)+c*dist); foc = size[1]/2/math.tan(math.radians(fov/2)); z = -(v @ c); return im, np.stack([size[0]/2+foc*(v @ rt)/z, size[1]/2-foc*(v @ u)/z], 1)


def bones(im, P, skip=(), dot=5):
    S = 2; ov = im.resize((im.width*S, im.height*S)); d = ImageDraw.Draw(ov)
    for j, p in up.items():
        if p < 0 or j in skip: continue
        a, b = P[p]*S, P[j]*S; v = np.array([b[1]-a[1], a[0]-b[0]]); L = np.linalg.norm(v)
        if L > 4: v = v/L*min(L*.09, 13); mid = a+(b-a)*.18; d.polygon([tuple(a), tuple(mid+v), tuple(b), tuple(mid-v)], fill=COL[GROUP[j]], outline=(15, 15, 20))
    for j in GROUP:
        if j not in skip: x, y = P[j]*S; q = dot*S; d.ellipse([x-q, y-q, x+q, y+q], fill=COL[GROUP[j]], outline=(10, 10, 14), width=3)
    return ov.resize(im.size, Image.LANCZOS)


def labels(im, P, left, right, xl, xr, size=20, gap=32):
    d = ImageDraw.Draw(im); f = F(size)
    for items, x, s in ((left, xl, -1), (right, xr, 1)):
        items = sorted(items, key=lambda i: P[i[1]][1]); ys = [P[j][1] for _, j in items]
        for _ in range(400):
            for i in range(len(ys)-1):
                o = gap-(ys[i+1]-ys[i])
                if o > 0: ys[i] -= o/2; ys[i+1] += o/2
        for (t, j), y in zip(items, ys):
            d.line([(x-s*8, y), (x-s*30, y), tuple(P[j])], fill=COL[GROUP[j]], width=2); d.text((x-(d.textlength(t, font=f) if s < 0 else 0), y), t, font=f, fill=COL[GROUP[j]], anchor='lm')


def name(s, k, i=0):
    js = r.tips[f'{s}_{k}'] if k in ('toes', 'fingers') else [r.role[f'{s}_{k}']]; return f"{WORDS[k]} {min(js)}"+(f" to {max(js)}" if len(js) > 1 else ''), js[-1]


W, H, w2 = 1180, 1000, 860; g = world(r.joints)
im, P = view(g, 0, (W, H), (.2, -1.55, 0), 7.4); im = bones(im, P); limb = ('clav', 'arm', 'fore', 'hand', 'fingers', 'thigh', 'shin', 'hock', 'foot', 'toes')
labels(im, P, [name('r', k) for k in limb], [name('l', k) for k in limb], 165, W-165)
sd, Q = view(g, -90, (w2, H), (.42, -1.6, 0), 6.7); off = [j for j, k in GROUP.items() if k[:2] == 'l_' or k == 'r_arm']; sd = bones(sd, Q, off)
R_ = r.role; labels(sd, Q, [(f"Waist {R_['waist']}", R_['waist']), (f"Chest {R_['chest']}", R_['chest']), (f"Pelvis {R_['pelvis']}", R_['pelvis']), name('r', 'shin'), name('r', 'hock'), name('r', 'foot')],
    [(f"Head {R_['head']}", R_['head']), (f"Jaw {R_['jaw']}", R_['jaw']), (f"Neck {R_['neck1']} to {R_['neck3']}", R_['neck2']), name('r', 'toes')], 165, w2-150)
top = 70; out = Image.new('RGB', (W+w2, H+top), (20, 22, 28)); out.paste(im, (0, top)); out.paste(sd, (W, top)); d = ImageDraw.Draw(out)
d.text((24, 14), f'Ifrit: skeleton ({len(r.par)} bones, {len(GROUP)} of them named)', font=F(32), fill=(245, 245, 250)); d.text((W+16, top+12), 'Side view', font=F(20), fill=(235, 235, 240)); d.text((24, top+12), "Front view (his right is on the left)", font=F(20), fill=(235, 235, 240))
d.line((W, top, W, top+H), fill=(70, 74, 86), width=2); out.save('out/ifrit_skeleton.png'); print(out.size, len(GROUP), 'named', {j for j in range(len(r.par)) if j not in GROUP and r.info['weight'][j] > 0}, 'have mesh but no name')
