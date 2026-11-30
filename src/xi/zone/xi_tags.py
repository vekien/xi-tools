#!/usr/bin/env python3
"""``xi zone tags``: renderer tags stored inside a zone DAT, keyed by mesh name.

A tag is a note for a custom renderer (VanaCore): "this mesh is a mirror". The game
itself never sees it. The tags are one extra section at the very end of the file, after
the ``0x00`` that closes the root directory::

    +0x00  "xtag"                    section FourCC
    +0x04  u32 info                  type 0x0D, size in 16-byte units (xi.common.xi_section)
    +0x08  8 zero bytes
    +0x10  "XIZTAGS1"                magic
    +0x18  u32 length of the JSON
    +0x1C  u32 0
    +0x20  UTF-8 JSON, zero-padded to 16 bytes

Why that spot cannot upset the client (FFXiMain, 2026 unpack):

- The loader (``0x10073240``) is the only caller of the section factory (``0x10071080``).
  It leaves its loop at the ``0x00`` that closes the root directory, so a section after
  it never becomes a resource. xi-tools has seen the same in game: meshes appended past
  that terminator load without error and are simply never drawn (xi_apply_changes).
- Should a section like this ever sit inside the root anyway, type ``0x0D`` has no case in
  the factory's jump table (``0x10071724``): it falls to the plain base resource, the
  same class the ``0x00`` terminators get a few dozen of in every zone, whose open handler
  (``0x10071bc0``) is a bare ``ret``.

A reader walks the sections to the end of the file (not just to the root's end), takes
the ``0x0D`` one whose body starts with the magic, and parses the JSON.

Tools that splice new sections in "before the trailing terminators" must not find ours
in the way, or they would append past the end: ``split_tags`` takes it off first and
``with_tags`` puts it back last, which is what ``apply_changes_data`` does.
"""

from __future__ import annotations

import json
import re
import struct
from pathlib import Path

import click

from xi.common.xi_section import encode_section_meta
from xi.entity.anim.xi_export import parse_sections
from xi.entity.mesh.xi_export import resolve_dat_path

SCHEMA = "xi.zone-tags.v1"
TAG_FOURCC = b"xtag"
TAG_TYPE = 0x0D
TAG_MAGIC = b"XIZTAGS1"
TAG_HEADER = 0x10                   # magic + length + reserved, before the JSON
MAX_JSON = 0x40000                  # 256 KB: far past any real zone, short of anything costly

SECTION_DIR = 0x01
SECTION_END = 0x00
SECTION_ZONE_MESH = 0x2E

_WORD = re.compile(r"[a-z0-9][a-z0-9_.:-]{0,31}\Z")
_MESH = re.compile(r"[\x21-\x7e](?:[\x20-\x7e]{0,14}[\x21-\x7e])?\Z")     # a 0x2E name: 1-16 printable


class TagError(ValueError):
    """Tags that can't be read, or that this DAT can't hold."""


# ── the tags themselves ──────────────────────────────────────────────────────

def _word(v, what: str) -> str:
    w = str(v).strip().lower()
    if not _WORD.match(w):
        raise TagError(f"{what} {v!r}: use 1-32 of a-z 0-9 _ . : - (starting with a letter or digit)")
    return w


def clean_record(rec, mesh: str = "") -> dict:
    """One mesh's record as it is stored: ``{"tags": [...], "props": {...}}``, words lower-cased,
    duplicates dropped, empty halves left out. A bare list is read as the tags."""
    where = f"mesh {mesh!r}: " if mesh else ""
    if isinstance(rec, (list, tuple)):
        rec = {"tags": list(rec)}
    if not isinstance(rec, dict):
        raise TagError(f"{where}expected {{\"tags\": [...], \"props\": {{...}}}}, got {type(rec).__name__}")
    extra = set(rec) - {"tags", "props"}
    if extra:
        raise TagError(f"{where}unknown field {sorted(extra)[0]!r}")
    tags, props = rec.get("tags") or [], rec.get("props") or {}
    if not isinstance(tags, (list, tuple)):
        raise TagError(f"{where}\"tags\" must be a list")
    if not isinstance(props, dict):
        raise TagError(f"{where}\"props\" must be an object")
    out: dict = {}
    words = list(dict.fromkeys(_word(t, f"{where}tag") for t in tags))
    if words:
        out["tags"] = words
    kept: dict = {}
    for k, v in props.items():
        key = _word(k, f"{where}property")
        if isinstance(v, bool) or isinstance(v, int):
            kept[key] = v
        elif isinstance(v, float):
            if v != v or v in (float("inf"), float("-inf")):
                raise TagError(f"{where}property {key!r} isn't a finite number")
            kept[key] = v
        elif isinstance(v, str) and v.strip() and len(v) <= 128 and v.isprintable() and "," not in v:
            kept[key] = v.strip()
        else:
            raise TagError(f"{where}property {key!r} must be a number, true/false or short text without commas")
    if kept:
        out["props"] = kept
    return out


