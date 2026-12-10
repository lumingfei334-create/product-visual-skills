#!/usr/bin/env python3
"""Read-only local GLB checks; write a new QA report, never overwrite a report.

Uses only the Python standard library. No third-party runtime is required.
No configuration, credentials, cloud client, network, or provider provenance is
read or inferred. This is a container/resource/range/reference check, not a
complete glTF conformance, visual, manufacturing, or browser acceptance test.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

COMPONENTS = {5120: (1, 'b'), 5121: (1, 'B'), 5122: (2, 'h'),
              5123: (2, 'H'), 5125: (4, 'I'), 5126: (4, 'f')}
SHAPES = {'SCALAR': (1, 1), 'VEC2': (1, 2), 'VEC3': (1, 3),
          'VEC4': (1, 4), 'MAT2': (2, 2), 'MAT3': (3, 3), 'MAT4': (4, 4)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def uint(value, context, minimum=0):
    require(type(value) is int and value >= minimum, f'{context}: invalid integer')
    return value


def ref(items, index, context):
    uint(index, context)
    require(index < len(items), f'{context}: reference {index} is out of range')
    return items[index]


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def png_details(data, context):
    require(data.startswith(b'\x89PNG\r\n\x1a\n'), f'{context}: bad PNG signature')
    offset, chunks, compressed = 8, [], []
    dimensions = None
    while offset < len(data):
        require(offset + 12 <= len(data), f'{context}: truncated PNG chunk')
        size = struct.unpack_from('>I', data, offset)[0]
        kind = data[offset + 4:offset + 8]
        end = offset + 12 + size
        require(end <= len(data), f'{context}: PNG chunk exceeds resource')
        payload = data[offset + 8:offset + 8 + size]
        crc = struct.unpack_from('>I', data, offset + 8 + size)[0]
        require(zlib.crc32(kind + payload) & 0xffffffff == crc,
                f'{context}: invalid PNG {kind!r} CRC')
        if not chunks:
            require(kind == b'IHDR' and size == 13, f'{context}: invalid IHDR')
            width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', payload)
            require(width > 0 and height > 0, f'{context}: empty PNG')
            allowed = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8},
                       4: {8, 16}, 6: {8, 16}}
            require(color in allowed and depth in allowed[color], f'{context}: invalid PNG color/depth')
            require(compression == 0 and filtering == 0 and interlace in (0, 1),
                    f'{context}: invalid PNG methods')
            dimensions = [width, height]
        elif kind == b'IHDR':
            raise ValueError(f'{context}: repeated PNG IHDR')
        if kind == b'IDAT':
            compressed.append(payload)
        chunks.append(kind)
        offset = end
        if kind == b'IEND':
            require(size == 0 and offset == len(data), f'{context}: invalid PNG end')
            break
    require(chunks[-1] == b'IEND' and compressed, f'{context}: incomplete PNG')
    decoder = zlib.decompressobj()
    decoded = decoder.decompress(b''.join(compressed)) + decoder.flush()
    require(decoded and decoder.eof and not decoder.unused_data,
            f'{context}: invalid PNG compressed stream')
    if interlace == 0:
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
        row_bytes = (width * channels * depth + 7) // 8
        require(len(decoded) == height * (row_bytes + 1), f'{context}: PNG scanline length mismatch')
        require(all(decoded[row * (row_bytes + 1)] <= 4 for row in range(height)),
                f'{context}: invalid PNG scanline filter')
    return dimensions


def inspect(path, expected_sha256=None):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if expected_sha256:
        require(digest == expected_sha256, 'GLB SHA256 does not match expected bytes')
    require(len(data) >= 20, 'GLB is too short')
    magic, version, declared_size = struct.unpack_from('<4sII', data)
    require(magic == b'glTF' and version == 2 and declared_size == len(data), 'Invalid GLB header')
    chunks, offset = [], 12
    while offset < len(data):
        require(offset % 4 == 0 and offset + 8 <= len(data), 'Unaligned/truncated GLB chunk')
        size, kind = struct.unpack_from('<II', data, offset)
        require(size % 4 == 0 and offset + 8 + size <= len(data), 'Invalid GLB chunk bounds')
        chunks.append((kind, data[offset + 8:offset + 8 + size], offset + 8))
        offset += 8 + size
    require(offset == len(data), 'GLB trailing bytes')
    require([c[0] for c in chunks] == [0x4e4f534a, 0x004e4942],
            'Inspector requires exactly a JSON chunk followed by a BIN chunk')
    document = json.loads(chunks[0][1].decode('utf-8'), object_pairs_hook=unique_object)
    require(document.get('asset', {}).get('version') == '2.0', 'Invalid asset version')
    binary = chunks[1][1]
    buffers = document.get('buffers', [])
    views = document.get('bufferViews', [])
    accessors = document.get('accessors', [])
    meshes = document.get('meshes', [])
    materials = document.get('materials', [])
    images = document.get('images', [])
    textures = document.get('textures', [])
    samplers = document.get('samplers', [])
    nodes = document.get('nodes', [])
    scenes = document.get('scenes', [])
    require(len(buffers) == 1, 'Inspector requires one embedded BIN buffer')
    for index, buffer in enumerate(buffers):
        require('uri' not in buffer, f'buffer {index}: URI is not allowed')
        length = uint(buffer.get('byteLength'), f'buffer {index} length', 1)
        require(0 <= len(binary) - length <= 3, f'buffer {index}: BIN length mismatch')
        require(all(b == 0 for b in binary[length:]), 'Nonzero BIN padding')

    for index, view in enumerate(views):
        context = f'bufferView {index}'
        require('EXT_meshopt_compression' not in view.get('extensions', {}),
                context + ': unsupported EXT_meshopt_compression; decoded ranges not checked')
        buffer = ref(buffers, view.get('buffer'), context)
        start = uint(view.get('byteOffset', 0), context + ' offset')
        length = uint(view.get('byteLength'), context + ' length', 1)
        require(start + length <= buffer['byteLength'], context + ': outside buffer')
        if 'byteStride' in view:
            stride = uint(view['byteStride'], context + ' stride', 4)
            require(stride <= 252 and stride % 4 == 0, context + ': invalid stride')
        if 'target' in view:
            require(view['target'] in (34962, 34963), context + ': invalid target')

    def layout(accessor):
        require(accessor.get('componentType') in COMPONENTS, 'Invalid accessor component type')
        require(accessor.get('type') in SHAPES, 'Invalid accessor shape')
        component_size = COMPONENTS[accessor['componentType']][0]
        columns, rows = SHAPES[accessor['type']]
        column_stride = rows * component_size
        if columns > 1:
            column_stride = (column_stride + 3) // 4 * 4
        return component_size, columns * column_stride, (columns - 1) * column_stride + rows * component_size

    def range_in_view(view_index, byte_offset, count, item_size, span, alignment, context, allow_stride=True):
        view = ref(views, view_index, context)
        byte_offset = uint(byte_offset, context + ' offset')
        stride = view.get('byteStride', item_size) if allow_stride else item_size
        require(allow_stride or 'byteStride' not in view, context + ': sparse view may not be strided')
        require(stride >= item_size and stride % alignment == 0, context + ': invalid element stride')
        require(byte_offset % alignment == 0 and (view.get('byteOffset', 0) + byte_offset) % alignment == 0,
                context + ': misaligned data')
        end = byte_offset + ((count - 1) * stride + span if count else 0)
        require(end <= view['byteLength'], context + ': range exceeds bufferView')
        return view.get('byteOffset', 0) + byte_offset, stride

    sparse_records = {}
    for index, accessor in enumerate(accessors):
        context = f'accessor {index}'
        count = uint(accessor.get('count'), context + ' count', 1)
        component_size, item_size, span = layout(accessor)
        alignment = 4 if accessor['type'].startswith('MAT') else component_size
        if 'bufferView' in accessor:
            range_in_view(accessor['bufferView'], accessor.get('byteOffset', 0), count,
                          item_size, span, alignment, context)
        else:
            require(accessor.get('byteOffset', 0) == 0, context + ': offset without bufferView')
        if 'sparse' in accessor:
            sparse = accessor['sparse']
            sparse_count = uint(sparse.get('count'), context + ' sparse count', 1)
            require(sparse_count <= count, context + ': sparse count exceeds accessor')
            indices = sparse['indices']
            index_type = indices.get('componentType')
            require(index_type in (5121, 5123, 5125), context + ': invalid sparse index type')
            index_size, index_format = COMPONENTS[index_type]
            start, stride = range_in_view(indices.get('bufferView'), indices.get('byteOffset', 0),
                sparse_count, index_size, index_size, index_size, context + ' sparse indices', False)
            sparse_indices = [struct.unpack_from('<' + index_format, binary, start + i * stride)[0]
                              for i in range(sparse_count)]
            require(all(0 <= value < count for value in sparse_indices), context + ': sparse index outside accessor')
            require(all(a < b for a, b in zip(sparse_indices, sparse_indices[1:])),
                    context + ': sparse indices are not strictly increasing')
            values = sparse['values']
            values_start, values_stride = range_in_view(values.get('bufferView'), values.get('byteOffset', 0),
                sparse_count, item_size, span, alignment, context + ' sparse values', False)
            sparse_records[index] = (sparse_indices, values_start, values_stride)

    def index_values(accessor_index):
        accessor = ref(accessors, accessor_index, 'mesh index accessor')
        require(accessor['type'] == 'SCALAR' and accessor['componentType'] in (5121, 5123, 5125),
                'Mesh indices must be unsigned scalar integers')
        size, fmt = COMPONENTS[accessor['componentType']]
        values = [0] * accessor['count']
        if 'bufferView' in accessor:
            start, stride = range_in_view(accessor['bufferView'], accessor.get('byteOffset', 0),
                accessor['count'], size, size, size, 'mesh index values')
            values = [struct.unpack_from('<' + fmt, binary, start + i * stride)[0]
                      for i in range(accessor['count'])]
        if accessor_index in sparse_records:
            indices, start, stride = sparse_records[accessor_index]
            for i, index in enumerate(indices):
                values[index] = struct.unpack_from('<' + fmt, binary, start + i * stride)[0]
        return values

    primitive_count = 0
    for mesh_index, mesh in enumerate(meshes):
        require(mesh.get('primitives'), f'mesh {mesh_index}: no primitives')
        for primitive in mesh['primitives']:
            primitive_count += 1
            require('KHR_draco_mesh_compression' not in primitive.get('extensions', {}),
                    f'mesh {mesh_index}: unsupported Draco compression; decoded accessors not checked')
            attributes = primitive.get('attributes', {})
            require(attributes and 'POSITION' in attributes, f'mesh {mesh_index}: missing positions')
            vertex_count = ref(accessors, attributes['POSITION'], 'mesh POSITION')['count']
            for semantic, accessor_index in attributes.items():
                attribute = ref(accessors, accessor_index, f'mesh {mesh_index} {semantic}')
                require(attribute['count'] == vertex_count, f'mesh {mesh_index}: unequal vertex counts')
            if 'indices' in primitive:
                require(all(value < vertex_count for value in index_values(primitive['indices'])),
                        f'mesh {mesh_index}: vertex index outside attribute range')
            if 'material' in primitive:
                ref(materials, primitive['material'], f'mesh {mesh_index} material')
            require(primitive.get('mode', 4) in range(7), f'mesh {mesh_index}: invalid mode')
            for target in primitive.get('targets', []):
                for semantic, accessor_index in target.items():
                    attribute = ref(accessors, accessor_index, f'mesh {mesh_index} morph {semantic}')
                    require(attribute['count'] == vertex_count, 'Morph target count mismatch')

    # Core material texture properties and extension properties named *Texture.
    def material_references(value, context):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == 'extras':
                    continue
                if key.endswith('Texture') and isinstance(child, dict):
                    ref(textures, child.get('index'), context + '.' + key)
                material_references(child, context + '.' + key)
        elif isinstance(value, list):
            for child in value:
                material_references(child, context)

    for index, material in enumerate(materials):
        material_references(material, f'material {index}')
    for index, texture in enumerate(textures):
        if 'source' in texture:
            ref(images, texture['source'], f'texture {index} image')
        if 'sampler' in texture:
            ref(samplers, texture['sampler'], f'texture {index} sampler')
        for extension in texture.get('extensions', {}).values():
            if isinstance(extension, dict) and 'source' in extension:
                ref(images, extension['source'], f'texture {index} extension image')

    embedded_images = []
    for index, entry in enumerate(images):
        require('uri' not in entry and 'bufferView' in entry, f'image {index}: not BIN embedded')
        view = ref(views, entry['bufferView'], f'image {index} bufferView')
        require('byteStride' not in view, f'image {index}: strided bufferView')
        start, size = view.get('byteOffset', 0), view['byteLength']
        image_data = binary[start:start + size]
        mime = entry.get('mimeType')
        require(mime in {'image/png', 'image/jpeg'},
                f'image {index}: unsupported embedded image MIME type {mime!r}')
        if mime == 'image/png':
            dimensions = png_details(image_data, f'image {index}')
            resource_check = 'PNG chunks, CRC, zlib and noninterlaced scanline bounds'
        else:
            require(len(image_data) > 4 and image_data.startswith(b'\xff\xd8') and image_data.endswith(b'\xff\xd9'),
                    f'image {index}: invalid JPEG start/end markers')
            dimensions = None
            resource_check = 'JPEG start/end markers only; pixel decoding not performed'
        embedded_images.append({'index': index, 'name': entry.get('name'), 'mimeType': entry['mimeType'],
            'bytes': size, 'dimensions': dimensions, 'sha256': hashlib.sha256(image_data).hexdigest(),
            'embedded': True, 'resourceCheck': resource_check})
    if 'scene' in document:
        ref(scenes, document['scene'], 'default scene')
    for scene_index, scene in enumerate(scenes):
        for node_index in scene.get('nodes', []):
            ref(nodes, node_index, f'scene {scene_index} node')
    for index, node in enumerate(nodes):
        if 'mesh' in node:
            ref(meshes, node['mesh'], f'node {index} mesh')
        for child in node.get('children', []):
            ref(nodes, child, f'node {index} child')

    after = hashlib.sha256(path.read_bytes()).hexdigest()
    require(after == digest, 'GLB bytes changed during inspection')
    return {
        'schema': 'embedded-glb-inspection/v1',
        'inspectedAt': datetime.now(timezone.utc).isoformat(),
        'status': 'passed', 'artifactPath': str(path),
        'sha256Before': digest, 'sha256After': after,
        'expectedSha256': expected_sha256,
        'checks': {'embeddedBuffersAndImages': True, 'chunkBoundsAndAlignment': True,
            'bufferDeclaredLengths': True, 'allBufferViewRanges': True,
            'allAccessorRangesIncludingSparse': True, 'meshAccessorAndMaterialReferences': True,
            'textureImageReferences': True, 'materialTextureAndSamplerReferences': True,
            'meshVertexIndexValues': True, 'sceneNodeAndMeshReferences': True,
            'embeddedImageIntegrity': 'See each embeddedImages.resourceCheck; JPEG is marker-only',
            'inputHashUnchanged': True},
        'notChecked': ['Complete glTF semantic validity and extension semantics',
            'Hierarchy cycles, animation, skinning, floating point content and morph evaluation',
            'JPEG pixel decoding and interlaced PNG scanline semantics',
            'Visual appearance, scale, manufacturing accuracy, and browser loading'],
        'counts': {'scenes': len(scenes), 'nodes': len(nodes), 'meshes': len(meshes),
            'primitives': primitive_count, 'materials': len(materials), 'images': len(images),
            'textures': len(textures), 'buffers': len(buffers), 'bufferViews': len(views),
            'accessors': len(accessors), 'sparseAccessors': len(sparse_records),
            'samplers': len(samplers), 'chunks': len(chunks)},
        'embeddedImages': embedded_images,
        'extensionsUsed': document.get('extensionsUsed', []),
        'scope': ('Read-only GLB v2 container, embedded BIN and PNG/JPEG resources, every chunk/buffer/bufferView/accessor '
            'range (including sparse range and index handling), mesh/material/texture/sampler references, '
            'mesh vertex index values, basic scene/node/mesh references, PNG signature/IHDR/dimensions/chunk CRC/'
            'zlib data and noninterlaced scanline bounds, and before/after SHA256 checks. '
            f'Sparse accessor instances checked: {len(sparse_records)}. '
            'Not a complete glTF semantic, extension, hierarchy, animation, skinning, image appearance, '
            'manufacturing, visual, or browser validator. JPEG checks only start/end markers. '
            'Draco, Meshopt, external/data-URI resources and non-PNG/JPEG images are unsupported. '
            'No network requests or credentials are used.'),
        'inspector': str(Path(__file__).resolve()),
    }



def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact', type=Path)
    parser.add_argument('--report', '--output', dest='report', type=Path, required=True)
    parser.add_argument('--expected-sha256')
    args = parser.parse_args(argv)
    output = args.report.expanduser().absolute()
    if output.exists() or output.is_symlink():
        parser.error(f'Refusing to overwrite existing report: {output}')
    try:
        report = inspect(args.artifact.expanduser().resolve(strict=True), args.expected_sha256)
        code = 0
    except Exception as exc:
        report = {'schema': 'embedded-glb-inspection/v1',
            'inspectedAt': datetime.now(timezone.utc).isoformat(),
            'artifactPath': str(args.artifact.expanduser().absolute()), 'status': 'failed',
            'error': type(exc).__name__ + ': ' + str(exc),
            'validationComplete': False,
            'note': 'A malformed input or unsupported resource failed this bounded inspection. Unexecuted checks are not reported as passed.'}
        code = 1
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'report': str(output), 'status': report['status'],
                      'sha256': report.get('sha256After'), 'counts': report.get('counts'),
                      'error': report.get('error')}, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
