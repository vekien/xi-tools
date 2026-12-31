"""Small CPU renderer (numpy only, no GPU) for posed frames. up = -Y, he faces +X, sword hand is -Z."""
from rig import *
from PIL import Image, ImageDraw


class Model:
    def __init__(self, data, secs):
        from xi.entity.mesh.xi_export import parse_textures
        tex = parse_textures(data, secs)
        self.tex = {k: np.frombuffer(t.rgba, np.uint8).reshape(t.height, t.width, 4).astype(np.float32)
                    for k, t in tex.items()}
        self.names = list(self.tex)
        J0, J1, P0, P1, W, N0, N1, UV, T, S = ([] for _ in range(10))
        for sname, V, prims in meshes(data, secs):
            for p in prims:
                ti = self.names.index(p.material_name) if p.material_name in self.tex else -1
                for c in p.corners:
                    v = V[c.vertex_index]
                    if c.mirrored:
                        j0, j1 = v.mirrored_joint_index0, v.mirrored_joint_index1
                        f0, f1 = v.joint_ref0.flip_axis, v.joint_ref1.flip_axis
                        a = [X.flip_vec3(v.p0, f0), X.flip_vec3(v.p1, f1), X.flip_vec3(v.n0, f0), X.flip_vec3(v.n1, f1)]
                    else:
                        j0, j1 = v.joint_index0, v.joint_index1
                        a = [v.p0, v.p1, v.n0, v.n1]
                    w1 = v.weight1
                    J0.append(j0); J1.append(j1 if w1 > 0 else 0)
                    P0.append(a[0]); P1.append(a[1] if w1 > 0 else (0, 0, 0))
                    N0.append(a[2]); N1.append(a[3] if w1 > 0 else (0, 0, 0))
                    W.append((v.weight0, max(w1, 0))); UV.append(c.uv); T.append(ti); S.append(sname.startswith('wep'))
        A = np.array
        self.j0, self.j1, self.w = A(J0), A(J1), A(W, float)
        self.p0, self.p1, self.n0, self.n1 = A(P0, float), A(P1, float), A(N0, float), A(N1, float)
        self.uv, self.t, self.wep = A(UV, float), A(T)[::3], A(S)

    def skin(self, g):
        R = np.array([qmat(x.rotation) for x in g]); t = np.array([x.translation for x in g])
        rot = lambda j, v: np.einsum('nij,nj->ni', R[j], v)
        p = rot(self.j0, self.p0) + t[self.j0] * self.w[:, :1] + rot(self.j1, self.p1) + t[self.j1] * self.w[:, 1:]
        n = rot(self.j0, self.n0) * self.w[:, :1] + rot(self.j1, self.n1) * self.w[:, 1:]
        return p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)


def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)],
                     [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def raster(sx, sy, d, W, H):
    """-> (tri index or -1, barycentrics) per pixel, nearest wins. sx.. are (T,3)."""
    x0 = np.clip(np.floor(sx.min(1)), 0, W).astype(int); x1 = np.clip(np.ceil(sx.max(1)) + 1, 0, W).astype(int)
    y0 = np.clip(np.floor(sy.min(1)), 0, H).astype(int); y1 = np.clip(np.ceil(sy.max(1)) + 1, 0, H).astype(int)
    w, h = x1 - x0, y1 - y0
    n = np.maximum(w, 0) * np.maximum(h, 0)
    ti = np.repeat(np.arange(len(n)), n)
    k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    px, py = x0[ti] + k % w[ti], y0[ti] + k // w[ti]
    X_, Y_ = px + .5, py + .5
    ax, ay, bx, by, cx, cy = sx[:, 0], sy[:, 0], sx[:, 1], sy[:, 1], sx[:, 2], sy[:, 2]
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); det = np.where(abs(det) < 1e-9, 1e-9, det)
    b0 = ((by - cy)[ti] * (X_ - cx[ti]) + (cx - bx)[ti] * (Y_ - cy[ti])) / det[ti]
    b1 = ((cy - ay)[ti] * (X_ - cx[ti]) + (ax - cx)[ti] * (Y_ - cy[ti])) / det[ti]
    b2 = 1 - b0 - b1
    ok = (b0 >= 0) & (b1 >= 0) & (b2 >= 0)
    ti, px, py, b = ti[ok], px[ok], py[ok], np.stack([b0[ok], b1[ok], b2[ok]], 1)
    z = (b * d[ti]).sum(1)
    o = np.argsort(-z, kind='stable')
    pix = py[o] * W + px[o]
    idx = np.full(W * H, -1); bb = np.zeros((W * H, 3))
    idx[pix] = ti[o]; bb[pix] = b[o]
    return idx, bb


