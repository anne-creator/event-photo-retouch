"""Observable preservation and failure-handling checks, with synthetic fixtures."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from lighting_field import DEFAULTS, apply_field, artifact_correction, config_valid, decode, encode, make_field, read_srgb, render
from beauty_finish import face_mask
from measure_tone import compare, match_target, measure
from onnx_backend import Face


class LightingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        y,x=np.mgrid[:160,:240]
        self.codes=np.stack([65+x//2,70+y//2,80+(x+y)//4],axis=2).astype(np.uint8)
        self.source=self.root/'original.png';Image.fromarray(self.codes).save(self.source)
        self.config=dict(DEFAULTS,auto_identity=False,medium_weight=0)

    def tearDown(self):self.tmp.cleanup()

    def test_self_reference_preserves_original_pixels(self):
        r=render(self.source,self.source,self.root/'out',self.config)
        np.testing.assert_array_equal(np.asarray(Image.open(r['png'])),self.codes)

    def test_stronger_transfer_changes_light_more_without_new_clipping(self):
        a=decode(self.codes/255);b=decode(np.minimum(self.codes.astype(float)*1.4,250)/255)
        field=make_field(a,b,self.config)
        low=apply_field(a,field,dict(self.config,strength=.3))
        high=apply_field(a,field,dict(self.config,strength=1))
        self.assertGreater(float(np.abs(high-a).mean()),float(np.abs(low-a).mean())*2)
        self.assertFalse(np.any(np.rint(encode(high)*255)==255))
        self.assertEqual(high.shape,a.shape)

    def test_emitter_protection_does_not_protect_every_white_stripe(self):
        a=np.full((160,240,3),.95,np.float32);f=np.full((160,240,3),-.8,np.float32)
        out=apply_field(a,f,dict(self.config,emitter_regions=[[0,0,.45,1]]))
        self.assertGreater(float(out[:,20:80].mean()),float(out[:,160:220].mean())+.2)

    def test_brightness_scale_caps_reference_gain_and_prevents_darkening(self):
        source = np.full((30, 40, 3), .2, np.float32)
        config = dict(self.config, soft_headroom=False,
                      brightness_scale={'min_ev': 0, 'max_ev': .4})
        darker = apply_field(source, np.full((12, 16, 3), -1, np.float32), config)
        brighter = apply_field(source, np.full((12, 16, 3), 1, np.float32), config)
        np.testing.assert_allclose(darker, source, rtol=1e-6)
        np.testing.assert_allclose(brighter, source * 2**.4, rtol=1e-6)

    def test_regional_brightness_lift_feathers_and_protects_bright_pixels(self):
        source = np.full((30, 40, 3), .2, np.float32)
        source[:, 18:21] = .88
        scale = {'min_ev': -.1, 'max_ev': .6, 'regions': [
            {'xyxy': [.2, .1, .8, .9], 'lift_ev': .5, 'feather': .12}
        ]}
        result = apply_field(source, np.zeros((12, 16, 3), np.float32),
                             dict(self.config, soft_headroom=False, brightness_scale=scale))
        np.testing.assert_allclose(result[15, 5], source[15, 5], rtol=1e-6)
        self.assertGreater(result[15, 11, 0], source[15, 11, 0])
        self.assertLess(result[15, 9, 0], result[15, 13, 0])
        np.testing.assert_allclose(result[15, 19], source[15, 19], rtol=1e-6)

    def test_percentage_lift_matches_linear_gain_and_ev_setting(self):
        source = np.full((30, 40, 3), .2, np.float32)
        field = np.zeros((12, 16, 3), np.float32)
        percent = {'min_ev': 0, 'max_ev': .5, 'lift_percent': 8}
        ev = {'min_ev': 0, 'max_ev': .5, 'lift_ev': np.log2(1.08).item()}
        configs = [dict(self.config, soft_headroom=False, brightness_scale=scale)
                   for scale in (percent, ev)]
        for config in configs:
            config_valid(config)
            np.testing.assert_allclose(apply_field(source, field, config), source * 1.08,
                                       rtol=1e-6)

    def test_regional_percent_is_bounded_and_conflicting_units_are_rejected(self):
        source = np.full((30, 40, 3), .2, np.float32)
        field = np.zeros((12, 16, 3), np.float32)
        region = {'xyxy': [.2, .1, .8, .9], 'lift_percent': 8}
        scale = {'min_ev': 0, 'max_ev': .5, 'regions': [region]}
        config = dict(self.config, soft_headroom=False, brightness_scale=scale)
        config_valid(config)
        result = apply_field(source, field, config)
        np.testing.assert_allclose(result[15, 20], source[15, 20] * 1.08, rtol=1e-6)
        np.testing.assert_allclose(result[15, 5], source[15, 5], rtol=1e-6)
        region['lift_ev'] = .1
        with self.assertRaisesRegex(ValueError, 'either'):
            config_valid(config)
        region.pop('lift_ev')
        region['lift_percent'] = 100
        with self.assertRaisesRegex(ValueError, 'max_ev'):
            config_valid(config)

    def test_invalid_brightness_range_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'min_ev'):
            config_valid(dict(self.config, brightness_scale={'min_ev': .5, 'max_ev': .1}))

    def test_tone_measurement_uses_oriented_patches_and_linear_delta(self):
        before = self.root / 'measurement-before.png'
        after = self.root / 'measurement-after.png'
        for path, level in [(before, 64), (after, 72)]:
            Image.new('RGB', (12, 8), (level, level, level)).save(path)
        regions = {'sample': [.25, .25, .75, .75]}
        a, b = measure(before, regions), measure(after, regions)
        self.assertEqual(a['regions']['sample']['box_px'], [3, 2, 9, 6])
        self.assertEqual(a['regions']['sample']['display_luma_p10_p50_p90'], [64., 64., 64.])
        self.assertEqual(a['regions']['sample']['median_green_bias'], 0.)
        self.assertEqual(compare(a, b)['sample']['median_display_luma_change'], 8.)
        self.assertGreater(compare(a, b)['sample']['linear_luma_change_pct'], 12.5)

    def test_tone_measurement_rejects_mismatched_geometry_and_invalid_bounds(self):
        before = measure(self.source, {'all': [0, 0, 1, 1]})
        with self.assertRaisesRegex(ValueError, 'same oriented size'):
            compare(before, dict(before, oriented_size=[1, 1]))
        with self.assertRaisesRegex(ValueError, 'positive area'):
            measure(self.source, {'empty': [.5, .5, .5, .5]})

    def test_target_match_supports_different_sizes_and_region_locations(self):
        candidate = self.root / 'candidate.png'
        target = self.root / 'target.png'
        Image.new('RGB', (12, 8), (106, 105, 100)).save(candidate)
        Image.new('RGB', (20, 16), (111, 110, 107)).save(target)
        current = measure(candidate, {'wall': [0, 0, .5, .5]})
        reference = measure(target, {'wall': [.5, .5, 1, 1]})
        wall = match_target(current, reference)['wall']
        self.assertLess(wall['median_display_luma_gap'], -5)
        self.assertEqual(wall['median_red_minus_blue_gap'], 2)
        self.assertEqual(wall['median_green_bias_gap'], 1)
        with self.assertRaisesRegex(ValueError, 'same named regions'):
            match_target(current, measure(target, {'table': [0, 0, 1, 1]}))

    def test_resume_checks_outputs_and_rejects_modified_exports(self):
        a=render(self.source,self.source,self.root/'cached',self.config)
        self.assertEqual(render(self.source,self.source,self.root/'cached',self.config)['status'],'resumed')
        Image.new('RGB',(240,160),'black').save(a['png'])
        with self.assertRaisesRegex(ValueError,'differs'):render(self.source,self.source,self.root/'cached',self.config)

    def test_reframed_reference_is_rejected(self):
        ref=self.root/'square.png';Image.new('RGB',(160,160)).save(ref)
        with self.assertRaisesRegex(ValueError,'aspect ratio'):render(self.source,ref,self.root/'wrong',self.config)

    def test_high_bit_depth_input_is_not_silently_downconverted(self):
        path=self.root/'16.png';Image.fromarray(np.full((16,16),40000,np.uint16)).save(path)
        with self.assertRaisesRegex(ValueError,'High-bit-depth'):read_srgb(path)

    def test_local_stripe_gain_improves_illumination_and_leaves_unmasked_pixels(self):
        base=np.full((160,240,3),.2,np.float32)
        source=base.copy();source[30:130,115:122]=.6
        m=np.zeros((160,240),np.uint8);m[29:131,114:123]=255
        path=self.root/'mask.png';Image.fromarray(m).save(path)
        out=artifact_correction(source,path,1,9)
        self.assertLess(float(np.abs(out[40:120,116:121]-base[40:120,116:121]).mean()),.1)
        np.testing.assert_array_equal(out[:,:90],source[:,:90])
        Image.new('L',(240,160),255).save(path)
        with self.assertRaisesRegex(ValueError,'too broad'):artifact_correction(source,path,1,9)

    def test_skin_finish_excludes_landmarks_and_background(self):
        face=Face([50,20,150,140],.99,[[80,65],[120,65],[100,90],[85,115],[115,115]])
        mask,protected=face_mask((160,240),face,np.ones((160,240),np.float32))
        self.assertGreater(float(mask.max()),.9)
        self.assertTrue(np.all(mask[protected>0]==0))
        self.assertTrue(np.all(mask[:,200:]==0))
        for x,y in face.landmarks:self.assertEqual(float(mask[int(y),int(x)]),0)


if __name__=='__main__':unittest.main()
