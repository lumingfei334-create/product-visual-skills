#!/usr/bin/env python3
"""Create a fresh local revision with hashed references and immutable baseline copies.

No cloud calls, budget changes, credential access or implicit visual-review claims.
Existing revision directories are never overwritten.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def safe_id(value):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',value):
        raise argparse.ArgumentTypeError('Revision must be 1–64 letters, digits, hyphens or underscores, starting with a letter/digit.')
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,required=True)
    p.add_argument('--revision',type=safe_id,required=True)
    p.add_argument('--request',required=True)
    p.add_argument('--baseline',type=Path,action='append',default=[])
    p.add_argument('--reference',type=Path,action='append',default=[])
    p.add_argument('--copy-references',action='store_true')
    p.add_argument('--allow-prefix',action='append',default=[])
    p.add_argument('--allow-name',action='append',default=[])
    p.add_argument('--constraint',action='append',default=[])
    args=p.parse_args()
    if not args.request.strip():p.error('--request cannot be empty')
    if any(not v for v in args.allow_prefix+args.allow_name):p.error('Empty allow rules are not permitted')
    records=[]
    for role,paths in [('baseline',args.baseline),('reference',args.reference)]:
        for source in paths:
            source=source.expanduser().resolve(strict=True)
            if not source.is_file():raise ValueError(f'Not a regular file: {source}')
            if role=='baseline' and source.suffix.lower() not in ('.blend','.glb'):
                raise ValueError('Baseline must be a .blend or .glb file')
            if role=='reference' and source.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.tif','.tiff','.bmp','.heic','.heif'):
                raise ValueError('Reference must be a supported image file')
            records.append({'role':role,'source':str(source),'bytes':source.stat().st_size,'sha256':sha(source)})
    project=args.project.expanduser().resolve()
    revision=project/'revisions'/args.revision
    # mkdir without exist_ok is the race-safe overwrite guard.
    revision.parent.mkdir(parents=True,exist_ok=True)
    revision.mkdir()
    for name in ('before','source','assembly','renders','qa','references'):
        (revision/name).mkdir()
    for index,record in enumerate(records):
        if record['role']=='baseline' or args.copy_references:
            folder='before' if record['role']=='baseline' else 'references'
            source=Path(record['source'])
            target=revision/folder/f'{index:03d}-{record["sha256"][:12]}-{source.name}'
            shutil.copy2(source,target)
            if sha(target)!=record['sha256']:raise RuntimeError('Snapshot hash mismatch')
            record['snapshot']=str(target.relative_to(revision))
    report={'schema':'bike-photo-replica.revision/v1','revision':args.revision,
        'createdAt':datetime.now(timezone.utc).isoformat(),'request':args.request,
        'status':'prepared','allowedChanges':{'prefixes':args.allow_prefix,'names':args.allow_name},
        'constraints':args.constraint,'files':records,
        'referenceReview':'pending; file selection/hashes are not visual validation',
        'environmentCheck':'pending','visualReview':'pending','spendingRecord':'Use the project/provider ledger; no submission or budget change performed by this helper.'}
    (revision/'revision.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'prepared','revision':str(revision),'record':str(revision/'revision.json'),'files':len(records)}))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError) as exc:
        print(json.dumps({'status':'error','error':str(exc)}),file=sys.stderr)
        sys.exit(2)