def shot(model, g, yaw=-35, size=(300, 360), target=(0, -3.6, 0), dist=17, fov=30, pitch=4, ss=2, label=None, floor=0.0, scroll=0.0):
    W, H = size[0] * ss, size[1] * ss
    p, n = model.skin(g)
    a, e = math.radians(yaw), math.radians(pitch)
    c = np.array([math.cos(a) * math.cos(e), -math.sin(e), math.sin(a) * math.cos(e)])      # toward camera
    r = np.array([-math.sin(a), 0, math.cos(a)]); u = np.cross(r, c); u = u if u[1] < 0 else -u
    eye = np.array(target) + c * dist
    foc = H / 2 / math.tan(math.radians(fov / 2))

    def proj(q):
        v = q - eye; z = -(v @ c)
        return W / 2 + foc * (v @ r) / z, H / 2 - foc * (v @ u) / z, z
    # floor
    ys, xs = np.mgrid[0:H, 0:W]
    dirs = ((xs + .5 - W / 2) / foc)[..., None] * r - ((ys + .5 - H / 2) / foc)[..., None] * u - c
    tt = (floor - eye[1]) / np.where(abs(dirs[..., 1]) < 1e-6, 1e-6, dirs[..., 1])
    hit = eye + dirs * tt[..., None]; on = (tt > 0) & (tt < 60)
    img = np.full((H, W, 3), (34, 36, 42), float)
    grid = (((hit[..., 0]+scroll) % 1 < .05) | (hit[..., 2] % 1 < .05))
    fade = np.clip(1 - np.linalg.norm(hit[..., [0, 2]], axis=-1) / 14, 0, 1)[..., None]
    fl = np.where(grid[..., None], (92, 96, 106), (58, 61, 69)) * fade + np.array((34, 36, 42)) * (1 - fade)
    img[on] = fl[on]
    # shadow: mesh flattened onto the floor
    sh = p.copy(); height = floor - sh[:, 1]; sh[:, 0] -= height * .12; sh[:, 2] += height * .12; sh[:, 1] = floor
    x, y, z = (q.reshape(-1, 3) for q in proj(sh))
    si, _ = raster(x, y, z, W, H); m = (si >= 0).reshape(H, W) & on; img[m] *= .45
    x, y, z = (q.reshape(-1, 3) for q in proj(p))
    idx, bb = raster(x, y, z, W, H)
    hitp = np.nonzero(idx >= 0)[0]; ti = idx[hitp]; b = bb[hitp]
    iz = b / z[ti]; b = iz / iz.sum(1, keepdims=True)
    uv = np.einsum('nk,nkj->nj', b, model.uv.reshape(-1, 3, 2)[ti]); nn = np.einsum('nk,nkj->nj', b, n.reshape(-1, 3, 3)[ti])
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)
    col = np.full((len(ti), 3), 120.)
    for k, name in enumerate(model.names):
        s = model.t[ti] == k
        if s.any():
            tx = model.tex[name]; h_, w_ = tx.shape[:2]
            col[s] = tx[(uv[s, 1] % 1 * h_).astype(int) % h_, (uv[s, 0] % 1 * w_).astype(int) % w_, :3]
    key = c * .6 + r * -.5 + np.array([0, -.7, 0]); key /= np.linalg.norm(key)
    rim = -c * .7 + r * .7 + np.array([0, -.4, 0]); rim /= np.linalg.norm(rim)
    lit = .55 + 1.5 * np.clip(nn @ key, 0, 1)[:, None]
    out = col * lit * 1.25 + 14 + np.clip(nn @ rim, 0, 1)[:, None] ** 2 * np.array((70, 80, 120))
    img.reshape(-1, 3)[hitp] = out
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    if label:
        ImageDraw.Draw(im).text((6, 4), label, fill=(255, 255, 255))
    return im


def sheet(ims, cols):
    w, h = ims[0].size; rows = -(-len(ims) // cols)
    s = Image.new('RGB', (w * cols, h * rows))
    for i, im in enumerate(ims):
        s.paste(im, (i % cols * w, i // cols * h))
    return s
