#!/usr/bin/env python3
"""Read-only mesh scope comparison. Run with Blender --background --python ... -- ARGS.

No blend is saved. Exit 0 means unchanged outside the explicit allowed names;
exit 1 means a scope difference; exit 2 means comparison could not be completed.
"""
import argparse
import array
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True).encode()).hexdigest()


def file_hash(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def foreach_hash(items, prop, width, kind='f'):
    data = array.array(kind, [0]) * (len(items) * width)
    if data:
        items.foreach_get(prop, data)
    return hashlib.sha256(data.tobytes()).hexdigest()


def scalar(value):
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if hasattr(value, 'to_list'):
        return [scalar(v) for v in value.to_list()]
    if hasattr(value, 'items'):
        return {str(k): scalar(v) for k, v in value.items()}
    try:
        return [scalar(v) for v in value]
    except TypeError:
        raise TypeError('Cannot serialize value of type ' + type(value).__name__)


def custom_properties(value, active):
    if not hasattr(value, 'keys'):
        return {}
    try:
        keys = sorted(value.keys())
    except TypeError:  # Many nested RNA settings do not support custom ID properties.
        return {}
    return {str(k): freeze(value[k], active) for k in keys if k != '_RNA_UI'}


def freeze(value, active):
    if isinstance(value, bpy.types.ID):
        return id_reference(value, active)
    if hasattr(value, 'bl_rna'):
        return rna_state(value, active)
    if hasattr(value, 'items'):
        return {str(k): freeze(v, active) for k, v in value.items()}
    if value is None or isinstance(value, (str, bool, int, float)):
        return scalar(value)
    return [freeze(v, active) for v in value]


def rna_state(value, active=None, skip=()):
    """Capture persisted writable RNA, nested settings, and custom GN inputs.

    Read-only scalar runtime statistics and UI-only metadata are omitted; read-only
    collections/pointers are inspected because their contents can be editable.
    """
    active = set() if active is None else active
    marker = value.as_pointer()
    if marker in active:
        return {'recursive_reference': value.bl_rna.identifier}
    active = active | {marker}
    result = {'rna_type': value.bl_rna.identifier}
    omitted = {'rna_type', 'id_data', 'execution_time', 'persistent_uid', 'is_active',
               'is_override_data', 'show_expanded', 'show_on_cage', 'show_in_editmode'} | set(skip)
    for prop in value.bl_rna.properties:
        key = prop.identifier
        if key in omitted or (prop.is_readonly and prop.type not in {'POINTER', 'COLLECTION'}):
            continue
        item = getattr(value, key)
        if prop.type in {'BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM'}:
            result[key] = sorted(item) if isinstance(item, set) else scalar(item)
        elif prop.type == 'POINTER':
            result[key] = freeze(item, active)
        elif prop.type == 'COLLECTION':
            result[key] = [freeze(v, active) for v in item]
    result['custom_properties'] = custom_properties(value, active)
    return result


def image_state(image):
    packed = []
    if image.packed_file:
        packed.append(hashlib.sha256(bytes(image.packed_file.data)).hexdigest())
    elif getattr(image, 'packed_files', None):
        packed = [hashlib.sha256(bytes(v.packed_file.data)).hexdigest()
                  for v in image.packed_files if v.packed_file]
    result = {'source': image.source, 'size': list(image.size),
              'colorspace': image.colorspace_settings.name, 'alpha_mode': image.alpha_mode,
              'packed_sha256': packed}
    if not packed:
        path = Path(bpy.path.abspath(image.filepath, library=image.library))
        if image.source == 'FILE' and path.is_file():
            result['file_sha256'] = file_hash(path)
        elif image.source == 'GENERATED':
            pixels = array.array('f', [0]) * len(image.pixels)
            image.pixels.foreach_get(pixels)
            result['pixel_sha256'] = hashlib.sha256(pixels.tobytes()).hexdigest()
        else:
            raise ValueError('Cannot verify image resource: ' + image.name)
    return result


def id_reference(value, active):
    result = {'id_type': value.bl_rna.identifier, 'name': value.name_full,
              'library': value.library.filepath if value.library else None}
    if value.as_pointer() in active:
        return result
    if isinstance(value, bpy.types.Image):
        result['image'] = image_state(value)
    elif isinstance(value, bpy.types.NodeTree):
        result['node_tree'] = node_graph(value, active)
    elif isinstance(value, bpy.types.Object):
        # Modifier targets can be non-mesh objects; a target transform is still relevant.
        result['world_transform'] = [list(row) for row in value.matrix_world]
        result['type'] = value.type
    else:
        result['settings'] = rna_state(value, active,
            skip={'name', 'name_full', 'library', 'override_library', 'preview', 'asset_data',
                  'animation_data', 'original', 'users', 'use_fake_user', 'tag'})
    return result


def socket_default(socket):
    return freeze(socket.default_value, set()) if hasattr(socket, 'default_value') else None


def node_graph(tree, active=None):
    if tree is None:
        return None
    active = set() if active is None else active
    if tree.as_pointer() in active:
        return {'recursive_group': tree.name_full}
    active = active | {tree.as_pointer()}
    outputs = [node for node in tree.nodes
               if node.type in {'OUTPUT_MATERIAL', 'GROUP_OUTPUT'}
               and getattr(node, 'is_active_output', True)]
    # Generic texture/node trees without those output types are conservatively complete.
    if not outputs:
        outputs = list(tree.nodes)
    reachable = set()
    def visit(node):
        if node.name in reachable:
            return
        reachable.add(node.name)
        for inp in node.inputs:
            for link in inp.links:
                visit(link.from_node)
    for output in outputs:
        visit(output)
    nodes = []
    for name in sorted(reachable):
        node = tree.nodes[name]
        spec = {'name': name, 'type': node.bl_idname,
                'unlinked_inputs': {inp.identifier: socket_default(inp)
                                    for inp in node.inputs if not inp.is_linked},
                'links': sorted((link.to_socket.identifier, link.from_node.name,
                                 link.from_socket.identifier)
                                for inp in node.inputs for link in inp.links),
                'settings': rna_state(node, active, skip={
                    'name', 'inputs', 'outputs', 'internal_links', 'parent', 'location',
                    'location_absolute', 'dimensions', 'width', 'height', 'width_hidden',
                    'label', 'select', 'show_options', 'show_preview', 'hide', 'color',
                    'use_custom_color', 'warning_propagation'})}
        if node.type in {'VALUE', 'RGB'}:
            spec['constant_outputs'] = {s.identifier: socket_default(s) for s in node.outputs}
        nodes.append(spec)
    return nodes


def material_state(material):
    if material is None:
        return None
    result = {'use_nodes': material.use_nodes,
              'effective_graph': node_graph(material.node_tree) if material.use_nodes else None}
    for prop in ('surface_render_method', 'use_backface_culling', 'use_backface_culling_shadow',
                 'use_transparent_shadow', 'displacement_method', 'pass_index'):
        if hasattr(material, prop):
            result[prop] = scalar(getattr(material, prop))
    if not material.use_nodes:
        result.update(diffuse_color=list(material.diffuse_color),
                      metallic=material.metallic, roughness=material.roughness)
    # With nodes, material.diffuse_color is just the viewport swatch and is excluded.
    return result


def attribute_state(attribute):
    data = attribute.data
    result = {'name': attribute.name, 'type': attribute.data_type, 'domain': attribute.domain,
              'count': len(data), 'arrays': {}}
    if data:
        for prop in data[0].bl_rna.properties:
            if prop.identifier == 'rna_type' or prop.type not in {'BOOLEAN', 'INT', 'FLOAT'}:
                continue
            width = prop.array_length if prop.is_array else 1
            kind = {'BOOLEAN': 'b', 'INT': 'i', 'FLOAT': 'f'}[prop.type]
            result['arrays'][prop.identifier] = foreach_hash(data, prop.identifier, width, kind)
    return result


def object_state(obj, materials, view_layers, collection_render_paths):
    mesh = obj.data
    geometry = {'vertices': len(mesh.vertices), 'edges': len(mesh.edges),
        'polygons': len(mesh.polygons), 'loops': len(mesh.loops),
        'coordinates': foreach_hash(mesh.vertices, 'co', 3),
        'edge_vertices': foreach_hash(mesh.edges, 'vertices', 2, 'i'),
        'loop_vertices': foreach_hash(mesh.loops, 'vertex_index', 1, 'i'),
        'polygon_loop_starts': foreach_hash(mesh.polygons, 'loop_start', 1, 'i'),
        'polygon_loop_totals': foreach_hash(mesh.polygons, 'loop_total', 1, 'i'),
        'polygon_smoothing': foreach_hash(mesh.polygons, 'use_smooth', 1, 'b'),
        'attributes': [attribute_state(a) for a in sorted(mesh.attributes, key=lambda a: a.name)],
        'vertex_groups': {'names': [g.name for g in obj.vertex_groups],
            'weights': digest([[(g.group, g.weight) for g in v.groups] for v in mesh.vertices])}}
    if hasattr(mesh, 'corner_normals'):
        geometry['corner_normals'] = foreach_hash(mesh.corner_normals, 'vector', 3)
    if mesh.shape_keys:
        geometry['shape_keys'] = [{'name': key.name, 'value': key.value, 'mute': key.mute,
            'relative_key': key.relative_key.name if key.relative_key else None,
            'vertex_group': key.vertex_group, 'interpolation': key.interpolation,
            'coordinates': foreach_hash(key.data, 'co', 3)} for key in mesh.shape_keys.key_blocks]
    uv = {'layers': [{'name': layer.name, 'coordinates': foreach_hash(layer.data, 'uv', 2)}
                     for layer in mesh.uv_layers],
          'active_render': [layer.name for layer in mesh.uv_layers if layer.active_render]}
    slots = []
    for slot in obj.material_slots:
        mat = slot.material
        key = mat.name_full if mat else '__NONE__'
        if key not in materials:
            materials[key] = material_state(mat)
        slots.append({'link': slot.link, 'material_name': key,
                      'effective_material_hash': digest(materials[key])})
    visibility = {prop: getattr(obj, prop) for prop in
        ('hide_render', 'hide_viewport', 'visible_camera', 'visible_diffuse', 'visible_glossy',
         'visible_transmission', 'visible_volume_scatter', 'visible_shadow') if hasattr(obj, prop)}
    visibility['view_layers'] = {}
    for layer in view_layers:
        if obj.name in layer.objects:
            visibility['view_layers'][layer.name] = {'hidden': obj.hide_get(view_layer=layer),
                                                    'visible': obj.visible_get(view_layer=layer)}
    visibility['collection_render_paths'] = collection_render_paths.get(obj.name, [])
    return {'geometry': geometry, 'uv': uv,
        'materials': {'slots': slots,
            'polygon_material_indices': foreach_hash(mesh.polygons, 'material_index', 1, 'i')},
        'world_transform': [list(row) for row in obj.matrix_world], 'visibility': visibility,
        'modifiers': [rna_state(modifier) for modifier in obj.modifiers]}


def snapshot(path, scene_name, excluded_collections):
    before = file_hash(path)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.data.scenes.get(scene_name) if scene_name else bpy.context.scene
    if scene is None:
        raise ValueError('Scene not found: ' + str(scene_name))
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    excluded = set()
    found_exclusions = set()
    render_paths = {}
    def visit(collection, path=(), hidden=False, inherited_exclusion=False):
        is_root = collection == scene.collection
        path = path if is_root else path + (collection.name,)
        hidden = hidden or collection.hide_render
        omit = inherited_exclusion or collection.name in excluded_collections
        if collection.name in excluded_collections:
            found_exclusions.add(collection.name)
        for obj in collection.objects:
            if omit:
                excluded.add(obj.name)
            if obj.type == 'MESH':
                render_paths.setdefault(obj.name, []).append({'path': list(path), 'hidden': hidden})
        for child in collection.children:
            visit(child, path, hidden, omit)
    visit(scene.collection)
    for paths in render_paths.values():
        paths.sort(key=lambda entry: entry['path'])
    mats, objects, ignored = {}, {}, []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.name in excluded:
            ignored.append({'name': obj.name, 'reason': 'excluded collection' if obj.name in excluded else 'non-mesh'})
            continue
        objects[obj.name] = object_state(obj, mats, scene.view_layers, render_paths)
    after = file_hash(path)
    if after != before:
        raise ValueError('Input changed during inspection: ' + str(path))
    return {'path': str(path), 'scene': scene.name, 'blend_sha256': before,
            'objects': objects, 'ignored': ignored,
            'excluded_collections_found': sorted(found_exclusions),
            'requested_exclusions_not_found': sorted(set(excluded_collections) - found_exclusions)}


def compare(old, new, prefixes, allowed_names):
    def allowed(name):
        return name in allowed_names or any(name.startswith(prefix) for prefix in prefixes)
    old_names = {n for n in old['objects'] if not allowed(n)}
    new_names = {n for n in new['objects'] if not allowed(n)}
    removed, added = sorted(old_names-new_names), sorted(new_names-old_names)
    changes, permitted = [], []
    for name in sorted(old_names & new_names):
        a, b = old['objects'][name], new['objects'][name]
        fields = {key: {'old_hash': digest(a[key]), 'new_hash': digest(b[key]),
                        'old': a[key], 'new': b[key]} for key in a if a[key] != b[key]}
        if fields:
            changes.append({'name': name, 'changes': fields})
    for name in sorted(set(old['objects']) | set(new['objects'])):
        if not allowed(name):
            continue
        a, b = old['objects'].get(name), new['objects'].get(name)
        fields = [key for key in (a or b) if a is None or b is None or a[key] != b[key]]
        permitted.append({'name': name, 'changed_fields': fields,
            'status': 'added' if a is None else 'removed' if b is None else 'modified' if fields else 'unchanged'})
    return {'passed': not (removed or added or changes),
        'compared_mesh_count': len(old_names & new_names),
        'unchanged_mesh_count': len(old_names & new_names) - len(changes),
        'unexpected_added_objects': added, 'unexpected_removed_objects': removed,
        'unexpected_modified_objects': changes, 'permitted_objects': permitted}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path)
    parser.add_argument('new', type=Path)
    parser.add_argument('--old-scene')
    parser.add_argument('--new-scene')
    parser.add_argument('--allow-prefix', action='append', default=[])
    parser.add_argument('--allow-name', action='append', default=[])
    parser.add_argument('--exclude-collection', action='append', default=[])
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(argv)
    for value in args.allow_prefix + args.allow_name + args.exclude_collection:
        if not value.strip():
            parser.error('Empty scope selectors are not allowed')
    report_path = args.report.expanduser().absolute()
    if report_path.exists() or report_path.is_symlink():
        parser.error('Refusing to overwrite existing report: ' + str(report_path))
    report = {'schema': 'blend-scope-comparison/v1',
        'checked_at': datetime.now(timezone.utc).isoformat(), 'passed': False,
        'scope': {'allow_prefixes': args.allow_prefix, 'allow_names': args.allow_name,
                  'exclude_collections': args.exclude_collection},
        'limitations': ['Exact mesh/settings comparison at the saved current frame, not visual or physical equivalence.',
            'Non-mesh objects, global rendering, camera/world settings and animation playback are not compared.',
            'Node-based material viewport diffuse_color is ignored; render nodes and modifier settings are compared.',
            'Modifier RNA, custom inputs and linked node trees are compared, not a complete evaluated dependency graph; external caches, drivers and simulations are not validated.']}
    code = 2
    try:
        old = snapshot(args.old.expanduser().resolve(strict=True), args.old_scene, args.exclude_collection)
        new = snapshot(args.new.expanduser().resolve(strict=True), args.new_scene, args.exclude_collection)
        report['old'] = {k: v for k, v in old.items() if k != 'objects'}
        report['new'] = {k: v for k, v in new.items() if k != 'objects'}
        report.update(compare(old, new, args.allow_prefix, set(args.allow_name)))
        code = 0 if report['passed'] else 1
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    with report_path.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print('SCOPE_CHECK ' + json.dumps({key: report.get(key) for key in
        ('passed', 'compared_mesh_count', 'unchanged_mesh_count', 'error')}
        | {'report': str(report_path), 'exit_code': code}, ensure_ascii=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
