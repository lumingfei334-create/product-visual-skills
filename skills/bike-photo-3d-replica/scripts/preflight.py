#!/usr/bin/env python3
"""Read-only local capability inventory. Does not install, connect, spend or read keys.

Blender MCP connection must be verified by an actual callable tool separately.
Python standard library only; portable paths and optional explicit overrides.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys


def executable(value):
    if not value:return None
    path=Path(value).expanduser()
    if path.is_file() and (os.name=='nt' or os.access(path,os.X_OK)):return str(path.resolve())
    found=shutil.which(str(value))
    return str(Path(found).resolve()) if found else None


def probe_version(path):
    if not path:return {'status':'not-found-in-searched-paths','nextStep':'Discover available runtimes or supply the executable explicitly; this does not prove it is uninstalled.'}
    try:
        run=subprocess.run([path,'--version'],capture_output=True,text=True,timeout=15,check=False)
        line=(run.stdout or run.stderr).strip().splitlines()
        return {'path':path,'status':'available' if run.returncode==0 else 'version-probe-failed',
                'exitCode':run.returncode,'version':line[0][:240] if line else None}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {'path':path,'status':'version-probe-failed','error':type(exc).__name__}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blender',help='Executable path/name; detected if omitted')
    p.add_argument('--node',help='Node executable path/name; detected if omitted')
    p.add_argument('--node-modules',type=Path,help='Optional node_modules directory for preview QA')
    p.add_argument('--browser',help='Optional Chromium executable path; not launched')
    p.add_argument('--lux3d-skill',type=Path,help='Current installed Lux3D skill directory or SKILL.md')
    p.add_argument('--codex-home',type=Path,help='Catalog root; defaults to CODEX_HOME or ~/.codex')
    p.add_argument('--report',type=Path,help='Write a new JSON report; refuse overwrite')
    a=p.parse_args()
    home=Path.home()
    codex=(a.codex_home or Path(os.environ.get('CODEX_HOME',str(home/'.codex')))).expanduser()
    blender=executable(a.blender) if a.blender else executable('blender')
    if not blender and not a.blender:
        candidates=[Path('/Applications/Blender.app/Contents/MacOS/Blender'),home/'Applications/Blender.app/Contents/MacOS/Blender',Path('/snap/bin/blender')]
        for env in ('PROGRAMFILES','PROGRAMFILES(X86)'):
            if os.environ.get(env):candidates+=sorted((Path(os.environ[env])/'Blender Foundation').glob('Blender*/blender.exe'),reverse=True)
        blender=next((v for v in (executable(p) for p in candidates) if v),None)
    candidates=[]
    if a.lux3d_skill:
        path=a.lux3d_skill.expanduser()
        candidates=[path if path.name=='SKILL.md' else path/'SKILL.md']
    else:
        candidates=list((codex/'plugins/cache').glob('*/aholo-lux3d/*/skills/lux3d/SKILL.md'))
        candidates+=list((codex/'skills').glob('*lux3d*/SKILL.md'))
    located=[]
    for path in sorted(set(candidates)):
        if path.is_file():
            directory=path.parent
            located.append({'skill':str(path.resolve()),'commerceScriptPresent':(directory/'scripts/commerce.py').is_file(),
                            'runtimeSetupPresent':(directory/'scripts/setup_runtime.py').is_file()})
    modules={}
    if a.node_modules:
        root=a.node_modules.expanduser()
        modules={name:{'located':(root/name/'package.json').is_file()} for name in ('playwright-core','pngjs')}
    result={'schema':'bike-photo-replica.preflight/v1','checkedAt':datetime.now(timezone.utc).isoformat(),
      'platform':{'system':platform.system(),'machine':platform.machine(),'python':platform.python_version()},
      'blender':probe_version(blender),'node':probe_version(executable(a.node or 'node')),
      'previewQaModules':{'status':'paths-checked' if a.node_modules else 'not-probed','packages':modules},
      'browser':{'status':'path-located' if executable(a.browser) else ('missing' if a.browser else 'not-probed'),'path':executable(a.browser)},
      'lux3d':{'status':'files-located' if located else 'not-found-in-searched-paths','candidates':located,
               'pluginEnabled':'not-probed; inspect current skill/tool registry','accountConnection':'not-probed'},
      'blenderMcp':{'status':'not-probed','requiredNextStep':'Discover a callable Blender MCP tool and perform a fresh non-mutating bpy probe; do not infer connection from this report.'},
      'credentialsRead':False,'networkRequests':0,'cloudCreditsSpent':0}
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True)
        with a.report.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as exc:
        print(json.dumps({'status':'error','error':str(exc)}),file=sys.stderr);sys.exit(2)
