"""Configure historical research utilities against an explicit working-copy root."""
from __future__ import annotations

import importlib
from pathlib import Path

TOOLS = {
    'analyze': ('analyze_cov06_results', 'COV06_Analysis'),
    'verify-analysis': ('verify_cov06_analysis', 'COV06_Analysis'),
    'plot-analysis': ('present_cov06_analysis', 'COV06_Analysis'),
    'audit-ui': ('audit_cov07_ui', 'COV07_Light_UI_V1'),
    'package-ui': ('package_cov07_ui', 'COV07_Light_UI_V1'),
    'prepare-mask-review': ('prepare_cov08_mask_review', 'COV08_Decision_V1'),
    'summarize-segmentation': ('decide_cov08_segmentation_role', 'COV08_Decision_V1'),
}


def run_tool(name, workspace, check_only=False, ffmpeg=None, regular_font=None, bold_font=None):
    if name not in TOOLS:
        raise ValueError('Unknown historical research utility.')
    root = Path(workspace).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError('The research working-copy root does not exist.')
    here = root / 'outputs/Odev3_Bidirectional'
    required = here / 'COV04_GPU_Validation/verified_core/bidirectional_protocol.json'
    if not required.is_file():
        raise FileNotFoundError('This utility needs the complete historical evidence working-copy layout, not the compact replay bundle.')
    module_name, output_name = TOOLS[name]
    description = {'tool': name, 'mode': 'historical-working-copy', 'output_relative': 'outputs/Odev3_Bidirectional/' + output_name,
        'new_inference': False, 'checked_layout_only': check_only,
        'requirements': 'Complete archived analysis inputs; optional rendering/analysis dependencies; original pixel-audit font when auditing old encoded UI.'}
    if check_only:
        return description
    if name in {'audit-ui', 'package-ui', 'prepare-mask-review'}:
        from .rendering.fonts import configure_fonts
        configure_fonts(regular_font, bold_font)
    module = importlib.import_module('vehicle_counting.research_tools.' + module_name)
    module.HERE = here
    module.ROOT = root
    module.PROJECT = root
    module.CORE = here / 'COV04_GPU_Validation/verified_core'
    module.DATA = here / 'COV05_Audit/downloaded_results'
    module.COV05 = here / 'COV05_Audit'
    module.REF = here / 'BIDIR_REFERENCE_V1/frozen_count_reference_v1'
    module.OUT = here / output_name
    module.FIG = module.OUT / 'figures'
    if name == 'package-ui':
        from .paths import resolve_ffmpeg
        module.FFMPEG = resolve_ffmpeg(ffmpeg)
    module.main()
    return description
