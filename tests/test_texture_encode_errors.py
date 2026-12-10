"""Texture encoding failures on a mesh import, and texconv's output found whatever the case of its
extension. Synthetic files and a stand-in for texconv; no install or texconv needed."""
from pathlib import Path

import pytest
from PIL import Image

from xi.entity.mesh import xi_import as mesh_import
from xi.utils import xi_core


def test_texconv_output_found_with_a_lower_case_extension(tmp_path, monkeypatch):
    # texconv under wine on Linux writes "<stem>.dds"; on Windows it writes "<stem>.DDS"
    def fake_run(texconv, args):
        out = Path(args[args.index("-o") + 1])
        (out / "tex.dds").write_bytes(b"DDS data")

    monkeypatch.setattr(xi_core, "run_texconv", fake_run)
    dest = tmp_path / "out" / "tex.dds"
    xi_core.convert_with_temp_output("texconv", ["-y"], dest, ".DDS")
    assert dest.read_bytes() == b"DDS data"


def test_texconv_output_still_needs_exactly_one_file(tmp_path, monkeypatch):
    monkeypatch.setattr(xi_core, "run_texconv", lambda texconv, args: None)
    with pytest.raises(RuntimeError, match="Expected exactly one .DDS file"):
        xi_core.convert_with_temp_output("texconv", ["-y"], tmp_path / "tex.dds", ".DDS")


def test_a_texture_that_cannot_be_encoded_stops_the_import(tmp_path, monkeypatch):
    png = tmp_path / "blade.png"
    Image.new("RGBA", (64, 64), (200, 120, 40, 255)).save(png)

    def no_texconv(*args, **kwargs):
        raise FileNotFoundError("texconv not found: texconv")

    monkeypatch.setattr(xi_core, "convert_png_to_dds", no_texconv)
    with pytest.raises(ValueError) as err:
        mesh_import.encode_texture_or_fail("blad", "wpn     blade   ", png, tmp_path)
    message = str(err.value)
    assert "'wpn     blade'" in message and "blade.png" in message
    assert "texconv not found" in message


def test_the_encoder_itself_still_returns_none_for_other_callers(tmp_path, monkeypatch):
    png = tmp_path / "blade.png"
    Image.new("RGBA", (64, 64), (200, 120, 40, 255)).save(png)
    monkeypatch.setattr(xi_core, "convert_png_to_dds",
                        lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("texconv not found")))
    assert mesh_import.encode_png_to_texture_section("blad", "wpn blade", png, tmp_path) is None
