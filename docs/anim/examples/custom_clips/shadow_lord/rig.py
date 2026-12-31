"""Rig access for The Shadow Lord (ROM/7/80, ROM/7/81). Reads only; every write goes to out/."""
import sys, math
from pathlib import Path
import numpy as np
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'pyproject.toml').exists())
sys.path.insert(0, str(ROOT / 'src'))
import xi.xi_config as cfg
from xi.entity.anim import xi_export as X
from xi.entity.mesh.xi_export import resolve_dat_path


def load(spec='ROM/7/80', hd=False):
    p = Path(cfg.FFXI_HD_DIR) / (spec + '.DAT') if hd else resolve_dat_path(spec)
    data = Path(p).read_bytes()
    secs = X.parse_sections(data)
    joints = X.parse_skeleton(data, next(s for s in secs if s.type_code == 0x29))
    clips = {s.name.rstrip('\0 '): X.parse_animation(data, s) for s in secs if s.type_code == 0x2B}
    return data, secs, joints, clips


def world(joints, clip=None, f=0.0):
    j = X.pose_joints_at_playback_frame(joints, clip, f) if clip else joints
    return X.compute_global_transforms(j)


def meshes(data, secs):
    out = []
    for s in secs:
        if s.type_code == 0x2A:
            out.append((s.name, *X.parse_mesh(data, s)))
    return out
