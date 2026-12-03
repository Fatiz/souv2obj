# souv-2-obj-or-sou-2-or-ply
A **VERY** rough converter for sou,v or sou to a usable 3d model file and material files for the software Blender using PIL & numpy.

# sou,v to obj
Current usuage is to drag a sou,v file on souv2obj or run
```
> .\souv2obj.py '.\URFILEHERE.sou,v'
```
# sou to ply
How to run:
install python 2.7, remove MicrosoftApps or whatever from your path because anytime you type "python" in cmd it'll just open the store so it will block you from using python
then add python 2.7 to your path by adding a new entry, then adding C:\Python27
open cmd, type cd then the directory the .sou model is in
make sure the python script is in there with the model
then type python SOUtoPLY.py <modelname.sou>

Every individual .PLY file is a limb on the model. You cannot just have one model, or you’ll just have some weird triangular orb. You must have every model to have a complete Mario/Luigi.
Some enemies can’t be converted due to them just being 2d sprites, like Scuttlebugs and Chuckya.

# h,v to png
Currently h2png will take .h,v files formatted like the example one provided and convert them into a usable png.

# plans
Current plans are follows:
* Retrieve textures alongside sou,v files and then apply said textures correctly to the generated obj files. (To be incorporated in texture2mtl, currently just colours are supported for the build obj)
* Add the ability to read .c,v files which would be used in conjunction with multiple sou,v and .h,v files to completely build and texture an model in correct orientation.
