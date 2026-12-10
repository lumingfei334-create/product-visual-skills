#!/usr/bin/env python3
"""Build a standalone local Blender GLB preview without cloud task metadata.

Uses only existing local third-party JavaScript; does not install or download.
The final destination must be new, keeping every prior delivery unchanged.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import struct
import unicodedata

SCRIPT_DIR=Path(__file__).resolve().parent
VIEWER=SCRIPT_DIR.parent/'assets'/'viewer'
EXPECTED_LIBRARY_SHA='af53bc688a5035ff7d820551c1af7ac7e69a69ff6d33dfeaa99b2a9be7cf1df3'
DEFAULT_FOCUSES={
    'overview':{'label':'Overview','direction':[1.0,.40,3.5]},
    'saddle':{'label':'Saddle','direction':[.55,.40,1.4],
              'groups':[{'name':'shell','prefixes':['Saddle','Seat_Cushion']}],
              'excludeContains':['rail','clamp','reflector','bracket']},
    'drivetrain':{'label':'Drivetrain','direction':[.15,.16,1.0],
                  'groups':[{'name':name.lower(),'prefixes':['DT_'+name]}
                            for name in ['Chain','Crank','Cassette','Derailleur']]},
    'derailleur':{'label':'Derailleur','direction':[-.15,.12,1.0],
                  'groups':[{'name':'derailleur','prefixes':['DT_Derailleur']}]},
    'logos':{'label':'Markings','direction':[.06,.035,1.0],
             'groups':[{'name':'decals','prefixes':['PhotoDecal']}],
             'excludeContains':['wheel','rim']}
}

def parse_views(value):
    views=[item.strip() for item in value.split(',')]
    if not views or any(not re.fullmatch(r'[a-z][a-z0-9_-]{0,47}',item) for item in views):
        raise argparse.ArgumentTypeError('Views must be comma-separated lowercase identifiers.')
    if len(views)!=len(set(views)):
        raise argparse.ArgumentTypeError('Views must not repeat.')
    if views[0]!='overview':
        raise argparse.ArgumentTypeError('The first view must be overview; append the desired detail modes.')
    return views

def parse_revision(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',value):
        raise argparse.ArgumentTypeError('Revision must be 1–64 letters/digits/dots/underscores/hyphens, starting with a letter or digit.')
    return value

def digest(data):return hashlib.sha256(data).hexdigest()

def normalize_name(value):
    return ''.join(character for character in unicodedata.normalize('NFKC',value).lower() if character.isalnum())

def library_code():
    raw=(VIEWER/'library-prefix.js').read_bytes()
    if digest(raw)!=EXPECTED_LIBRARY_SHA:
        raise ValueError('Vendored runtime changed. Reinspect the library aliases before using it.')
    code=raw.decode('utf-8')
    if 'lux3d-data' in code:
        raise ValueError('Unexpected application entry point in library prefix.')
    provenance=json.loads((VIEWER/'provenance.json').read_text(encoding='utf-8'))
    if provenance['artifact']['sha256']!=EXPECTED_LIBRARY_SHA:
        raise ValueError('Vendored runtime provenance disagrees with the verified library.')
    for entry in provenance['licenseFiles']:
        if Path(entry['path']).name!=entry['path'] or digest((VIEWER/entry['path']).read_bytes())!=entry['sha256']:
            raise ValueError('Vendored license file is missing or differs from its provenance.')
    return code, {'librarySha256':digest(raw),'threeVersion':'0.185.1',
                  'licenseHashesVerified':True,
                  'method':'Vendored unchanged third-party library prefix with retained licenses; no plugin installation required.'}

def focus_config(path):
    focuses=json.loads(json.dumps(DEFAULT_FOCUSES))
    if path:
        overrides=json.loads(path.expanduser().read_text(encoding='utf-8'))
        if not isinstance(overrides,dict):raise ValueError('Focus config must be an object keyed by view identifier.')
        focuses.update(overrides)
    for name,spec in focuses.items():
        if not re.fullmatch(r'[a-z][a-z0-9_-]{0,47}',name) or not isinstance(spec,dict):
            raise ValueError('Invalid focus identifier/specification.')
        if not isinstance(spec.get('label'),str) or not spec['label'].strip():
            raise ValueError(f'Focus {name} needs a nonempty label.')
        direction=spec.get('direction')
        if not isinstance(direction,list) or len(direction)!=3 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and abs(x)<1e6 for x in direction) or not any(direction):
            raise ValueError(f'Focus {name} needs a finite, nonzero direction [x,y,z].')
        if name=='overview':
            if spec.get('groups'):raise ValueError('Overview always frames the whole model; groups are not applicable.')
            continue
        groups=spec.get('groups')
        if not isinstance(groups,list) or not groups:raise ValueError(f'Focus {name} requires at least one selector group.')
        seen=set()
        for group in groups:
            if not isinstance(group,dict) or not isinstance(group.get('name'),str) or not group['name'] or group['name'] in seen:
                raise ValueError(f'Focus {name} has invalid or duplicate group names.')
            seen.add(group['name'])
            prefixes=group.get('prefixes')
            if not isinstance(prefixes,list) or not prefixes or any(not isinstance(p,str) or not normalize_name(p) for p in prefixes):
                raise ValueError(f'Focus {name} needs nonempty alphanumeric prefixes in every group.')
        excluded=spec.setdefault('excludeContains',[])
        if not isinstance(excluded,list) or any(not isinstance(p,str) or not normalize_name(p) for p in excluded):
            raise ValueError(f'Focus {name} has invalid excludeContains entries.')
        fraction=spec.setdefault('maxExtentFraction',.8)
        if not isinstance(fraction,(int,float)) or isinstance(fraction,bool) or not 0<fraction<=1:
            raise ValueError(f'Focus {name} maxExtentFraction must be in (0,1].')
    return focuses

def inspect_model(raw):
    if len(raw)<28 or raw[:4]!=b'glTF':raise ValueError('Input is not a GLB container.')
    version,length=struct.unpack_from('<II',raw,4)
    if version!=2 or length!=len(raw):raise ValueError('Invalid GLB version/length.')
    json_length,kind=struct.unpack_from('<II',raw,12)
    if kind!=0x4E4F534A or 20+json_length>len(raw):raise ValueError('First GLB chunk must be valid JSON within the container.')
    gltf=json.loads(raw[20:20+json_length])
    if not gltf.get('scenes') or not gltf.get('nodes') or not gltf.get('meshes'):
        raise ValueError('GLB must contain an actual scene, nodes and meshes.')
    for record in gltf.get('buffers',[])+gltf.get('images',[]):
        uri=record.get('uri')
        if uri and not uri.startswith('data:'):raise ValueError('All model buffers/images must be embedded.')
    unsupported=set(gltf.get('extensionsUsed',[]))&{'KHR_draco_mesh_compression','KHR_texture_basisu'}
    if unsupported:
        raise ValueError('This local viewer expects uncompressed Blender GLB with PNG/JPEG images; unsupported: '+', '.join(sorted(unsupported)))
    # Source-bearing hybrid assets require their source-aware delivery workflow.
    # Never delete truthful provenance just to satisfy this local-only helper.
    inherited=[]
    def inspect_provenance(value,location='$'):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in ('lux3d_source_sha256','sourceRetainedObjects','source_glb_sha256','cloudTaskBinding') and item:
                    inherited.append({'location':location,'key':key})
                inspect_provenance(item,location+'.'+key)
        elif isinstance(value,list):
            for i,item in enumerate(value):inspect_provenance(item,f'{location}[{i}]')
    inspect_provenance(gltf)
    if inherited:raise ValueError('Source-inheritance metadata requires a source-aware delivery workflow. Preserve it; do not strip it to use this local-only helper: '+json.dumps(inherited,ensure_ascii=False))
    names=[node.get('name','') for node in gltf.get('nodes',[])]
    return {'nodes':len(gltf['nodes']),'meshes':len(gltf['meshes']),
            'materials':len(gltf.get('materials',[])),'images':len(gltf.get('images',[])),
            'nodeNames':names,'structuralScope':'Container and embedded-resource checks only; browser loading/interaction requires separate QA.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',type=Path,help='Actual final local Blender GLB.')
    parser.add_argument('--output-dir',type=Path,help='New delivery directory; never overwrites an existing one.')
    parser.add_argument('--revision',type=parse_revision,default='local',help='Local revision identifier.')
    parser.add_argument('--title',default='Product Model · Blender',help='Visible page title, independent of brand/color.')
    parser.add_argument('--views',type=parse_views,default=['overview'],
                        help='Requested view IDs, starting with overview. Built-ins: '+', '.join(DEFAULT_FOCUSES))
    parser.add_argument('--focus-config',type=Path,help='JSON mapping of custom/overridden view specifications; see references/preview.md.')
    parser.add_argument('--provenance',choices=['local'],help='Explicit declaration that all delivered geometry is local; required for builds.')
    parser.add_argument('--subtitle',help='Optional visible description of the local revision.')
    parser.add_argument('--check-runtime',action='store_true',help='Inspect the existing local runtime only; no model/build acceptance.')
    args=parser.parse_args()
    focuses=focus_config(args.focus_config)
    if any(name not in focuses for name in args.views):parser.error('A requested view is absent from the built-ins/focus config.')
    title=args.title
    details=' / '.join(focuses[name]['label'] for name in args.views if name!='overview')
    subtitle=args.subtitle or ('Offline Blender model preview'+(f' with detail views: {details}.' if details else '.'))
    prefix,runtime=library_code()
    if args.check_runtime:
        print(json.dumps({'runtimeAvailable':True,**runtime,'modelValidated':False,'previewBuilt':False},ensure_ascii=False,indent=2));return
    if not args.model or not args.output_dir:parser.error('--model and --output-dir are required.')
    if args.provenance!='local':parser.error('--provenance local is required. Source-bearing hybrid assets need their source-aware delivery workflow.')
    source=args.model.expanduser().resolve(strict=True)
    target=args.output_dir.expanduser().absolute()
    if target.exists() or target.is_symlink():raise ValueError('Destination exists; choose a new delivery directory.')
    # Canonicalize existing parents (for example macOS /tmp -> /private/tmp),
    # while refusing an existing final destination and never overwriting it.
    target=target.resolve(strict=False)
    if target.exists():raise ValueError('Resolved destination exists; choose a new delivery directory.')
    raw=source.read_bytes()
    structure=inspect_model(raw)
    sha=digest(raw)
    app=(SCRIPT_DIR/'preview_app.js').read_text(encoding='utf-8')
    notices=(VIEWER/'THIRD_PARTY_NOTICES.txt').read_text(encoding='utf-8')
    notice_header=('Local Blender revision preview. The application/UI is newly written for this local file. '
                   'Only the vendored unchanged third-party library prefix is reused; '
                   'the original cloud-delivery application and task metadata are absent.\n\n')
    notices=notice_header+notices
    payload=json.dumps({'schema':'bike-photo-3d.local-preview-data/v1','title':title,
                        'revision':args.revision,'requestedViews':args.views,
                        'focusConfig':{name:focuses[name] for name in args.views},
                        'provenance':'Local Blender revision','sha256':sha,
                        'modelBase64':base64.b64encode(raw).decode()},ensure_ascii=False).replace('<','\\u003c')
    page='''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; connect-src data: blob:; worker-src blob:; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>__TITLE__</title><style>
:root{color-scheme:light;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;color:#18372f;background:#f1f4f0}
*{box-sizing:border-box}body{margin:0}main{width:min(1500px,calc(100% - 48px));margin:34px auto 24px}header{display:flex;align-items:end;justify-content:space-between;gap:24px;margin-bottom:22px}.eyebrow{font-size:11px;letter-spacing:.13em;color:#597668;margin:0 0 12px}h1{font-size:clamp(22px,2.5vw,36px);font-weight:550;letter-spacing:-.025em;margin:0}.subtitle{font-size:13px;color:#61756c;margin:12px 0 0;line-height:1.6}.local-badge{font-size:12px;white-space:nowrap;border:1px solid #cbd8ce;border-radius:99px;padding:8px 12px;background:#e6eee8;color:#365e48}
.panel{border:1px solid #cbd7cd;border-radius:16px;overflow:hidden;background:#fff;box-shadow:0 10px 36px #13281d07}.toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:14px 18px;background:#fbfcfa;border-bottom:1px solid #dae2da}.view-buttons,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}button,a.download{font:inherit;font-size:13px;border:1px solid #c8d5cb;border-radius:7px;background:white;color:#214a38;padding:9px 16px;cursor:pointer;text-decoration:none}button:hover,a.download:hover{background:#edf3ec}button[aria-pressed="true"]{background:#1d4938;color:#fff;border-color:#1d4938}button:focus-visible,a:focus-visible{outline:3px solid #b5854b;outline-offset:3px}button:disabled,a[aria-disabled="true"]{opacity:.45;cursor:default}.reset{border-color:#baa184;color:#765932}.stage{height:clamp(420px,68vh,740px);position:relative;touch-action:none;background:radial-gradient(ellipse at 50% 36%,#fafcf9,#e5ebe5 90%)}canvas{display:block;width:100%;height:100%;outline:none;touch-action:none}canvas:focus-visible{outline:2px solid #b5854b;outline-offset:-3px}.loading{position:absolute;inset:0;display:grid;place-items:center;color:#5a7262;background:#eef2ed;font-size:14px;pointer-events:none}.loading[hidden]{display:none}.statusbar{display:flex;justify-content:space-between;gap:20px;border-top:1px solid #dae2da;padding:12px 18px;color:#597264;font-size:12px}.hint{color:#7c877e}footer{margin:18px 3px;color:#738077;font-size:11px;line-height:1.8}footer p{margin:5px 0}details{margin-top:10px}summary{cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:11px/1.5 ui-monospace,monospace;max-height:300px;overflow:auto;padding:12px;background:#e8eee7;border-radius:8px}
@media(max-width:720px){main{width:calc(100% - 24px);margin-top:20px}header{display:block}.local-badge{display:inline-block;margin-top:14px}.toolbar{align-items:flex-start;flex-direction:column;padding:12px}.stage{height:58vh;min-height:360px}.statusbar{display:block;line-height:1.7}.actions{width:100%;justify-content:space-between}button,a.download{padding:9px 13px}}
</style></head><body><main>
<header><div><p class="eyebrow">PRODUCT · LOCAL MODEL</p><h1>__TITLE__</h1><p class="subtitle">__SUBTITLE__</p></div><span class="local-badge">Blender revision · __REVISION__</span></header>
<section class="panel" aria-label="3D model preview">
<div class="toolbar"><div class="view-buttons" role="group" aria-label="Camera views">
__VIEW_BUTTONS__</div>
<div class="actions"><button type="button" class="reset" id="reset-view" disabled>Reset view</button><a class="download" id="download-model" href="#" download="scene.glb" aria-disabled="true">Download GLB ↓</a></div></div>
<div id="model-stage" class="stage" data-preview-state="waiting"><canvas id="model-canvas" tabindex="0" aria-label="Drag to orbit, scroll to zoom"></canvas><div class="loading" id="loading-overlay">Loading local model…</div></div>
<div class="statusbar"><span id="load-status" role="status">Loading</span><span class="hint">Drag to orbit · Scroll to zoom · Select a view</span></div></section>
<footer><p>Offline preview · Model SHA-256: <span id="model-sha">__SHA__</span></p><p>Use this preview to inspect geometry and materials. Verify dimensions against measured references.</p><details><summary>Open-source libraries and licenses</summary><pre>__NOTICES__</pre></details></footer>
</main><noscript>Enable JavaScript to interact, or open the accompanying scene.glb.</noscript>
<script id="local-model-data" type="application/json">__PAYLOAD__</script><script type="module">__LIBRARY__
__APP__</script></body></html>'''
    view_buttons=''.join(f'<button type="button" id="view-{name}" data-view="{name}" aria-pressed="{str(name=="overview").lower()}" disabled>{html.escape(focuses[name]["label"])}</button>' for name in args.views)
    values={'__TITLE__':html.escape(title),'__SUBTITLE__':html.escape(subtitle),
            '__REVISION__':html.escape(args.revision),'__VIEW_BUTTONS__':view_buttons,
            '__SHA__':sha,'__NOTICES__':html.escape(notices),
            '__PAYLOAD__':payload,'__LIBRARY__':prefix,'__APP__':app}
    page=re.sub('|'.join(re.escape(marker) for marker in values),lambda match:values[match.group()],page)
    # These are build records, not a cloud-delivery contract or claimed QA pass.
    record={'schema':'bike-photo-3d.local-preview/v1','title':title,'revision':args.revision,
            'requestedViews':args.views,'provenance':'Local Blender revision',
            'focusConfig':{name:focuses[name] for name in args.views},
            'builtAt':datetime.now(timezone.utc).isoformat(),'status':'built-awaiting-browser-verification',
            'model':{'path':'scene.glb','bytes':len(raw),'sha256':sha,**structure},
            'preview':{'path':'preview.html','selfContained':True,'interactiveBehaviorVerified':False},
            'runtime':runtime,'licenses':['THIRD_PARTY_NOTICES.txt','APACHE-2.0.txt'],
            'runtimeProvenance':'runtime-provenance.json'}
    target.mkdir(parents=True,exist_ok=False)
    (target/'scene.glb').write_bytes(raw)
    (target/'preview.html').write_text(page,encoding='utf-8')
    shutil.copyfile(VIEWER/'THIRD_PARTY_NOTICES.txt',target/'THIRD_PARTY_NOTICES.txt')
    shutil.copyfile(VIEWER/'APACHE-2.0.txt',target/'APACHE-2.0.txt')
    shutil.copyfile(VIEWER/'provenance.json',target/'runtime-provenance.json')
    record['preview']['sha256']=digest((target/'preview.html').read_bytes())
    (target/'local-preview.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'preview':str(target/'preview.html'),'model':str(target/'scene.glb'),
                      'record':str(target/'local-preview.json'),'status':record['status'],
                      'modelSha256':sha},ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,struct.error) as error:
        raise SystemExit('ERROR: '+str(error))
