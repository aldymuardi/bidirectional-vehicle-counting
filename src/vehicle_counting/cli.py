"""Public command-line routes, with lazy optional imports and no automatic inference."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys

from . import __version__


def parser():
    result = argparse.ArgumentParser(description='Bidirectional vehicle counting: verified replay, offline UI, and frozen research utilities.')
    result.add_argument('--version', action='version', version=__version__)
    commands = result.add_subparsers(dest='command', required=True)
    replay = commands.add_parser('replay', help='Verify saved tracks against archived counts and events; no model inference.')
    replay.add_argument('--bundle', type=Path)
    replay.add_argument('--clip', choices=['TEST01', 'TEST02', 'TEST03'], default='TEST01')
    replay.add_argument('--task', choices=['detect', 'segment'], default='detect')
    replay.add_argument('--tracker', choices=['bytetrack', 'botsort'], default='bytetrack')
    replay.add_argument('--all', action='store_true', help='Verify all eight included R1 conditions.')
    replay.add_argument('--run-id')
    render = commands.add_parser('render', help='Render a saved, verified condition; optional dependencies required.')
    render.add_argument('--bundle', type=Path)
    render.add_argument('--clip', choices=['TEST01', 'TEST02', 'TEST03'], default='TEST01')
    render.add_argument('--task', choices=['detect', 'segment'], default='detect')
    render.add_argument('--tracker', choices=['bytetrack', 'botsort'], default='bytetrack')
    render.add_argument('--compare', action='store_true', help='Matched detection/segmentation ByteTrack pair; TEST01/TEST03 only.')
    render.add_argument('--source', type=Path, required=True)
    render.add_argument('--mask-log', type=Path)
    render.add_argument('--output', type=Path, required=True)
    render.add_argument('--frame', type=int, help='Render one zero-based source frame to PNG/JPEG.')
    render.add_argument('--start-frame', type=int, default=0)
    render.add_argument('--end-frame', type=int)
    render.add_argument('--ffmpeg', type=Path)
    render.add_argument('--font-regular', type=Path)
    render.add_argument('--font-bold', type=Path)
    research = commands.add_parser('research-run', help='Inspect or execute one frozen condition; strict historical environment still applies.')
    research.add_argument('--runtime-root', type=Path, required=True)
    research.add_argument('--list', action='store_true')
    research.add_argument('--run-id')
    research.add_argument('--output', type=Path)
    research.add_argument('--check-only', action='store_true', help='Check source/assets without executing a model or validating GPU restoration.')
    research.add_argument('--python', type=Path, help='Python executable in the separately restored frozen environment.')
    support = commands.add_parser('research-tool', help='Use analytical utilities on an explicit historical evidence working copy.')
    from .support import TOOLS
    support.add_argument('--tool', choices=list(TOOLS), required=True)
    support.add_argument('--workspace-root', type=Path, required=True, help='Disposable working copy with the documented historical evidence layout.')
    support.add_argument('--check-only', action='store_true')
    support.add_argument('--ffmpeg', type=Path)
    support.add_argument('--font-regular', type=Path)
    support.add_argument('--font-bold', type=Path)
    commands.add_parser('check-environment', help='Report dependency versions and executable availability; no model loading.')
    return result


def environment():
    versions = {}
    for name in ['numpy', 'opencv-python', 'Pillow', 'matplotlib', 'torch', 'ultralytics']:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return {'python': sys.version.split()[0], 'platform': sys.platform, 'optional_packages': versions,
        'ffmpeg_on_PATH': bool(shutil.which('ffmpeg')), 'nvidia_smi_on_PATH': bool(shutil.which('nvidia-smi')),
        'GPU_execution_verified': False, 'new_inference': False}


def execute(args):
    if args.command == 'check-environment':
        return environment()
    if args.command == 'replay':
        from .replay import ReplayBundle, replay
        bundle = ReplayBundle(args.bundle)
        specs = bundle.select(args.clip, args.task, args.tracker, args.all, args.run_id)
        results = replay(bundle, specs)
        return {'runs': results, 'runs_verified': len(results), 'frames_verified': sum(r['frames'] for r in results),
            'replay_only': True, 'new_model_execution': False}
    if args.command == 'render':
        from .replay import ReplayBundle
        from .rendering.runner import render
        bundle = ReplayBundle(args.bundle)
        if args.compare:
            if args.task != 'detect' or args.tracker != 'bytetrack':
                raise ValueError('--compare uses the saved detection/segmentation ByteTrack pair; leave --task/--tracker at their defaults.')
            specs = bundle.select(args.clip, 'detect', 'bytetrack') + bundle.select(args.clip, 'segment', 'bytetrack')
        else:
            specs = bundle.select(args.clip, args.task, args.tracker)
        return render(bundle, specs, args.source, args.output, args.mask_log, args.frame,
            args.start_frame, args.end_frame, args.ffmpeg, args.font_regular, args.font_bold)
    if args.command == 'research-run':
        from .research import research_run
        return research_run(args.runtime_root, args.run_id, args.output, args.list, args.check_only, args.python)
    if args.command == 'research-tool':
        from .support import run_tool
        return run_tool(args.tool, args.workspace_root, args.check_only, args.ffmpeg, args.font_regular, args.font_bold)
    raise ValueError('Unknown command.')


def main(argv=None):
    command_parser = parser()
    args = command_parser.parse_args(argv)
    try:
        result = execute(args)
    except ModuleNotFoundError as exc:
        command_parser.exit(2, f'Optional dependency unavailable: {exc.name}. Install the rendering/analysis dependencies for the selected route.\n')
    except (ValueError, OSError, KeyError, AssertionError, subprocess.SubprocessError) as exc:
        command_parser.exit(2, f'Error: {exc}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
