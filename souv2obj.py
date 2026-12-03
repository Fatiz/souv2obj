import argparse
import re

import texture2mtl

VTX_START = re.compile(r'^\s*(?:static\s+)?Vtx\s+(\w+)\s*\[')
GFX_START = re.compile(r'^\s*(?:static\s+)?Gfx\s+(\w+)\s*\[')
BLOCK_END = re.compile(r'^\s*};')
NUMBER = re.compile(r'-?0x[0-9a-fA-F]+|-?\d+')

SP_VERTEX = re.compile(
    r'gsSPVertex\(\s*&?\s*(\w+)\s*(?:\[([^\]]*)\])?\s*,\s*([^,]+?)\s*,\s*([^,)]+?)\s*\)')
SP_1TRIANGLE = re.compile(r'gsSP1Triangle\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)')
SP_2TRIANGLES = re.compile(
    r'gsSP2Triangles\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\w+\s*,'
    r'\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)')
SP_LIGHT = re.compile(r'gsSPLight\(\s*\(?\s*&\s*(\w+)\s*\[\s*(\d+)\s*\]')
# Commands whose 4th and 5th arguments are the texture width and height
TEXTURE_LOAD = re.compile(
    r'(?:gs_Tani_LoadTextureImage2|gsDPLoadTextureBlock)\(\s*\w+\s*,\s*\w+\s*,\s*\w+\s*,'
    r'\s*(\d+)\s*,\s*(\d+)')
DEFAULT_TEXTURE_SIZE = (32, 32)


def parse_expr(text):
    """Evaluate the small index expressions found in display lists, such as
    '12', '39-6' or '3+4'."""
    text = text.replace(' ', '')
    if not re.fullmatch(r'[+-]?\d+([+-]\d+)*', text):
        raise ValueError('Unsupported index expression: ' + text)
    return sum(int(term) for term in re.findall(r'[+-]?\d+', text))


def texture_uv(record, textureSize):
    """Convert a Vtx record's s/t to UV coordinates.

    s and t are S10.5 fixed point texel coordinates, so divide by 32 to get
    texels and by the texture size to get UVs. V is flipped because the N64
    puts t=0 at the top of the texture while OBJ/PLY put v=0 at the bottom.
    """
    if len(record) < 6:
        return (0.0, 0.0)
    width, height = textureSize
    return (record[4] / 32 / width, 1 - record[5] / 32 / height)


class Model:
    """A mesh built from one Gfx display list, independent of output format."""

    def __init__(self, name):
        self.name = name
        self.vertices = []  # raw Vtx records: x, y, z, flag, s, t, r/nx, g/ny, b/nz, a
        self.uvs = []       # (u, v) per vertex, in the 0-1 range of the bound texture
        self.faces = []     # (vertex indices, material) where material is (light, index) or None
        self.textured = False


