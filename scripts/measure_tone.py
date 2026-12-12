#!/usr/bin/env python3
"""Measure the same oriented photo regions before and after retouching."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from lighting_field import LUMA_WEIGHTS, decode, read_srgb


def region_boxes(rectangles, width, height):
    if not isinstance(rectangles, dict) or not rectangles:
        raise ValueError('Regions must be a nonempty object mapping names to normalized xyxy bounds')
    for name, rect in rectangles.items():
        if (not isinstance(rect, list) or len(rect) != 4 or
                not all(type(value) in (int, float) and math.isfinite(value) for value in rect) or
                not (0 <= rect[0] < rect[2] <= 1 and 0 <= rect[1] < rect[3] <= 1)):
            raise ValueError(f'{name}: use normalized xyxy bounds with positive area')
        left, top, right, bottom = rect
        yield name, (math.floor(left * width), math.floor(top * height),
                     math.ceil(right * width), math.ceil(bottom * height))


def measure(path, rectangles):
    image, profile = read_srgb(path)
    height, width = image.shape[:2]
    regions = {}
    for name, (left, top, right, bottom) in region_boxes(rectangles, width, height):
        rgb = image[top:bottom, left:right]
        display = rgb @ LUMA_WEIGHTS * 255
        linear = decode(rgb) @ LUMA_WEIGHTS
        rgb_medians = np.median(rgb.reshape(-1, 3), axis=0) * 255
        low, median, high = np.percentile(display, [10, 50, 90])
        regions[name] = {
            'box_px': [left, top, right, bottom],
            'display_luma_p10_p50_p90': [round(float(value), 2) for value in (low, median, high)],
            'mean_linear_luma': round(float(linear.mean()), 8),
            'median_rgb': [round(float(value), 2) for value in rgb_medians],
            'median_red_minus_blue': round(float(rgb_medians[0] - rgb_medians[2]), 2),
            'median_green_bias': round(float(rgb_medians[1] - (rgb_medians[0] + rgb_medians[2]) / 2), 2),
            'any_channel_clipping_pct': round(float(np.any(rgb >= 1, axis=2).mean()) * 100, 3),
        }
    return {'file': str(path), 'oriented_size': [width, height], 'source_profile': profile,
            'regions': regions}


def compare(before, after):
    if before['oriented_size'] != after['oriented_size']:
        raise ValueError('Before and after must have the same oriented size')
    deltas = {}
    for name, old in before['regions'].items():
        new = after['regions'][name]
        baseline = old['mean_linear_luma']
        deltas[name] = {
            'linear_luma_change_pct': round(100 * (new['mean_linear_luma'] / baseline - 1), 2)
            if baseline else None,
            'median_display_luma_change': round(new['display_luma_p10_p50_p90'][1] -
                                                old['display_luma_p10_p50_p90'][1], 2),
            'median_red_minus_blue_change': round(new['median_red_minus_blue'] -
                                                  old['median_red_minus_blue'], 2),
        }
    return deltas


def match_target(candidate, target):
    if candidate['regions'].keys() != target['regions'].keys():
        raise ValueError('Candidate and target must use the same named regions')
    gaps = {}
    for name, current in candidate['regions'].items():
        reference = target['regions'][name]
        gaps[name] = {
            'median_display_luma_gap': round(current['display_luma_p10_p50_p90'][1] -
                                             reference['display_luma_p10_p50_p90'][1], 2),
            'median_red_minus_blue_gap': round(current['median_red_minus_blue'] -
                                               reference['median_red_minus_blue'], 2),
            'median_green_bias_gap': round(current['median_green_bias'] -
                                           reference['median_green_bias'], 2),
        }
    return gaps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--regions', type=Path, required=True)
    parser.add_argument('--after', type=Path)
    parser.add_argument('--target', type=Path)
    parser.add_argument('--target-regions', type=Path)
    args = parser.parse_args()
    if (args.target is None) != (args.target_regions is None):
        parser.error('--target and --target-regions must be supplied together')
    rectangles = json.loads(args.regions.read_text())
    before = measure(args.source, rectangles)
    result = {'source': before}
    if args.after:
        after = measure(args.after, rectangles)
        result.update(after=after, deltas=compare(before, after))
    if args.target:
        target_rectangles = json.loads(args.target_regions.read_text())
        target = measure(args.target, target_rectangles)
        result.update(target=target, target_gaps=match_target(result.get('after', before), target))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
