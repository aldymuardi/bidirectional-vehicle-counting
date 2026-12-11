"""Check source syntax, declared file hashes, document links and cleared notebooks."""
from __future__ import annotations

import ast
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'provenance/public_file_manifest.json'


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    value=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def local_target(source,value):
    relative,_,anchor=value.partition('#')
    if re.match(r'^[A-Za-z]+:',relative):return None
    target=(source.parent/relative).resolve() if relative else source
    if not target.is_relative_to(ROOT) or not target.exists():
        raise ValueError(f'Local document target is missing: {source.relative_to(ROOT)} -> {value}')
    if anchor and target.suffix=='.md':
        titles=re.findall(r'^#+\s+(.+)$',target.read_text(encoding='utf-8'),re.M)
        if anchor not in [re.sub(r'[^\w\- ]','',title).lower().replace(' ','-') for title in titles]:
            raise ValueError('Local Markdown anchor is missing: '+value)
    return value


def main():
    declared=read(MANIFEST)['files']
    python_files=notebooks=code_cells=links=0
    for relative,record in declared.items():
        path=(ROOT/relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():raise ValueError('Declared source member is missing or escapes its root.')
        if path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
            raise ValueError('Declared file bytes differ: '+relative)
        if path.suffix=='.py':
            ast.parse(path.read_text(encoding='utf-8'));python_files+=1
        elif path.suffix=='.ipynb':
            notebook=read(path);notebooks+=1
            if notebook['nbformat']!=4:raise ValueError('Unsupported notebook schema.')
            for cell in notebook['cells']:
                if cell['cell_type']!='code':continue
                if cell['execution_count'] is not None or cell['outputs']:raise ValueError('Public notebook outputs are not cleared.')
                compile(cell['source'],cell['id'],'exec');code_cells+=1
        elif path.suffix=='.md':
            for value in re.findall(r'\[[^\]]*\]\(([^\s)]+)\)',path.read_text(encoding='utf-8')):
                if local_target(path,value) is not None:links+=1
    class CatalogReferences(HTMLParser):
        def handle_starttag(self,tag,attrs):
            nonlocal links
            for key,value in attrs:
                if key in {'src','href'} and local_target(ROOT/'docs/visual_catalog.html',value) is not None:links+=1
    CatalogReferences().feed((ROOT/'docs/visual_catalog.html').read_text(encoding='utf-8'))
    registry=read(ROOT/'docs/visuals/asset_registry.json')['assets']
    for record in registry:
        path=ROOT/'docs/visuals'/record['file']
        if digest(path)!=record['sha256'] or not record['alt_text_EN'] or not record['caption_EN']:
            raise ValueError('Visual content or accessible description differs.')
        if path.suffix=='.svg':
            svg=ET.parse(path).getroot()
            if svg.get('role')!='img' or svg.find('{http://www.w3.org/2000/svg}desc') is None:
                raise ValueError('SVG description is missing.')
    if '* -text' not in (ROOT/'.gitattributes').read_text():raise ValueError('Exact-byte checkout rule is missing.')
    forbidden=[]
    excluded_dirs={'.git','.venv','venv','build','dist','__pycache__','.pytest_cache','outputs'}
    for path in ROOT.rglob('*'):
        if not path.is_file():continue
        parts=path.relative_to(ROOT).parts
        if any(part in excluded_dirs or part.endswith('.egg-info') for part in parts):continue
        if path.suffix.lower() in {'.pt','.exe','.dll','.ttf','.otf'}:forbidden.append(path.relative_to(ROOT).as_posix())
        if path.suffix.lower()=='.mp4' and path.relative_to(ROOT).as_posix()!='docs/visuals/demo_preview.mp4':forbidden.append(path.relative_to(ROOT).as_posix())
    if forbidden:raise ValueError('Unexpected binary/model/input files: '+', '.join(forbidden))
    print(json.dumps({'passed':True,'declared_files_verified':len(declared),'python_files_compiled':python_files,
        'notebooks_cleared':notebooks,'code_cells_compiled':code_cells,'local_links_checked':links,
        'visual_registry_entries':len(registry),'exact_byte_checkout_rule_present':True,
        'new_inference':False,'new_GPU_benchmark':False,'scope':'CPU file/content consistency; not independent annotation or GPU restoration.'},indent=2))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,AssertionError,KeyError,SyntaxError) as error:sys.exit('Candidate check failed: '+str(error))