class InputParser:

    def __init__(self, file):
        self.file = file
        self.VertexListDict = {}   # Vtx array name -> list of records
        self.ObjectListDict = {}   # Gfx display list name -> list of command lines
        self.matParser = texture2mtl.MaterialParser(self.file)
        self.ReadFile(self.file)

    def ReadFile(self, file):
        vertexName = None
        objectName = None
        with open(file, 'r') as souv:
            for line in souv:
                match = VTX_START.match(line)
                if match:
                    vertexName = match.group(1)
                    self.VertexListDict[vertexName] = []
                    continue
                match = GFX_START.match(line)
                if match:
                    objectName = match.group(1)
                    self.ObjectListDict[objectName] = []
                    continue
                if BLOCK_END.match(line):
                    vertexName = None
                    objectName = None
                    continue
                if vertexName is not None:
                    numbers = NUMBER.findall(line.split('//')[0])
                    if len(numbers) >= 3:
                        self.VertexListDict[vertexName].append([int(n, 0) for n in numbers])
                elif objectName is not None:
                    self.ObjectListDict[objectName].append(line)
        print("Amount of potential objects found is", len(self.ObjectListDict))

    def BuildModel(self, name, commands):
        """Replay a display list, tracking the RSP vertex buffer.

        gsSPVertex(&array[start], count, v0) loads count vertices into buffer
        slots v0..v0+count-1, and triangle commands refer to those slots.
        Each distinct source vertex becomes one vertex of the output model.
        """
        model = Model(name)
        slots = {}
        lookup = {}
        material = None
        textureSize = DEFAULT_TEXTURE_SIZE
        for line in commands:
            match = TEXTURE_LOAD.search(line)
            if match:
                textureSize = (int(match.group(1)), int(match.group(2)))
                model.textured = True
                continue
            match = SP_LIGHT.search(line)
            if match:
                material = (match.group(1), int(match.group(2)))
                continue
            match = SP_VERTEX.search(line)
            if match:
                array = match.group(1)
                start = parse_expr(match.group(2) or '0')
                count = parse_expr(match.group(3))
                dest = parse_expr(match.group(4))
                for i in range(count):
                    slots[dest + i] = (array, start + i)
                continue

            triangles = []
            match = SP_2TRIANGLES.search(line)
            if match:
                numbers = [int(n) for n in match.groups()]
                triangles = [numbers[:3], numbers[3:]]
            else:
                match = SP_1TRIANGLE.search(line)
                if match:
                    triangles = [[int(n) for n in match.groups()]]

            for triangle in triangles:
                face = []
                for slot in triangle:
                    key = slots.get(slot)
                    records = self.VertexListDict.get(key[0]) if key else None
                    if records is None or key[1] >= len(records):
                        print("Warning: %s uses vertex slot %d which holds no vertex, skipping face"
                              % (name, slot))
                        face = None
                        break
                    if key not in lookup:
                        lookup[key] = len(model.vertices)
                        record = records[key[1]]
                        model.vertices.append(record)
                        model.uvs.append(texture_uv(record, textureSize))
                    face.append(lookup[key])
                if face:
                    model.faces.append((tuple(face), material))
        return model

    def WriteObj(self, model):
        with open(model.name + '.obj', 'w') as ObjFile:
            ObjFile.write('mtllib {}.mtl\n'.format(model.name))
            for vertex in model.vertices:
                ObjFile.write('v {} {} {}\n'.format(vertex[0], vertex[1], vertex[2]))
            if model.textured:
                for u, v in model.uvs:
                    ObjFile.write('vt {:.6f} {:.6f}\n'.format(u, v))
            currentMaterial = None
            for face, material in model.faces:
                if material is not None and material != currentMaterial:
                    ObjFile.write('usemtl {} {}\n'.format(material[0], material[1]))
                    currentMaterial = material
                if model.textured:
                    # vertices and UVs share indices, so each corner is i/i
                    corners = ('{0}/{0}'.format(index + 1) for index in face)
                else:
                    corners = (str(index + 1) for index in face)
                ObjFile.write('f {} {} {}\n'.format(*corners))
        self.matParser.createFile(model.name)
        print("Created - " + model.name + '.obj!')

    def LightColor(self, material):
        """The diffuse colour of the Lights1 entry a face is drawn with,
        or white when the face has no (known) light."""
        if material is not None:
            colors = self.matParser.ColorDict.get(material[0], [])
            if material[1] < len(colors):
                return colors[material[1]]
        return (255, 255, 255)

    def WritePly(self, model):
        # PLY stores colour per vertex, so a vertex shared by faces drawn
        # with different lights is written once per colour.
        vertices = []
        lookup = {}
        faces = []
        for face, material in model.faces:
            color = self.LightColor(material)
            indices = []
            for index in face:
                key = (index, color)
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append((model.vertices[index], model.uvs[index], color))
                indices.append(lookup[key])
            faces.append(indices)

        with open(model.name + '.ply', 'w') as PlyFile:
            PlyFile.write('ply\nformat ascii 1.0\n')
            PlyFile.write('element vertex {}\n'.format(len(vertices)))
            for axis in ('x', 'y', 'z'):
                PlyFile.write('property float {}\n'.format(axis))
            if model.textured:
                for axis in ('s', 't'):
                    PlyFile.write('property float {}\n'.format(axis))
            for channel in ('red', 'green', 'blue', 'alpha'):
                PlyFile.write('property uchar {}\n'.format(channel))
            PlyFile.write('element face {}\n'.format(len(faces)))
            PlyFile.write('property list uchar uint vertex_indices\n')
            PlyFile.write('end_header\n')
            for vertex, uv, color in vertices:
                PlyFile.write('{} {} {} '.format(vertex[0], vertex[1], vertex[2]))
                if model.textured:
                    PlyFile.write('{:.6f} {:.6f} '.format(uv[0], uv[1]))
                PlyFile.write('{} {} {} 255\n'.format(color[0], color[1], color[2]))
            for face in faces:
                PlyFile.write('3 {} {} {}\n'.format(*face))
        print("Created - " + model.name + '.ply!')

    def CreateObjects(self, formats=('obj',)):
        print('Creating found vertex objects!')
        for name, commands in self.ObjectListDict.items():
            model = self.BuildModel(name, commands)
            if not model.faces:
                print("No triangles in " + name + ".. Skipping")
                continue
            if 'obj' in formats:
                self.WriteObj(model)
            if 'ply' in formats:
                self.WritePly(model)


if __name__ == "__main__":
    argParser = argparse.ArgumentParser(
        description='Convert a sou,v / .sou display list file into 3D model files.')
    argParser.add_argument('file', help='the sou,v or .sou file to convert')
    argParser.add_argument('-f', '--format', choices=('obj', 'ply', 'both'), default='obj',
                           help='output format (default: obj)')
    args = argParser.parse_args()
    formats = ('obj', 'ply') if args.format == 'both' else (args.format,)
    inputParser = InputParser(args.file)
    inputParser.CreateObjects(formats)
