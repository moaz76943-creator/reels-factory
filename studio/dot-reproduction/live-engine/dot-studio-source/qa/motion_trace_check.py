"""Diagnose layer ordering from a read-only Chromium motion trace.
Layout hit testing isn't pixel compositing. Never use to approve a video.
"""
from __future__ import annotations
import argparse
import gzip
import json
import math
from pathlib import Path


def load_trace(path: Path) -> list[dict]:
    rows = []
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for i, line in enumerate(stream):
            if i >= 1200 or len(line) > 500_000:
                raise ValueError('Trace exceeds bounds')
            row = json.loads(line)
            if row.get('frame') != i or not math.isclose(row.get('time_s', -1), i/30, abs_tol=0.000001):
                raise ValueError('Invalid frame clock')
            if not isinstance(row.get('actual_dom_layers'), dict) or not isinstance(row.get('layout_hit_stack'), list):
                raise ValueError('Incomplete trace')
            rows.append(row)
    if not rows:
        raise ValueError('Empty trace')
    return rows


def diagnose(row: dict, expected: str, candidates: set[str], x: int = 540, y: int = 960) -> dict:
    if expected not in candidates or len(candidates) < 2:
        raise ValueError('Expected layer and two or more candidate ids required')
    sample = next((p for p in row['layout_hit_stack'] if p.get('x') == x and p.get('y') == y), None)
    if sample is None:
        raise ValueError('Requested sample not present')
    hits = [layer for layer in sample['ordered_ids'] if layer in candidates]
    layers = row['actual_dom_layers']
    if not candidates <= layers.keys():
        raise ValueError('Candidate layer missing')
    return {
        'frame': row['frame'],
        'sample': [x,y],
        'expected': expected,
        'top_candidate': hits[0] if hits else None,
        'candidate_order': hits,
        'computed_z_index': {layer: layers[layer]['computed']['zIndex'] for layer in sorted(candidates)},
        'layout_expected_on_top': bool(hits and hits[0] == expected),
        'scope': 'Layout diagnostic only; pixel endpoint QA and creative review are mandatory.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    parser.add_argument('--frame',type=int,required=True)
    parser.add_argument('--expected',required=True)
    parser.add_argument('--candidates',nargs='+',required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    rows=load_trace(args.trace)
    if not 0 <= args.frame < len(rows):
        raise ValueError('Frame outside trace')
    result=diagnose(rows[args.frame],args.expected,set(args.candidates))
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    # Nonzero means a mismatch, not a publication gate.
    return 0 if result['layout_expected_on_top'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
