"""``xi zone weather``: give an existing zone another zone's weather.

A zone's weather is two things. The look is in the model DAT: the ``weat/<tag>/``
directories (``suny``, ``clod``, ``rain`` …) hold the 0x2F environment records (lighting,
fog, sky dome), the sky meshes and their textures. Which of them shows is the server's
choice: the zone's ``zone_weather`` row is its rotation. This command copies both from a
donor zone, so the server only ever asks for a weather the DAT has a directory for.

The DAT half reuses the two functions ``xi zone new`` already has (``xi.zone.xi_new``):
``_splice_sky`` swaps the target's ``weat`` subtree for the donor's, and
``_graft_template_sky`` adds one to a zone that has none. Both leave out the donor's
weather effect generators (0x05), sounds (0x3D) and water (0x25, 0x3E): those point at
resources outside ``weat`` in the donor, and carrying them over crashes the client.

Like ``xi zone footsteps`` this changes a zone that exists: the DAT is opened through
``editable_dat(fresh=False)``, so the first write keeps ``<dat>.base``, later edits layer
on the current bytes, and ``xi zone reset`` puts the pristine model back. The editor's
Publish calls ``copy_zone_weather`` with the DAT it has just written.
"""
from __future__ import annotations

from pathlib import Path

import click

from xi.entity.anim.xi_export import parse_sections


def weather_summary(data: bytes) -> dict | None:
    """What a DAT's ``weat`` subtree holds, or ``None`` when it has none.

    ``weathers`` are the directories directly under ``weat``; the counts are the sections
    a copy carries (``envs``, ``meshes``, ``textures``) and the ones it leaves out
    (``dropped``). ``outdoor`` counts the environments whose first u32 has bit 0 clear
    (``is_shadow`` in the PS2 client's ``XiWeather``): a mog house's are all set, measured
    on ROM/1/20 and ROM/1/46, and those records carry no sky dome."""
    from xi.zone.xi_new import (_ENV_TYPE, _MESH_TYPE, _SKY_DROP_TYPES, _TEX_TYPES,
                                _weat_subtree_range)
    rng = _weat_subtree_range(data)
    if rng is None:
        return None
    out = {"weathers": [], "envs": 0, "outdoor": 0, "meshes": 0, "textures": 0, "dropped": 0}
    depth = 0
    for s in parse_sections(data):
        if not (rng[0] <= s.start < rng[1]):
            continue
        if s.type_code == 0x01:
            depth += 1
            if depth == 2:
                out["weathers"].append(
                    data[s.start:s.start + 4].decode("ascii", "replace").rstrip("\x00 "))
        elif s.type_code == 0x00:
            depth -= 1
        elif s.type_code in _SKY_DROP_TYPES:
            out["dropped"] += 1
        elif s.type_code == _ENV_TYPE:
            out["envs"] += 1
            if s.size >= 20 and not data[s.data_start] & 1:
                out["outdoor"] += 1
        elif s.type_code == _MESH_TYPE:
            out["meshes"] += 1
        elif s.type_code in _TEX_TYPES:
            out["textures"] += 1
    return out


def copy_zone_weather(target_dat: Path, donor_dat: Path, *, dry_run: bool = False,
                      target_path: Path | None = None) -> dict:
    """Replace ``target_dat``'s ``weat`` subtree with ``donor_dat``'s.

    Writes ``target_path`` when given (the editor's Publish passes the DAT it has just
    written), else the DAT itself through ``editable_dat``. Returns the donor's
    ``weather_summary`` plus ``output``, ``added`` (the target had no ``weat`` of its own,
    so one was put in) and ``was`` (the target's own ``envs`` / ``outdoor`` counts before).
    Raises ``ValueError`` when the donor has no weather."""
    import xi.xi_config as cfg
    from xi.zone.xi_new import _graft_template_sky, _splice_sky

    donor_dat, target_dat = Path(donor_dat), Path(target_dat)
    summary = weather_summary(donor_dat.read_bytes())
    if summary is None:
        raise ValueError(f"{donor_dat.name} has no weather (no 'weat' directory): "
                         "pick an outdoor zone")
    if not summary["envs"]:
        raise ValueError(f"{donor_dat.name} has a 'weat' directory with no environment in it")

    if target_path is not None:
        out = Path(target_path)
    else:
        out = cfg.read_path_for(target_dat) if dry_run else cfg.editable_dat(target_dat, fresh=False)
    if out.resolve() == donor_dat.resolve():
        raise ValueError("the donor is the zone itself")
    data = bytearray(out.read_bytes())
    before = weather_summary(bytes(data))
    added = before is None
    result = {**summary, "output": str(out), "added": added,
              "was": {"envs": (before or {}).get("envs", 0),
                      "outdoor": (before or {}).get("outdoor", 0)}}
    if dry_run:
        return result
    if added:
        _graft_template_sky(out, donor_dat, out)
    else:
        _splice_sky(data, donor_dat)
        out.write_bytes(bytes(data))
    return result


