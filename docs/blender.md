# Blender

`--fbx`, importing an `.fbx` and the zone icon renders run Blender in the background. `.glb`
and `.gltf` exports don't need it.

```
xi mesh export ROM/351/102 --fbx
Using Blender 5.3: C:\Program Files\Blender Foundation\Blender 5.3\blender.exe
```

Nothing needs setting up. `xi` uses the newest installed Blender that starts, whatever its version
or folder is called, and says which one it took.

## Where it looks

| Windows | Linux |
|---|---|
| the program that opens `.blend` files | Steam |
| the installed programs list | the Flatpak (`org.blender.Blender`) |
| `Blender Foundation` and `Blender*` in the Program Files folders, for all users or just you | `blender*` in `/opt` and your home folder, and the Snap |
| every Steam library | `PATH` |
| the Microsoft Store version | |
| `PATH` | |

The version comes from Blender's own data folder (`5.3` beside `blender.exe`), so a renamed install
folder doesn't matter.

## Using a particular one

Set `BLENDER_PATH` to its `blender.exe` (or its folder), in `.env` or the environment. In XI Model
Viewer it is Settings › XI Tools › Blender. It wins over a newer version. If that file is gone, after
an upgrade for example, `xi` prints a note and uses the newest one installed.

A portable copy unpacked somewhere else (`D:\Tools\blender-5.3-windows-x64`) is only found once
`.blend` files open with it, so set `BLENDER_PATH` for it.

## Checked

Blender 5.1 installed on Windows, for real conversions. The other versions and places (Steam, the
Store, Linux) are tested with made-up installs only.
