"""Render verified observations to a still image or an explicitly requested video."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ..paths import new_output, resolve_ffmpeg, sha256
from ..replay import ReplayBundle, replay_condition
from .fonts import configure_fonts
from . import light_ui as ui


def render(bundle, specs, source, output, mask_log=None, frame=None, start_frame=0, end_frame=None,
           ffmpeg=None, regular_font=None, bold_font=None):
    bundle.verify()
    for spec in specs:
        replay_condition(bundle, spec)
    if len(specs) not in {1, 2} or len({s['clip_id'] for s in specs}) != 1:
        raise ValueError("Render one condition or a matched detection/segmentation pair from the same clip.")
    configure_fonts(regular_font, bold_font)
    cv2.setNumThreads(2)
    runs = [ui.Run(bundle, spec, source, mask_log if spec['model_task'] == 'segment' else None) for spec in specs]
    count = specs[0]['expected_frames']
    first = frame if frame is not None else start_frame
    last = frame if frame is not None else (count - 1 if end_frame is None else end_frame)
    if not 0 <= first <= last < count:
        raise ValueError("Requested frame range is outside the archived source clip.")
    output = new_output(output)
    sidecar = output.with_suffix(output.suffix + '.json')
    if sidecar.exists():
        raise FileExistsError("The output sidecar already exists; choose a new output name.")
    image_mode = frame is not None
    if image_mode and output.suffix.lower() not in {'.png', '.jpg', '.jpeg'}:
        raise ValueError("A --frame preview must use a PNG or JPEG output path.")
    if not image_mode and output.suffix.lower() != '.mp4':
        raise ValueError("Video output must use an MP4 path.")
    executable = None if image_mode else resolve_ffmpeg(ffmpeg)
    capture = cv2.VideoCapture(str(runs[0].source))
    if not capture.isOpened():
        raise ValueError("The source video could not be opened.")
    process = log = None
    comparison = len(runs) == 2
    base = ui.compare_base(runs[0].clip) if comparison else ui.base_header(runs[0].clip, runs[0].mode)
    if not comparison:
        ui.card(ImageDraw.Draw(base), (26, 192, 1454, 999))
        base = cv2.cvtColor(np.asarray(base), cv2.COLOR_RGB2BGR)
    side = None if comparison else ui.sidebar_template()
    states = []
    complete = False
    try:
        if int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) != count or capture.get(cv2.CAP_PROP_FPS) != 30:
            raise ValueError("Source frame count or FPS differs from the frozen input.")
        if not image_mode:
            command = [str(executable), '-hide_banner', '-loglevel', 'error', '-n', '-f', 'rawvideo',
                '-pix_fmt', 'bgr24', '-s', f'{ui.W}x{ui.H}', '-r', '30', '-i', 'pipe:0', '-an',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-threads', '3',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-map_metadata', '-1', str(output)]
            log = output.with_suffix('.encode.log').open('wb')
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
        for index in range(last + 1):
            ok, raw = capture.read()
            if not ok:
                raise ValueError("The source video ended before the requested frame.")
            if raw.shape[:2] != (runs[0].spec['height'], runs[0].spec['width']):
                raise ValueError("Source frame dimensions differ from the counting geometry.")
            for run in runs:
                run.advance(index)
            if index < first:
                continue
            canvas = base.copy()
            if comparison:
                for left, run in zip([28, 972], runs):
                    view, _ = ui.annotated_image(raw, run, index, 920, 518)
                    canvas[316:834, left:left+920] = view
                    panel = Image.new('RGB', (870, 65), 'white')
                    draw = ImageDraw.Draw(panel)
                    for x, value, color in [(0, run.counts['IN'], ui.IN), (288, run.counts['OUT'], ui.OUT_COLOR),
                                           (588, sum(run.counts.values()), ui.INK)]:
                        ui.text(draw, (x, 0), value, 44, color, True)
                    canvas[894:959, left+22:left+892] = cv2.cvtColor(np.asarray(panel), cv2.COLOR_RGB2BGR)
                ui.timeline(canvas, index, 30, 1860, 1016)
            else:
                view, _ = ui.annotated_image(raw, runs[0], index, 1424, 801)
                canvas[194:995, 28:1452] = view
                canvas[194:1001, 1476:1892] = ui.sidebar(runs[0], index, side)
                ui.timeline(canvas, index, 30, 1420, 1016)
            states.append({'source_frame': index, 'runs': {r.id: r.state_rows[-1] for r in runs}})
            if image_mode:
                if not cv2.imwrite(str(output), canvas):
                    raise OSError("The preview image could not be saved.")
            else:
                process.stdin.write(canvas.tobytes())
        if process:
            process.stdin.close()
            if process.wait(timeout=120) != 0:
                raise RuntimeError("FFmpeg encoding failed; inspect the output encoding log.")
        for run in runs:
            expected = Counter(e['direction'] for e in run.events if e['frame_after'] <= last)
            if run.counts != {d: expected[d] for d in ['IN', 'OUT']}:
                raise ValueError("Displayed end counts differ from the saved event prefix.")
        complete = True
    finally:
        capture.release()
        if process and process.poll() is None:
            if not process.stdin.closed:
                process.stdin.close()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=10)
        if log:
            log.close()
    record = {'status': 'completed' if complete else 'failed', 'output': output.name,
        'source_frame_range_inclusive': [first, last], 'frames_rendered': len(states),
        'playback_fps': 30, 'new_inference': False, 'benchmark_measurement': False,
        'counts_include_source_prefix': True, 'language': 'English',
        'run_ids': [r.id for r in runs], 'counts_at_end': {r.id: r.counts for r in runs},
        'source_hashes': {r.id: r.sources for r in runs}, 'output_sha256': sha256(output), 'states': states}
    sidecar.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {k: v for k, v in record.items() if k not in {'states', 'source_hashes'}}
