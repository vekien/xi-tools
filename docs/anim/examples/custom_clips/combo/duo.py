"""Two models in one picture. Everything here is in the Shadow Lord's space; the second model is turned to face him and moved GAP ahead."""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(H/'ifrit'), str(H/'shadow_lord')]
from render import *


class Duo:
    def __init__(self, a, b):
        self.a, self.b = a, b; self.tex = {('a', k): v for k, v in a.tex.items()} | {('b', k): v for k, v in b.tex.items()}; self.names = list(self.tex)
        self.uv = np.concatenate([a.uv, b.uv]); self.t = np.concatenate([a.t, np.where(b.t < 0, -1, b.t+len(a.names))])

    def skin(self, g):
        ga, gb, gap = g; p, n = self.a.skin(ga); q, m = self.b.skin(gb); return np.concatenate([p, q*[-1, 1, -1]+[gap, 0, 0]]), np.concatenate([n, m*[-1, 1, -1]])
