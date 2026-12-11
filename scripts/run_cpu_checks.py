"""Exercise the installed base package without loading models or optional libraries."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    from vehicle_counting import counter
    from vehicle_counting.cli import environment
    from vehicle_counting.replay import ReplayBundle, replay
    import vehicle_counting
    # Prevent a source-only import from masquerading as an installation check.
    module=Path(vehicle_counting.__file__).resolve()
    if module.is_relative_to(ROOT/'src'):
        raise ValueError('Install the base wheel/package and remove source-tree PYTHONPATH before running this installation check.')
    bundle=ReplayBundle();result=replay(bundle,bundle.runs)
    if len(result)!=8 or sum(r['frames'] for r in result)!=7200:raise ValueError('Unexpected replay scope.')
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_counter.py')
    tested=unittest.TextTestRunner(verbosity=2).run(suite)
    if not tested.wasSuccessful() or tested.testsRun!=15 or tested.skipped:
        raise ValueError('The 15 archived counter regression checks did not all pass.')
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
    env.pop('PYTHONPATH',None)
    command_results=[]
    with tempfile.TemporaryDirectory(prefix='vehicle-counting-cpu-') as work:
        def command(arguments,expected=0):
            output=subprocess.run([sys.executable,'-m','vehicle_counting',*map(str,arguments)],capture_output=True,
                text=True,encoding='utf-8',errors='replace',cwd=work,env=env,timeout=60)
            if output.returncode!=expected:raise ValueError('CLI route failed: '+str(arguments)+' '+output.stderr[-1000:])
            command_results.append({'arguments':list(map(str,arguments)),'return_code':output.returncode})
            return output
        for route in ['replay','render','research-run','research-tool','check-environment']:command([route,'--help'])
        listed=json.loads(command(['research-run','--runtime-root',ROOT/'research/frozen_runtime','--list']).stdout)
        if len(listed['runs'])!=27 or listed['new_inference']:raise ValueError('Frozen condition list differs.')
        command(['replay','--clip','TEST02','--task','segment'],2)
    report={'passed':True,'python':sys.version.split()[0],'platform':sys.platform,'installed_base_package':True,
        'imported_from_source_tree':False,'counter_sha256':hashlib.sha256(Path(counter.__file__).read_bytes()).hexdigest(),
        'replay_conditions':8,'replay_frames':7200,'all_saved_events_and_counts_match':True,
        'counter_regression_tests':tested.testsRun,'regression_skips':0,'frozen_conditions_listed':27,
        'five_CLI_help_routes_passed':True,'absent_condition_rejected':True,
        'environment':environment(),'new_inference':False,'new_GPU_benchmark':False,
        'commands':command_results,'scope':'CPU consistency check of the installed base package; no render, model, GPU or independent annotation claim.'}
    if args.output:
        target=args.output.expanduser().resolve();target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