def clean_tags(meshes: dict | None) -> dict:
    """``{mesh: record}`` checked and normalised; meshes left with nothing are dropped."""
    if meshes is not None and not isinstance(meshes, dict):
        raise TagError("the tags must be an object of mesh name -> tags")
    out: dict = {}
    for name in sorted(meshes or {}):
        key = str(name).strip()
        if not _MESH.match(key):
            raise TagError(f"{name!r} isn't a zone mesh name (1-16 printable ASCII characters)")
        rec = clean_record(meshes[name], key)
        if rec:
            out[key] = rec
    return out


def parse_tag_text(text: str) -> dict:
    """``"mirror, reflect=0.9"`` -> a record: words are tags, ``key=value`` are properties."""
    tags: list = []
    props: dict = {}
    for part in (p.strip() for p in text.split(",")):
        if not part:
            continue
        if "=" not in part:
            tags.append(part)
            continue
        k, v = (s.strip() for s in part.split("=", 1))
        if v.lower() in ("true", "false"):
            props[k] = v.lower() == "true"
            continue
        try:
            num = float(v)
            props[k] = int(num) if num.is_integer() and "." not in v and "e" not in v.lower() else num
        except (ValueError, OverflowError):
            props[k] = v
    return clean_record({"tags": tags, "props": props})


def format_record(rec: dict) -> str:
    """The inverse of ``parse_tag_text``, for listings."""
    def val(v):
        return str(v).lower() if isinstance(v, bool) else str(v)
    return ", ".join([*rec.get("tags", []), *(f"{k}={val(v)}" for k, v in rec.get("props", {}).items())])


# ── the section ──────────────────────────────────────────────────────────────

def _tag_sections(data) -> list:
    return [s for s in parse_sections(data)
            if s.type_code == TAG_TYPE and bytes(data[s.data_start:s.data_start + len(TAG_MAGIC)]) == TAG_MAGIC]


def read_tags(data) -> dict:
    """``{mesh: record}`` from a DAT's bytes; empty when it carries none."""
    secs = _tag_sections(data)
    if not secs:
        return {}
    s = secs[-1]
    room = s.size - 0x10 - TAG_HEADER
    length = struct.unpack_from("<I", data, s.data_start + len(TAG_MAGIC))[0]
    if length > room:
        raise TagError(f"the tag section at {s.start:#x} says {length} bytes of JSON but has room for {room}")
    at = s.data_start + TAG_HEADER
    try:
        doc = json.loads(bytes(data[at:at + length]).decode("utf-8"))
    except ValueError as exc:
        raise TagError(f"the tag section at {s.start:#x} isn't valid JSON: {exc}") from None
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise TagError(f"the tag section at {s.start:#x} isn't {SCHEMA}")
    return clean_tags(doc.get("meshes"))


def strip_tags(data) -> bytes:
    """The DAT without its tag section, readable or not."""
    out = bytes(data)
    for s in reversed(_tag_sections(out)):
        out = out[:s.start] + out[s.start + s.size:]
    return out


def split_tags(data) -> tuple[bytes, dict]:
    """``(the DAT without its tag section, its tags)``."""
    return strip_tags(data), read_tags(data)


