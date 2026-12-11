"""Inspect or delegate one frozen research condition; never launch the full batch implicitly."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from .paths import contained_file, read_json, sha256


def research_run(runtime_root, run_id=None, output=None, list_runs=False, check_only=False, python=None):
    root = Path(runtime_root).expanduser().resolve()
    protocol = read_json(contained_file(root, 'bidirectional_protocol.json'))
    conditions = [(r, False) for r in protocol['test_run_order']] + [(r, True) for r in protocol['calibration_run_order']]
    if list_runs:
        return {'runs': [{'run_id': r['run_id'], 'validation': validation} for r, validation in conditions],
            'new_inference': False, 'mode': 'list'}
    selected = [(r, validation) for r, validation in conditions if r['run_id'] == run_id]
    if len(selected) != 1:
        raise ValueError('Choose one frozen --run-id, or use --list.')
    spec, validation = selected[0]
    checked = []
    for relative, expected in protocol['code_sha256'].items():
        if sha256(contained_file(root, relative)) != expected:
            raise ValueError(f'Frozen research source changed: {relative}')
        checked.append(relative)
    if sha256(contained_file(root, 'bidirectional_region_configs_v2.json')) != protocol['geometry_sha256']:
        raise ValueError('Frozen counting geometry changed.')
    for name, expected in protocol['tracker_yaml_sha256'].items():
        if sha256(contained_file(root, f'configs/{name}.yaml')) != expected:
            raise ValueError('Frozen tracker configuration changed.')
    for relative, expected in [(f"inputs/{spec['clip_id']}.mp4", protocol['clips'][spec['clip_id']]['sha256']),
            (f"models/{protocol['models'][spec['model_task']]['name']}", protocol['models'][spec['model_task']]['sha256'])]:
        if sha256(contained_file(root, relative)) != expected:
            raise ValueError(f'Research asset checksum mismatch: {relative}')
        checked.append(relative)
    if check_only:
        return {'run_id': run_id, 'source_and_asset_checks_passed': True, 'checked_files': checked,
            'hardware_or_environment_execution_verified': False, 'new_inference': False, 'mode': 'check-only'}
    if not output:
        raise ValueError('Actual research execution requires a new --output directory.')
    destination = Path(output).expanduser().resolve()
    if destination.exists() or destination.is_relative_to(root):
        raise ValueError('Use a new output directory outside the immutable research runtime.')
    executable = str(Path(python).expanduser().resolve()) if python else sys.executable
    command = [executable, str(root / 'run_controlled.py'), '--root', str(root), '--output', str(destination), '--run-id', run_id]
    if validation:
        command.append('--validation')
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    subprocess.run(command, check=True, env=environment, cwd=root)
    return {'run_id': run_id, 'output_directory': destination.name, 'mode': 'new-reproduction',
        'new_inference': True, 'historical_benchmark_modified': False}
