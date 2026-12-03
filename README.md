# souv2obj
**VERY** rough converter for sou,v files to usable object and material files for the software Blender.

## Setup
Requires Python 3. souv2obj itself only uses the standard library, but h2png needs Pillow and numpy, so set up a virtual environment once:

**Windows (PowerShell)**
```
> python -m venv .venv
> .\.venv\Scripts\Activate.ps1
> pip install -r requirements.txt
```
If PowerShell refuses to run `Activate.ps1`, allow local scripts once with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. In cmd.exe, activate with `.venv\Scripts\activate.bat` instead.

**Linux / macOS**
```
$ python3 -m venv .venv
$ source .venv/bin/activate
$ pip install -r requirements.txt
```
On Debian/Ubuntu, install `python3-venv` first if `venv` is missing.

## souv2obj: sou,v / .sou to OBJ or PLY
Drag a sou,v or .sou file onto souv2obj, or run
```
> python souv2obj.py URFILEHERE.sou,v
```

One model file is written per display list (`Gfx` block) in the input, into the current folder.

| Option | Output |
| --- | --- |
| *(none)* or `-f obj` | `.obj` + `.mtl` per model, with each light colour as a material |
| `-f ply` | `.ply` per model, with light colours baked in as vertex colours |
| `-f both` | both of the above |

```
> python souv2obj.py URFILEHERE.sou -f ply
```

Texture coordinates are exported for models that load a texture, but the textures themselves are not applied yet (see plans).

In Blender, use File > Import > Wavefront (.obj) or Stanford PLY (.ply). PLY vertex colours show up as a colour attribute on the mesh.

### What is the `,v` in sou,v?
A `,v` suffix marks an RCS (Revision Control System) history file: `model.sou,v` is the version history of `model.sou`. The latest revision is stored as plain text, which is what the converter reads, so a `.sou` file and a `.sou,v` file are handled the same way.

A real RCS file also holds older revisions as diffs, which can contain extra `Vtx`/`Gfx` lines and produce duplicate models. If that happens, extract the latest revision first with RCS:
```
> co -p model.sou,v > model.sou
```
`co` is part of RCS, which usually isn't installed by default:
* **Debian/Ubuntu:** `sudo apt install rcs`
* **Windows:** Just get WSL and do it through that tbh..

## Examples
The `examples` folder has small files to try the tools on. All of them were made for this repo and are covered by its licence.

| File | What it shows |
| --- | --- |
| `example_Cube.sou,v` | Untextured cube with a different light colour per face |
| `example_platform.sou` | Textured platform and ramp: UVs, two lights, `gsSP2Triangles`, and textures that h2png can extract |
| `example_lighthouse.sou` | A lighthouse island scene that pushes the converter: 8 display lists, full 16-slot loads, ring strips, five textures, three light arrays |
| `example_tex.h,v` | A texture for h2png |

```
> python souv2obj.py examples/example_platform.sou -f both
> python h2png.py examples/example_platform.sou
```

To view the lighthouse in Blender, convert it with `-f ply`, select all the `.ply` files in the import dialog, and set **Up Axis** to **Y**. Then in Solid mode set the viewport shading **Color** to **Attribute**.

## h2png: .h,v to PNG
Currently h2png will take .h,v files formatted like the provided example (`examples/example_tex.h,v`) and convert them into a usable png, one per texture array. It needs Pillow & numpy (see [Setup](#setup)):
```
> python h2png.py examples/example_tex.h,v
```

## Plans
* Retrieve textures alongside sou,v files and then apply said textures correctly to the generated models. (To be incorporated in texture2mtl; UVs are already exported)
* Add the ability to read .c,v files which would be used in conjunction with multiple sou,v and .h,v files to completely build and texture a model in correct orientation.
