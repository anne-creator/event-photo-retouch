# Running the workflow

Resolve the installed skill directory, usually `${CODEX_HOME:-$HOME/.codex}/skills/event-photo-retouch`. Run its `run.sh`. The installer supports macOS, Linux and WSL with curl. It reuses Python 3.11 through 3.14, or provisions a private Python 3.11 when needed. Native Windows is not covered.

## Diagnose, classify, adjust and verify

Use a warm-neutral event look with the warmth and brightness of the shared worktable photograph (Figure 1) and the readable faces, dimensional dark tones and subject separation of the Valley101 stage photograph (Figure 2). Keep this calibration available across batches. Figure 1 is `Teams building at a shared worktable` (`photo-92b35d538239321e`), and Figure 2 is `Valley101舞台交流` (`photo-3565ca1f1bdc3e7d`). If the photos are available, inspect them together with the numeric anchors below. Do not copy their lighting colors onto unrelated venues.

1. **Diagnose.** Inspect the original at fit view and 100%. Select representative face or subject midtones, textured room shadows, a genuinely neutral wall or fabric, and a bright emitter or screen if present. Sample the same regions before and after. Keep specular highlights, saturated walls, and skin out of neutral-balance samples. Check where the original actually contains texture.
2. **Classify.** Record exposure and color separately. Exposure classes are globally dim, subject dim with an otherwise usable room, already well exposed, or unusually uneven/mixed contrast. Color classes are usable, too cool, too warm, or mixed. Combine labels when needed. Check projector or emitter protection separately.
3. **Adjust.** Globally dim images get a restrained whole-frame shadow/midtone lift, with extra feathered subject lift only if needed. Subject-dim images get a local lift. Already bright images keep room exposure and high values unless measurements or visible defects justify a change. Correct color separately. Back off cool transfer or warm neutral midtones slightly if the result looks blue or gray. Keep natural skin variation, white objects and venue-specific colored lighting. Use [brightness scale](#brightness-scale) to bound changes from the original.
4. **Verify.** Compare the original and exported result at the same scale, then inspect at 100%. Record each representative patch's result and whether it falls within the relevant calibration band. Check visually for believable brightness, shadow separation, readable text, correct skin tone, no new clipping in the lossless lighting render, and no obvious corrective halo. If a region remains outside its band, document whether matching it would damage noise, highlights or the venue's lighting. Compare bright and dark outputs side by side on the same display. Keep the well-exposed input's usable tonal structure and visibly improve the dark input.

### Reference tone ranges

Use regional **median display luma on 0–255 sRGB**, unless the metric is a percentage of **linear** luminance. These are soft review bands for comparable patches under similar light. Different skin tones, a shadowed face, or different material reflectance can legitimately fall outside a band. Use them to catch a flat or excessively cool finish while preserving the different scenes.

| Region | Observed anchors | Review band and use |
| --- | --- | --- |
| Room-lit faces | Figure 1 cheek samples approximately 80, 91, 112 and 139 | Around 75–145 for comparable room-lit face midtones. Check shadow detail and relationship to the original instead of forcing a person's skin into the range. |
| Directed-stage lit faces | Figure 2 cheek samples approximately 170, 171 and 203 | Around 160–210 for comparably lit cheeks. Preserve contrast with the background and keep bright skin detail. |
| Neutral room surfaces | Figure 1 gray carpet about 162; light walls about 179 and 230 | Roughly 145–180 for comparable well-lit middle-gray surfaces and 170–235 for a light wall. Use the scene's surfaces at their actual reflectance. |
| Readable dark textures | Figure 2 navy fabric about 32 and dark backdrop about 47; Figure 1 also has deliberately deep blacks | Around 28–60 for comparable dark regions meant to retain texture. Deep blacks can remain below the band. |
| Neutral color | Figure 1 neutral samples have median R minus B of −9, +4 and +16, with G near the R/B midpoint | Aim near neutral to gently warm. As a review check, R minus B roughly −10 to +16 and green bias roughly ±5 codes on known neutral midtones or lit neutrals. Skip this check where the illumination is intentionally colored. |

For an already well-exposed test image, room neutral and already-bright subject checks near the baseline support stability. Around 5% linear-luminance change is a review trigger for those regions, not a required minimum or hard rejection. For a dim image with no selected match frame, verify measurable improvement in the problem patches. When the goal is to match shots from the same indoor lighting setup, use the selected brighter frame as the actual exposure and white-balance target. For either image, reported percentages come from the source and final export on the same oriented coordinates.

### Match an indoor series to a selected frame

When the user asks to match a dim indoor frame to an adequately exposed frame from the same event and lighting setup, keep the selected match frame as the fixed target. The general reference tone ranges above still help protect skin and texture, but the user's chosen frame sets the actual exposure and white-balance goals for the revised frame. Dark and bright shots from different lighting setups still use scene-specific judgment.

- Sample the full frame and at least two comparable diffuse neutral patches, preferably the same materials under comparable light. Choose their coordinates independently in each image. Avoid screens, lamp cores, reflections, clipped whites, skin and intentionally blue walls when taking white-balance measurements. A ceiling tile, neutral wall, or gray furniture may work after visual inspection.
- As a starting QA tolerance for similar compositions, match whole-frame median display luma within 3 codes on the 0–255 scale and comparable diffuse neutral patches within 6 codes when they share reflectance and light. Aim for R minus B within 4 codes and green bias within 3 codes on comparable neutral samples. These are checks on the visible white balance, with no estimated Kelvin value. Use separately named skin, dark texture, lamp and screen regions for visual and clipping checks.
- Adjust brightness and warmth separately from the camera original, using the smooth illumination field and source-relative brightness scale. Observe warm-neutral surfaces and naturally lit skin at fit view and 100%. Use local protection for screens and lamps. With mixed compositions, compare representative room and subject areas in addition to the whole-frame median. Explain remaining gaps rather than changing the definition of matching or clipping highlights to reach a number.
- Compare the final export to the fixed frame with `run.sh measure --target ... --target-regions ...`. Re-evaluate the brightest and darkest areas after adjusting the midtones. Report achieved gaps with any exceptions. Only mark the match complete when the visual pair and the measured comparable points agree.

### Measure repeatable patches

```bash
/path/to/skill/run.sh measure --source /photos/original.jpg \
  --after /work/final.jpg --regions /work/regions.json > /work/tone.json
```

The regions file maps labels to normalized oriented coordinates, for example `{"subject_cheek":[0.39,0.44,0.43,0.48],"screen":[0.20,0.40,0.34,0.48]}`. Choose the coordinates after inspecting this photo. The command reports display-luma percentiles, mean linear luminance, channel medians, R/B balance, green bias, and clipped-pixel fractions per region. Omit `--after` to inspect only the source.

To compare the final image with a separate photograph, add `--target /work/match-frame.jpg --target-regions /work/match-regions.json`. The two regions files must have the same names and can use different coordinates and image sizes. `target_gaps` reports candidate minus target in display-code values for luma and the two neutral-balance metrics. With no `--after`, the candidate is the `--source` image.

## Illumination reference

Use the host's built-in image editor when available. Inspect the original first. Adapt this prompt to the actual light problem:

> Edit this exact documentary photograph as an illumination reference. Balance the people and environment through local exposure, contrast and color. Reduce [specific glare, halo or projected spill] while retaining plausible light direction and luminous lamp cores. Preserve the complete frame and perspective. Keep every person, identity, facial feature, expression, hair strand, hand, garment, readable text, logo and object. Do not reshape, replace faces, beautify, add details, crop, straighten or change geometry. The result is a lighting reference; no generated texture will be delivered.

Keep the original and reference in separate files. Matching aspect ratio is required. Check that the reference's light is useful even if some generated details drift. Grossly shifted people or geometry make a reference unsuitable. Model/version/seed controls depend on the host; do not claim controls or usage numbers the tool does not expose.

## Lighting commands

```bash
/path/to/skill/run.sh light \
  --source /photos/original.png \
  --reference /work/lighting-reference.png \
  --output-stem /work/v2/light \
  --config /work/scene.json
```

`--config` is optional. Source, reference and output must be distinct. Outputs are `.png`, `.jpg`, `.field.npz` and a JSON receipt. A matching source, reference, config, implementation and model hash resumes only if both exports still match their saved hashes. Changed inputs require a new output stem. Receipts record effective face protection regions and clipped source pixels in them.

Example scene config, with normalized `[left, top, right, bottom]` coordinates:

```json
{
  "strength": 1.0,
  "emitter_regions": [[0.30, 0.00, 0.47, 0.17]],
  "regions": [{"xyxy": [0.00, 0.35, 1.00, 1.00], "strength": 0.85, "feather": 0.06}]
}
```

Mark actual lamps/screens after viewing each photo. An emitter rectangle increases white protection only for its brightest pixels. It is not a global exclusion region. Reduce regional strength for a screen that turns muddy or faces that become flat. Keep the medium-scale layer away from identity regions. Explicit `identity_regions` can supply face rectangles when automatic detection misses a face. Set `auto_identity: false` only when those regions have been manually reviewed or the image has no people.

V2 defaults use full transfer strength, a broader gain range, less blanket white protection and an optional medium lighting layer. They are starting points. Judge final image quality rather than choosing the darkest ceiling or the strongest numerical change. Source coordinates are never warped, but lighting can still change the apparent contrast of facial features.

Batch manifest:

```json
{"jobs": [{"id": "01", "source": "/photos/original.png", "reference": "/work/reference.png", "output_stem": "/work/01/light", "config": {}}]}
```

Run `run.sh light --jobs /work/jobs.json`. A batch receipt is saved next to the manifest. Detailed processing is local after reference creation. The model reference is filtered in linear light; only gain fields, never reference texture, are applied to original-resolution source pixels.

When a reference feels clear and another feels warm, evaluate those qualities separately. Use face-to-background separation and readable room shadows to guide brightness and contrast. Use skin and known neutral surfaces to guide white balance. For an indoor source that already looks cool, prefer a neutral or slightly warm treatment in skin and midtones while retaining the color of the venue's dark walls.

### Brightness scale

Use `brightness_scale` when the original or an early preview leaves people too dark. Start with the original at fit view and at 100%, then compare face and clothing detail separately from the room, screens and lamps. Omit the control if the existing exposure works. For a globally dark image, start with a small global lift and compare room shadows, furniture and people against the original at the same scale. For dark people in an otherwise well-exposed room, use the feathered regional lift. Preserve shadow texture that is present in the original and avoid lifting black without detail into visible noise.

```json
{
  "brightness_scale": {
    "min_ev": -0.12,
    "max_ev": 0.55,
    "lift_ev": 0.10,
    "regions": [
      {"xyxy": [0.28, 0.38, 0.84, 0.78], "lift_ev": 0.42, "feather": 0.08}
    ]
  }
}
```

The scale bounds the combined model-guided and manual change in linear luminance relative to the original, in EV, before highlight roll-off and sRGB encoding. `min_ev` can be zero to prevent the light field from darkening the original. `max_ev` caps the requested gain. Global `lift_ev` defaults to zero. A regional lift replaces the global lift toward the center and feathers to it at the edges. Bright source pixels receive less lift. The existing highlight curve and clipping protection still apply, so pixel changes in the final export can be smaller. This is separate from reference transfer `strength`. The effective scale is saved in the lighting receipt.

For a request such as 8% brighter, use `"lift_percent": 8` in place of `"lift_ev"` at the whole-image or regional level. Each setting accepts one unit. The percentage is a multiplier on linear light before the cap, highlight roll-off and encoding. 8% equals about +0.111 EV. To revise an existing edit, keep using the camera original and validated illumination reference. To request another 8% on top of a prior lift, multiply its factor by 1.08 before converting to the new lift. Review the EV cap and measure the final export against the previous export in the affected regions. Feathering and highlight protection can reduce the observed increase.

## Projected stripes and identity

Past failures showed two distinct problems: whole-image generative edits replaced faces, while a very smooth light field left narrow projected letters intact. Global white protection also preserved some unwanted bright stripes. These failures motivate separate emitter protection, face protection and localized source-light repair.

For a localized stripe, prepare an original-size grayscale mask from the source, white only over the unwanted illumination and black elsewhere. Review its face boundaries. Add:

```json
{"artifact_mask": "/work/stripe-mask.png", "artifact_strength": 0.7, "artifact_radius": 9}
```

This opt-in path interpolates a smoothed log-illumination base from neighboring source pixels and applies the resulting bounded gain. It does not paste model pixels or warp geometry. It can nevertheless flatten shading or exaggerate noise, especially across an eye, glasses or a clothing edge. Inspect those regions at source scale. Do not use this on a broad face-shaped area to simulate face reconstruction. Broad masks over half the image are rejected; that is a guard, not a quality criterion.

Clipped channels contain no recoverable original texture. A white projected stripe crossing an eye may remain partly visible after conservative repair. Report that result as limited, not as a recovered identity. Adding identity references to a generative editor did not reliably solve this failure. Do not replace an original face with a plausible new face. Preserve signage content that belongs to the scene; mask spill on people rather than deleting the event's projection.

## Natural multi-face finish

Use lighting PNGs as inputs, with plain filename stems:

```json
{"jobs": [{"source": "/work/01/light.png", "stem": "01-final"}]}
```

```bash
/path/to/skill/run.sh beauty --manifest /work/beauty.json \
  --output /work/final-v2 --strength 0.3
```

Each result includes PNG/JPEG, a skin-mask PNG and a receipt. The independently implemented CPU backend runs the attributed face detector, skin segmenter and retouch blend-layer model. A soft oval intersects the skin mask, then excludes eyes/glasses, nose and mouth. The finishing delta suppresses slow color changes and is bounded to 10 code values per channel. This is intentionally subtle. Smaller/low-confidence faces are skipped, rather than upscaled to invent features.

The exact protected-pixel checks compare the final PNG against the lighting PNG, not against the pre-lighting original. Verify source dimensions/hash, PNG decoding, mask boundaries and close-up faces. JPEG recompression changes other pixels and is a convenience export, not the preservation proof.

## Format and failure handling

The current processing path supports 8-bit SDR. EXIF orientation is applied before dimensions are measured; ICC-tagged input is converted to sRGB. Untagged RGB is interpreted as sRGB and recorded. HEIC with high bit depth, HDR transfer characteristics or unsupported wide-gamut NCLX is rejected for explicit development instead of silently dropping range. A JPEG with a visible “RAW” badge is still a JPEG.

Never overwrite originals or earlier approved renders. Broken/mismatched cached outputs fail instead of being trusted. Failed artifact masks, aspect-ratio changes, missing weights or failed model checks require correction. Image quality problems remain visual-review failures even when software checks pass.

## Resource use

Local ONNX inference uses CPU, with no LLM tokens by itself. Agent operation, visual review and image-model calls can consume account allowance. Model downloads total about 265 MB, cached once and SHA-256 checked. Reuse the accepted reference and lighting render when changing only beauty strength. Keep full local receipts, summarize normal results, and inspect exceptions. Do not reduce model quality, input resolution or the final visual checks to save tokens. A short new production chat can carry this skill and source files without the entire development history.
