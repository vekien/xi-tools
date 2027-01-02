"""`xi tex import` keeps a DXT3 texture DXT3. A solid one (alpha nibble 15) exports with
alpha 255, which on its own would make the encoder pick DXT1. texconv is stubbed."""
from pathlib import Path

import pytest

import xi.tex.xi_import as tex_import
import xi.xi_config as cfg
from xi.entity.mesh.xi_import import build_texture_section
from xi.tex.xi_core import SECTION_TYPE_TEXTURE, parse_sections, parse_texture
from xi.tex.xi_export import export_textures
from xi.utils.xi_core import inspect_png_alpha

COLOUR = b"\x00\xf8\x00\x00" + bytes(4)


@pytest.mark.parametrize("dxt1, block, want", [
    (False, b"\xff" * 8 + COLOUR, "DXT3"),
    (True, COLOUR, None),
], ids=["dxt3", "dxt1"])
def test_solid_texture_round_trip_keeps_dxt3(tmp_path: Path, monkeypatch, dxt1, block, want):
    monkeypatch.setattr(cfg, "FFXI_DIR", str(tmp_path))
    monkeypatch.setattr(cfg, "FFXI_PIVOT_DIR", "")
    dat = tmp_path / "1.DAT"
    dat.write_bytes(build_texture_section("tex0", "solid", 4, 4, block, dxt1))
    out = tmp_path / "png"
    assert export_textures(dat, out) == ["solid.png"]
    assert not inspect_png_alpha(out / "solid.png").has_alpha

    asked = []

    def encode(section_id, name, png, tmp, force_format=None):
        asked.append(force_format)
        return build_texture_section(section_id, name, 4, 4, block, dxt1)

    monkeypatch.setattr(tex_import, "encode_png_to_texture_section", encode)
    assert tex_import.import_textures(dat, [out / "solid.png"])["updated"] == ["solid"]
    assert asked == [want]
    data = dat.read_bytes()
    sec = next(s for s in parse_sections(bytearray(data)) if s.type_code == SECTION_TYPE_TEXTURE)
    assert set(parse_texture(data, sec).rgba[3::4]) == {255}
