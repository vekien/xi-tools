"""A placed object's own collision follows it: moved with it, removed on request, and the
zone's whole collision cleared by a change-set. Runs Publish's placement step on the bytes of
pristine zones in memory; no DAT is written."""
import math
import struct

import pytest

from tests.conftest import _pristine

pytest.importorskip("xi.zone.xi_collision")

ZONES = ["ROM/1/41.DAT", "ROM/1/31.DAT"]     # Lower Jeuno, Southern San d'Oria


class Zone:
    def __init__(self, data: bytearray, table1):
        from xi.zone import xi_collision as C
        from xi.zone.xi_zonedef import parse_zonedef
        self.data = data
        sec = next(s for s in C.parse_sections(data) if s.type_code == C.SECTION_TYPE_ZONE_DEF)
        self.sec = bytearray(data[sec.start:sec.start + sec.size])
        self.n = C.decrypt_zone_objects(self.sec, 0x10, 0, len(self.sec), table1)
        self.zd = parse_zonedef(self.sec, 0x10, 0, len(self.sec))
        self.raw = C.parse_collision_raw(self.sec, 0x10, len(self.sec) - 0x10)
        self.cols, self.rows = C._grid_size(self.sec)
        self.blocks = tuple(self.sec[0x1C:0x20])
        self.meshes = {m.old_rel: m for m in self.raw.meshes}

    def trs(self, i):
        return struct.unpack_from("<9f", self.sec, 0x30 + i * self.zd.record_size + 0x10)

    def name(self, i):
        at = 0x30 + i * self.zd.record_size
        return bytes(self.sec[at:at + 16]).split(b"\0")[0].decode("latin1").strip()

    def owned(self):
        out = {}
        for g in self.raw.groups:
            for tf, m in g.pairs:
                out.setdefault((tf - self.raw.transforms_old_off) // 0xC0, set()).add(m)
        return out

    def world(self, i):
        """The object's collision vertices in the world, one list per mesh in chain order."""
        from xi.zone.xi_collision import _xform_point
        mat = struct.unpack_from("<16f", self.raw.transforms, i * 0xC0)
        return [[_xform_point(mat, v) for v in self.meshes[m].verts] for m in sorted(self.owned().get(i, ()))]

    def cells(self, i):
        """{mesh number in the object: cells listing it}"""
        tf = self.raw.transforms_old_off + i * 0xC0
        by_rel = {g.old_rel: g for g in self.raw.groups}
        order = {m: k for k, m in enumerate(sorted(self.owned().get(i, ())))}
        out = {k: set() for k in order.values()}
        for c, rel in enumerate(self.raw.map_u32[:self.cols * self.rows]):
            for t, m in (by_rel[rel].pairs if rel else ()):
                if t == tf:
                    out[order[m]].add(c)
        return out

    def check_groups(self):
        by_rel = {g.old_rel for g in self.raw.groups}
        assert all(rel == 0 or rel in by_rel for rel in self.raw.map_u32[:self.cols * self.rows])
        for g in self.raw.groups:
            assert g.pairs and (g.count_flags & 0x7FF) == len(g.pairs)


@pytest.fixture(scope="module")
def tables(root):
    from xi.zone.xi_decrypt import load_key_tables
    return load_key_tables(root / "FFXiMain.dll")


@pytest.fixture(scope="module", params=ZONES)
def zone(request, root, tables):
    if not (root / request.param).exists():
        pytest.skip(f"{request.param} not in this install")
    return Zone(bytearray(_pristine(root, request.param)), tables[0])


def publish(zone, tables, changes):
    from xi.zone.xi_apply_changes import _apply_placements
    data = bytearray(zone.data)
    stats = _apply_placements(data, changes, *tables)
    out = Zone(data, tables[0])
    out.check_groups()
    return out, stats


def picks(zone, shared):
    """Object indices with collision, inside the middle of the grid; ``shared`` = a later copy
    of a mesh name several placements use."""
    first = {}
    for i in range(zone.n):
        first.setdefault(zone.name(i), i)
    out = [i for i in sorted(zone.owned()) if i < zone.n and (first[zone.name(i)] != i) == shared
           and abs(zone.trs(i)[0]) < 200 and abs(zone.trs(i)[2]) < 200 and min(map(abs, zone.trs(i)[6:9])) > 0.05]
    return out[::max(1, len(out) // 3)][:3]


def modify(zone, i, move=(0, 0, 0), turn=(0, 0, 0), scale=(1, 1, 1), **extra):
    t = zone.trs(i)
    return {"op": "modify", "name": zone.name(i), "index": i, "pos": [a + b for a, b in zip(t[:3], move)],
            "rot": [a + b for a, b in zip(t[3:6], turn)], "scale": [a * b for a, b in zip(t[6:9], scale)], **extra}


def near(a, b, tol=0.02):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


@pytest.mark.parametrize("shared", [False, True])
def test_move_takes_collision_along(zone, tables, shared):
    objs = picks(zone, shared)
    assert objs
    step = (13.0, -2.5, 9.0)
    after, stats = publish(zone, tables, [modify(zone, i, move=step) for i in objs])
    assert stats["modified"] == stats["collision_moved"] == len(objs)
    for i in objs:
        for was, now in zip(zone.world(i), after.world(i), strict=True):
            assert all(near([a + b for a, b in zip(p, step)], q) for p, q in zip(was, now, strict=True))
    # Nothing else moved: the same matrices everywhere else.
    for i in range(zone.n):
        if i not in objs:
            assert zone.raw.transforms[i * 0xC0:(i + 1) * 0xC0] == after.raw.transforms[i * 0xC0:(i + 1) * 0xC0]


def test_turn_and_scale_follow_the_object(zone, tables):
    from xi.zone.xi_collision import _xform_point
    from xi.zone.xi_export import trs_matrix
    from xi.zone.xi_zonedef import _invert_affine
    for i in picks(zone, False):
        after, _ = publish(zone, tables, [modify(zone, i, turn=(0, math.pi / 3, 0), scale=(1.5, 1.5, 1.5))])
        old, new = (trs_matrix(t[:3], t[3:6], t[6:9]) for t in (zone.trs(i), after.trs(i)))
        inv = _invert_affine(old)
        ys = []
        for was, now in zip(zone.world(i), after.world(i), strict=True):
            for p, q in zip(was, now, strict=True):
                assert near(_xform_point(new, _xform_point(inv, p)), q, 0.05)
                ys.append(q[1])
        lo, hi = struct.unpack_from("<2f", after.raw.transforms, i * 0xC0 + 0xB4)
        assert lo <= min(ys) + 0.05 and hi >= max(ys) - 0.05


def out_of_reach(zone, i):
    """Cells one of the object's triangles stands in with no listing of its mesh in that cell
    or one next to it, which is as far as the client looks."""
    from xi.zone.xi_collision import _tri_cells
    out = 0
    for (_, cells), mesh, pts in zip(sorted(zone.cells(i).items()), sorted(zone.owned()[i]), zone.world(i), strict=True):
        near_ = {(c // zone.cols + dz) * zone.cols + c % zone.cols + dx
                 for c in cells for dz in (-1, 0, 1) for dx in (-1, 0, 1)}
        for a, b, c, _ in zone.meshes[mesh].tris:
            tri = (pts[a & 0x7FFF], pts[b & 0x3FFF], pts[c & 0x3FFF])
            out += len(_tri_cells(tri, zone.blocks, zone.cols, zone.rows, margin=-0.05) - near_)
    return out


def test_moved_collision_is_within_reach(zone, tables):
    objs = picks(zone, False)
    after, _ = publish(zone, tables, [modify(zone, i, move=(13.0, 0, 9.0)) for i in objs])
    assert all(after.cells(i) and out_of_reach(after, i) == 0 for i in objs)


def test_cell_rule_matches_retail(zone):
    """Retail keeps to the same rule, and ours lists about as much as retail does."""
    from xi.zone.xi_collision import _cells_for_mesh
    ours = theirs = 0
    for i in picks(zone, False) + picks(zone, True):
        assert out_of_reach(zone, i) == 0
        for mesh, pts in zip(sorted(zone.owned()[i]), zone.world(i), strict=True):
            ours += len(_cells_for_mesh(zone.meshes[mesh], pts, zone.blocks, zone.cols, zone.rows))
        theirs += sum(map(len, zone.cells(i).values()))
    assert theirs <= ours <= 1.5 * theirs, (ours, theirs)


def test_single_patch_goes_and_the_rest_stays(zone, tables):
    i = max(picks(zone, False), key=lambda i: len(zone.owned()[i]))
    meshes = sorted(zone.owned()[i])
    from xi.zone.xi_collision import patch_middle
    middle = [round(x, 4) for x in patch_middle(zone.meshes[meshes[1]])]
    after, stats = publish(zone, tables, [modify(zone, i, move=(5, 0, 0)), {
        "op": "clear-collision", "name": zone.name(i), "index": i, "patches": [middle]}])
    gone = len(meshes) - len(after.owned()[i])
    assert gone == stats["collision_patches_removed"] >= 1 and gone < len(meshes)
    assert {k: len(v) for k, v in after.owned().items() if k != i} == {
        k: len(v) for k, v in zone.owned().items() if k != i}


def test_group_words_carry_their_cell(zone, tables):
    after, _ = publish(zone, tables, [modify(zone, i, move=(13.0, 0, 9.0)) for i in picks(zone, False)])
    words = {g.old_rel: g.count_flags for g in after.raw.groups}
    for c, rel in enumerate(after.raw.map_u32[:after.cols * after.rows]):
        if rel:
            assert ((words[rel] >> 14) & 0x1FF, words[rel] >> 23) == (c % after.cols, c // after.cols)


def test_shared_name_without_index_goes_by_where_it_stood(zone, tables):
    i = picks(zone, True)[0]
    ch = modify(zone, i, move=(5, 0, 0), **{"from": {"pos": list(zone.trs(i)[:3])}})
    del ch["index"]
    after, _ = publish(zone, tables, [ch])
    assert near(after.trs(i)[:3], ch["pos"])


def test_clear_collision_keeps_the_object(zone, tables):
    i = picks(zone, True)[0]
    after, stats = publish(zone, tables, [{"op": "clear-collision", "name": zone.name(i), "index": i}])
    assert stats["collision_removed"] == 1
    assert after.trs(i) == zone.trs(i) and i not in after.owned()
    assert set(after.owned()) == set(zone.owned()) - {i}


def test_clear_beats_move(zone, tables):
    i = picks(zone, False)[0]
    after, stats = publish(zone, tables, [modify(zone, i, move=(5, 0, 0)),
                                          {"op": "clear-collision", "name": zone.name(i), "index": i}])
    assert i not in after.owned() and stats["collision_moved"] == 0


def test_change_set_clears_the_whole_zone(zone, tables, root, tmp_path, monkeypatch):
    """`clearCollision` in the change-set, through the whole Publish step, on a copy."""
    from xi.zone import xi_apply_changes as A
    dat = tmp_path / "zone.DAT"
    dat.write_bytes(bytes(zone.data))
    i = picks(zone, False)[0]
    res = A.apply_changes_data(dat, {"clearCollision": True, "placements": [modify(zone, i, move=(5, 0, 0))]})
    assert res["bakedCollision"]["removed"] == len(zone.raw.meshes)
    after = Zone(bytearray(dat.read_bytes()), tables[0])
    assert not after.owned() and near(after.trs(i)[:3], [zone.trs(i)[0] + 5, *zone.trs(i)[1:3]])


def test_leaf_lists_survive_a_clear(zone, tables):
    """A moved object's space-tree list sits after the grid; clearing the collision must keep it."""
    from xi.zone.xi_collision import clear_collision
    from xi.zone.xi_zonedef import parse_zonedef
    after, _ = publish(zone, tables, [modify(zone, i, move=(60, 0, 60)) for i in picks(zone, False)])
    cleared = clear_collision(after.sec)
    lists = [sorted(n.contained) for n in after.zd.nodes]
    assert [sorted(n.contained) for n in parse_zonedef(cleared, 0x10, 0, len(cleared)).nodes] == lists