def encode_tag_section(meshes: dict) -> bytes:
    body = json.dumps({"schema": SCHEMA, "meshes": clean_tags(meshes)},
                      separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")
    if len(body) > MAX_JSON:
        raise TagError(f"the tags are {len(body):,} bytes; the limit is {MAX_JSON:,}")
    payload = TAG_MAGIC + struct.pack("<II", len(body), 0) + body
    payload += bytes(-len(payload) % 0x10)
    info = encode_section_meta(0x10 + len(payload), TAG_TYPE, what="tag section")
    return TAG_FOURCC + struct.pack("<I", info) + bytes(8) + payload


def _check_root_closed(data) -> None:
    """Refuse a DAT whose end isn't the end of its sections, or whose root directory isn't closed:
    only past a closed root is the tag section out of the client's reach."""
    secs = parse_sections(data)
    end = secs[-1].start + secs[-1].size if secs else 0
    if not secs or end != len(data):
        raise TagError(f"the DAT's sections end at {end:#x}, not at the end of the file ({len(data):#x}): "
                       "a section added there wouldn't be found. Nothing written.")
    depth = 0
    for s in secs:
        if s.type_code == SECTION_DIR:
            depth += 1
        elif s.type_code == SECTION_END:
            depth -= 1
            if depth <= 0:
                return
    raise TagError("the DAT's root directory is never closed, so the client would read a section added "
                   "at the end. Nothing written.")


def with_tags(data, meshes: dict) -> bytes:
    """The DAT with exactly these tags: any section it had is replaced, and no tags means none."""
    bare = strip_tags(data)
    meshes = clean_tags(meshes)
    if not meshes:
        return bare
    _check_root_closed(bare)
    out = bare + encode_tag_section(meshes)
    if read_tags(out) != meshes or out[:len(bare)] != bare:
        raise TagError("the tag section didn't read back as written. Nothing written.")
    return out


def mesh_names(data, table1: bytes, table2: bytes) -> set[str]:
    """The names of a zone DAT's 0x2E meshes (``data`` is left as it was)."""
    from xi.zone.xi_decrypt import decrypt_zone_mesh
    buf = bytearray(data)
    names: set[str] = set()
    for s in parse_sections(data):
        if s.type_code != SECTION_ZONE_MESH:
            continue
        decrypt_zone_mesh(buf, s.data_start, table1, table2)
        raw = bytes(buf[s.data_start + 0x10:s.data_start + 0x20]).split(b"\x00", 1)[0]
        name = raw.decode("ascii", "replace").strip()
        if name:
            names.add(name)
    return names


# ── command ──────────────────────────────────────────────────────────────────

@click.command("tags")
@click.argument("dat_path", metavar="DAT")
@click.option("--set", "sets", multiple=True, metavar="MESH=TAGS",
              help="Replace one mesh's tags: words are tags, key=value are properties "
                   "(\"mirror, reflect=0.9\"). Nothing after the = removes them. Repeatable.")
@click.option("--clear", is_flag=True, help="Remove every tag first (alone: take the tag section out).")
@click.option("--force", is_flag=True, help="Allow --set on a mesh this DAT doesn't have.")
@click.option("--dry-run", is_flag=True, help="Report what would change, write nothing.")
@click.option("--json", "as_json", is_flag=True, help="Print the DAT's tags as JSON.")
def cmd(dat_path, sets, clear, force, dry_run, as_json):
    """Show or set the renderer tags stored in a zone DAT, by mesh name.

    The tags are for a custom renderer such as VanaCore; the game's own client never
    reads them. Without --set or --clear this only lists them. The DAT keeps its .base.

    \b
    Examples:
      xi zone tags ROM/1/41
      xi zone tags ROM/1/41 --set "xi_mirror=mirror, reflect=0.9"
      xi zone tags ROM/1/41 --set xi_mirror=
      xi zone tags ROM/1/41 --clear --dry-run
    """
    import xi.xi_config as cfg
    try:
        dat = Path(resolve_dat_path(dat_path))
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc)) from None
    try:
        src = Path(cfg.read_path_for(dat))
        data = src.read_bytes()
        if not data:
            raise TagError(f"{src} is empty")
        old = read_tags(data)
        new = {} if clear else dict(old)
        for item in sets:
            mesh, eq, text = item.partition("=")
            mesh = mesh.strip()
            if not eq or not mesh:
                raise TagError(f"--set {item!r}: write it as MESH=TAGS, e.g. \"xi_mirror=mirror, reflect=0.9\"")
            rec = parse_tag_text(text)
            new.pop(mesh, None)
            if rec:
                new[mesh] = rec
        new = clean_tags(new)
        added = [m for m in new if new[m] != old.get(m)]
        if added and not force:
            from xi.zone.xi_decrypt import load_key_tables
            dll = Path(cfg.require_ffxi_dir()) / "FFXiMain.dll"
            if not dll.is_file():
                raise TagError(f"FFXiMain.dll not found at {dll} (the zone key tables are in it); "
                               "--force skips the check that the mesh exists")
            have = mesh_names(data, *load_key_tables(dll))
            missing = [m for m in added if m not in have]
            if missing:
                raise TagError(f"{dat_path} has no mesh {missing[0]!r} (it has {len(have)}); --force tags it anyway")
        out = with_tags(data, new) if (sets or clear) else data
    except TagError as exc:
        raise click.ClickException(str(exc)) from None

    changed = out != data
    if changed and not dry_run:
        target = cfg.editable_dat(dat, fresh=False)
        Path(target).write_bytes(out)
    if as_json:
        click.echo(json.dumps({"schema": SCHEMA, "meshes": new}, indent=2))
        return
    for m in sorted(set(old) - set(new)):
        click.echo(click.style(f"  - {m}: {format_record(old[m])}", fg="yellow"))
    for m, rec in new.items():
        mark = "+" if m in added else " "
        click.echo(f"  {mark} {m}: {format_record(rec)}")
    if not new:
        click.echo("no tags in this DAT")
    if sets or clear:
        if not changed:
            click.echo("already as asked; nothing to write")
        elif dry_run:
            click.echo(click.style("Dry run — nothing written.", fg="cyan"))
        else:
            click.echo(click.style(f"✓ {len(new)} tagged mesh(es) → {target}", fg="green"))
