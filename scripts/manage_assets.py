"""List, verify or import exact project assets; optionally fetch official model weights."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tempfile
import urllib.request
import zipfile

DEFAULT_MANIFEST=Path(__file__).resolve().parents[1]/'assets/manifest.json'


def digest(path):
    value=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def destination(root,relative):
    name=PurePosixPath(relative)
    if name.is_absolute() or '..' in name.parts or '\\' in relative or ':' in relative:
        raise ValueError('Asset paths must remain relative to the selected asset root.')
    target=(root/Path(*name.parts)).resolve()
    if not target.is_relative_to(root) or target==root:
        raise ValueError('Asset destination escapes its root.')
    return target


def verified(path,spec):
    return path.is_file() and path.stat().st_size==spec['bytes'] and digest(path)==spec['sha256']


def save_stream(handle,target,spec):
    if target.exists():
        if verified(target,spec):return 'already_verified'
        raise ValueError(f"Refusing to replace a mismatched existing asset: {spec['path']}")
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        count=0;value=hashlib.sha256()
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.asset-',suffix='.part',delete=False) as output:
            temporary=Path(output.name)
            while True:
                block=handle.read(min(1024*1024,spec['bytes']-count+1))
                if not block:break
                count+=len(block)
                if count>spec['bytes']:raise ValueError('Asset exceeds its registered byte size.')
                value.update(block);output.write(block)
        if count!=spec['bytes'] or value.hexdigest()!=spec['sha256']:
            raise ValueError(f"Asset checksum or byte size mismatch: {spec['path']}")
        if target.exists():raise FileExistsError('Destination appeared during asset import.')
        temporary.replace(target);temporary=None
        return 'imported'
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['list','verify','import-zip','download'])
    parser.add_argument('--manifest',type=Path,default=DEFAULT_MANIFEST)
    parser.add_argument('--root',type=Path,default=Path('assets/local'))
    parser.add_argument('--group',choices=['all','render','research','calibration','models','masks','comparison'],default='all')
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--asset',action='append',help='Select one or more registered asset IDs.')
    args=parser.parse_args(argv)
    root=args.root.expanduser().resolve()
    try:
        manifest=json.loads(args.manifest.read_text(encoding='utf-8'))
        specs=[x for x in manifest['assets'] if args.group=='all' or args.group in x['groups']]
        if args.asset:
            wanted=set(args.asset)
            if not wanted.issubset({x['id'] for x in specs}):raise ValueError('Asset ID is unknown or outside the selected group.')
            specs=[x for x in specs if x['id'] in wanted]
        if not specs:raise ValueError('No assets selected.')
        rows=[]
        if args.command=='import-zip':
            if not args.archive:raise ValueError('import-zip requires --archive.')
            with zipfile.ZipFile(args.archive) as archive:
                for spec in specs:
                    matches=[]
                    for info in archive.infolist():
                        name=PurePosixPath(info.filename)
                        if info.is_dir() or name.is_absolute() or '..' in name.parts or '\\' in info.filename or ':' in info.filename:continue
                        mode=info.external_attr>>16
                        if (mode&0o170000)==0o120000:continue
                        if info.filename==spec['path'] or info.filename.endswith('/'+spec['path']):matches.append(info)
                    if len(matches)>1:raise ValueError(f"Ambiguous archive members for {spec['path']}")
                    status='not_in_archive'
                    if matches:
                        if matches[0].file_size!=spec['bytes']:raise ValueError('Archive member size differs from the asset register.')
                        with archive.open(matches[0]) as handle:status=save_stream(handle,destination(root,spec['path']),spec)
                    rows.append({'id':spec['id'],'status':status})
                if all(x['status']=='not_in_archive' for x in rows):raise ValueError('The archive contains no selected registered assets.')
        elif args.command=='download':
            if not args.asset:raise ValueError('download requires explicit --asset IDs; it never downloads everything implicitly.')
            for spec in specs:
                url=spec.get('download_url')
                if spec['kind']!='model_weights' or not url or not url.startswith('https://github.com/ultralytics/assets/releases/download/'):
                    raise ValueError('Only registered official model downloads are enabled. Import prepared footage or mask logs from the approved archive.')
                target=destination(root,spec['path'])
                if target.exists():
                    if not verified(target,spec):raise ValueError('Existing asset is different; it will not be replaced.')
                    status='already_verified'
                else:
                    request=urllib.request.Request(url,headers={'User-Agent':'vehicle-counting-asset-retrieval/0.1'})
                    with urllib.request.urlopen(request,timeout=60) as handle:status=save_stream(handle,target,spec)
                rows.append({'id':spec['id'],'status':status})
        else:
            for spec in specs:
                target=destination(root,spec['path'])
                status=('verified' if verified(target,spec) else 'mismatch') if target.exists() else 'missing'
                rows.append({'id':spec['id'],'path':spec['path'],'bytes':spec['bytes'],'sha256':spec['sha256'],'status':status})
        passed=args.command!='verify' or all(x['status']=='verified' for x in rows)
        print(json.dumps({'command':args.command,'group':args.group,'assets':rows,'passed':passed,'new_inference':False},indent=2))
        return 0 if passed else 2
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as error:
        parser.exit(2,f'Asset preparation failed: {error}\n')


if __name__=='__main__':sys.exit(main())