def copy_weather_rotation(zone_id: int, donor_id: int, conn=None) -> dict:
    """Make ``zone_id``'s ``zone_weather`` row a copy of ``donor_id``'s (the server DB).

    The donor's row is read first, so a donor without one leaves the zone's row alone.
    Raises on a connection or SQL error; ``ValueError`` when the donor has no row."""
    import xi.xi_config as cfg
    own = conn is None
    if own:
        import pymysql
        conn = pymysql.connect(**cfg.db_creds(), charset="utf8mb4",
                               autocommit=True, connect_timeout=4)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT weather FROM `zone_weather` WHERE zone = %s", (int(donor_id),))
            row = cur.fetchone()
            if not row:
                raise ValueError(f"zone {donor_id} has no zone_weather row")
            cur.execute("DELETE FROM `zone_weather` WHERE zone = %s", (int(zone_id),))
            cur.execute("INSERT INTO `zone_weather` (zone, weather) VALUES (%s, %s)",
                        (int(zone_id), row[0]))
    finally:
        if own:
            conn.close()
    return {"zone": int(zone_id), "donor": int(donor_id)}


def zone_id_of(target: str) -> int | None:
    """The zone id a ``ZONE_ID|NAME|DAT`` argument names, when it names one."""
    import xi.xi_config as cfg
    target = str(target)
    if target.isdigit():
        return int(target)
    if '/' in target or '\\' in target or target.lower().endswith('.dat'):
        from xi.entity.mesh.xi_export import resolve_dat_path
        from xi.zone.xi_list import get_zone_entries
        try:
            rel = Path(resolve_dat_path(target)).resolve().relative_to(Path(cfg.FFXI_DIR).resolve())
        except (FileNotFoundError, ValueError):
            return None
        rel = rel.as_posix().lower()
        try:
            entries = get_zone_entries(path_prefix="")
        except (OSError, ValueError):      # no zone tables to look the path up in
            return None
        return next((z["id"] for z in entries
                     if z["path"].replace("\\", "/").lower() == rel), None)
    from xi.zone.xi_inject import _find_zone_by_name, _load_zone_names
    return _find_zone_by_name(target, _load_zone_names())


@click.command('weather')
@click.argument('zone', metavar='ZONE_ID|NAME|DAT')
@click.option('--from', 'donor', required=True, metavar='ZONE_ID|NAME|DAT',
              help='The zone whose weather to copy (an outdoor zone).')
@click.option('--apply-db/--no-apply-db', 'apply_db', default=None,
              help="Also copy the donor's zone_weather row (its weather rotation) in the "
                   'server DB. Default: follow XI_DB_AUTOAPPLY.')
@click.option('--dry-run', is_flag=True, help='Show what would be copied; write nothing.')
def cmd(zone, donor, apply_db, dry_run):
    """Give an existing zone another zone's weather.

    Copies the donor's weather directories (lighting, fog, sky dome, sky meshes and
    their textures) over the zone's own, and the donor's weather rotation in the server
    DB. The first edit keeps the DAT's .base; `xi zone reset` puts the model back.
    The donor's rain, snow and other weather particles are not copied.

    \b
    Examples:
      xi zone weather 400 --from 105 --dry-run
      xi zone weather "My Snow Zone" --from "Batallia Downs"
      xi zone weather ROM10/2/4.DAT --from ROM/1/41 --no-apply-db
    """
    import xi.xi_config as cfg
    from xi.zone.xi_edit import resolve_zone_model

    label, target = resolve_zone_model(zone)
    donor_label, donor_path = resolve_zone_model(donor)
    for what, path in ((label, target), (donor_label, donor_path)):
        if not path.is_file():
            raise click.ClickException(f'{what}: model DAT not found at {path}')
    try:
        r = copy_zone_weather(target, cfg.read_path_for(donor_path), dry_run=dry_run)
    except ValueError as exc:
        raise click.ClickException(str(exc))

    verb = 'Would copy' if dry_run else 'Copied'
    click.echo(f'{label}: {r["output"]}')
    click.echo(f'  {verb} {len(r["weathers"])} weather(s) from {donor_label}: '
               f'{", ".join(r["weathers"]) or "(unnamed)"}')
    click.echo(f'  {r["envs"]} environment, {r["meshes"]} sky mesh, {r["textures"]} texture '
               f'section(s); {r["dropped"]} effect, sound and water section(s) left out')
    was = r["was"]
    click.echo(f'  Environments: {was["envs"]} ({was["outdoor"]} outdoor) -> '
               f'{r["envs"]} ({r["outdoor"]} outdoor)')
    if r["added"]:
        click.echo(click.style('  The zone had no weather of its own. A zone the client treats '
                               'as indoor may still show no sky in game.', fg='yellow'))
    if not r["outdoor"]:
        click.echo(click.style(f'  {donor_label} is an indoor zone: its environments have no '
                               'sky dome.', fg='yellow'))

    do_db = cfg.DB_AUTOAPPLY if apply_db is None else apply_db
    zid, did = (zone_id_of(zone), zone_id_of(donor)) if do_db else (None, None)
    if not do_db:
        pass
    elif zid is None or did is None:
        click.echo(click.style('  Rotation: not copied, a DAT path here names no zone id. Give '
                               'zone ids to copy the zone_weather row too.', fg='yellow'))
    elif dry_run:
        click.echo(f'  Rotation: zone_weather row of zone {did} -> zone {zid}')
    else:
        try:
            copy_weather_rotation(zid, did)
            click.echo(click.style(f'  Rotation: zone_weather row of zone {did} copied to zone '
                                   f'{zid} in {cfg.DB_NAME}@{cfg.DB_HOST}. Restart the map '
                                   'server to load it.', fg='green'))
        except Exception as exc:   # no server DB, no donor row, pymysql missing
            click.echo(click.style(f'  Rotation: not copied ({exc})', fg='yellow'))

    if dry_run:
        click.echo(click.style('Dry run — nothing written.', fg='cyan'))
    else:
        click.echo(click.style(f'✓ Zone weather copied -> {r["output"]}', fg='green'))
