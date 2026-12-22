# Restoring color from incomplete images

**Individual project · Multimedia Engineering · October 15 – November 16, 2025**

**Does an extra brightness image still help after strong color denoising?** On the [bundled reference image](docs/assets/results/reference.png), adding aligned intensity after VNG and color NLM improved mean PSNR from **30.71 to 34.79 dB** over five noise draws. The [paired comparison](#paired-comparison) holds the color pipeline fixed.

### Original coursework comparison · 2025

<table>
<tr><th align="center">Bayer only</th><th align="center">Bayer + intensity</th></tr>
<tr><td align="center"><img width="380" alt="Bayer only" src="docs/assets/results/bayer.png"></td><td align="center"><img width="380" alt="Bayer + intensity" src="docs/assets/results/fusion.png"></td></tr>
<tr><td align="center">21.73 dB</td><td align="center"><strong>27.50 dB</strong> · +5.77 dB</td></tr>
</table>


Look at the sky above the ridgeline and the reflection below it. The fused image has fewer colored speckles. Both paths use the same noisy Bayer frame. Only the second receives a cleaner brightness measurement, and the filtering order also changes. The 5.77 dB gap measures both changes together.

**My contribution** — I built the sensor simulation, chose the comparison methods, designed the brightness fusion and coefficient recovery experiments, and evaluated the outputs. OpenCV supplies the interpolation, denoising and transform primitives.

[System design](#system-design) · [Color sampling](#color-sampling) · [Noise removal](#noise-removal) · [Intensity fusion](#intensity-fusion) · [JPEG transforms](#jpeg-transforms) · [Coefficient recovery](#coefficient-recovery) · [Run locally](#run-locally)

---

## System design

I used one RGB photograph to ask two independent questions. What happens when a sensor records only one color per pixel? What happens when a transmission error changes a compressed coefficient? Feeding the original photograph into both branches keeps sensor errors out of the compression experiment.

```mermaid
flowchart TD
 A["Source photograph"] --> B["Decode and crop to even dimensions"]
 B --> C["Simulate a Bayer sensor"]
 B --> D["Convert to grayscale"]
 C --> E["Reconstruct color and reduce noise"]
 D --> F["Transform and quantize blocks"]
 F --> G["Damage and recover coefficients"]
 E --> H["Compare with matching reference"]
 G --> H
 H --> I["Metrics and comparison images"]
 class B,C,D,E,F,G,H work
 class A,I data
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

Teal marks the processing steps I assembled. Blue marks data or observations. Gold highlights the alternative under test. The diagrams describe the Python CLI. Numerical results come from the original single-image coursework report.

### Data contracts

| Stage | Array shape | Representation |
|:---|:---|:---|
| RGB reference | H × W × 3 | uint8, 0–255 |
| Bayer samples | H × W | uint8, one color per site |
| DCT input | P × Q | float32, zero-padded |
| Quantized coefficients | P × Q | int32, 8 × 8 blocks |
| Observation mask | P × Q | Boolean, true if received |

H and W are even. P and Q round each dimension up to a multiple of eight. The CLI crops the restored grayscale image back to H × W before scoring.

---

## Color sampling

A Bayer sensor measures one channel at each pixel. In every 2 × 2 GRBG tile, green occupies the top left and bottom right, red the top right and blue the bottom left. That leaves three quarters of the red and blue samples to estimate.

```mermaid
flowchart TD
 A["load_rgb"] -->|"RGB · uint8 · H×W×3"| B["mosaic_grbg"]
 B -->|"GRBG · uint8 · H×W"| C["Bilinear interpolation"]
 B -->|"GRBG · uint8 · H×W"| D["Variable Number of Gradients"]
 C -->|"RGB · uint8 · H×W×3"| E["image_metrics"]
 D -->|"RGB · uint8 · H×W×3"| E
 A -->|"Reference · RGB uint8"| E
 E -->|"PSNR in dB · SSIM score"| F["metrics.json"]
 class A,B,C,E work
 class D test
 class F data
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

I removed an odd final row or column when necessary. Resizing would interpolate the very pixels used as ground truth. I then passed the same mosaic to both OpenCV methods so that both estimated exactly the same missing samples.

<table>
<tr><th align="center">Reference</th><th align="center">Bilinear</th><th align="center">VNG</th></tr>
<tr><td align="center"><img width="244" alt="Reference" src="docs/assets/results/reference.png"></td><td align="center"><img width="244" alt="Bilinear" src="docs/assets/results/bilinear.png"></td><td align="center"><img width="244" alt="VNG" src="docs/assets/results/vng.png"></td></tr>
<tr><td align="center">Original RGB</td><td align="center">38.22 dB · 0.9800 SSIM</td><td align="center"><strong>43.25 dB · 0.9901 SSIM</strong></td></tr>
</table>


VNG improved PSNR by **5.03 dB** and SSIM by **0.0101** over bilinear interpolation. Bilinear interpolation averages nearby samples. VNG uses local gradients to choose directions, which can reduce averaging across an edge. Both pixel fidelity (PSNR) and structural similarity (SSIM) favored VNG on this image, so I used it in the noise experiments.

---

## Noise removal

Should a filter see the raw mosaic or the reconstructed color image? I added independent Gaussian noise to red, green and blue with standard deviations of **20, 15 and 25** on the 0–255 scale. I generated one noisy mosaic and reused it for both paths.

```mermaid
flowchart TD
 A["Same noisy GRBG frame"] --> B["Single-channel non-local means"]
 B --> C["VNG reconstruction"]
 A --> D["VNG reconstruction"]
 D --> E["Color non-local means"]
 C --> F["Compare with original RGB"]
 E --> F
 class A data
 class B,C,F work
 class D,E test
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

<table>
<tr><th align="center">Denoise → Demosaic</th><th align="center">Demosaic → Denoise</th></tr>
<tr><td align="center"><img width="380" alt="Denoise → Demosaic" src="docs/assets/results/filter-first.png"></td><td align="center"><img width="380" alt="Demosaic → Denoise" src="docs/assets/results/color-first.png"></td></tr>
<tr><td align="center">≈25.0 dB</td><td align="center"><strong>≈30.9 dB</strong></td></tr>
</table>


<details>
<summary>View the two noisy inputs</summary>

<table>
<tr><th align="center">Noisy RGB</th><th align="center">Noisy Bayer</th></tr>
<tr><td align="center"><img width="380" alt="Noisy RGB" src="docs/assets/results/noisy-rgb.png"></td><td align="center"><img width="380" alt="Noisy Bayer" src="docs/assets/results/noisy-bayer.png"></td></tr>
</table>

</details>

Non-local means (NLM) compares similar patches. Before reconstruction, adjacent samples can represent different colors. After reconstruction, the color filter can compare full RGB neighborhoods. Both filters used a 7 × 7 template and a 21 × 21 search window.

**Interpretation.** The order and the filter variant changed together. The result supports the second pipeline on this input. The report table and screenshot differ slightly, so the values above are rounded.

---

## Intensity fusion

The sensor model provides a second observation at the same resolution. I simulated it from the original photograph so that each grayscale pixel aligned with its color counterpart. RGB noise had standard deviation 25 per channel, compared with 5 for intensity.

```mermaid
flowchart TD
 A["RGB reference"] --> B["Add noise · σ 25 per channel"]
 B --> C["GRBG sampling"]
 C --> D["NLM then VNG"]
 C --> E["VNG then RGB to YCrCb"]
 A --> F["Convert to grayscale"]
 F --> G["Add noise · σ 5"]
 G --> H["Intensity NLM · h = 5"]
 E -->|"Keep Cr and Cb"| I["Replace Y"]
 H -->|"Denoised luminance"| I
 I --> J["Convert to RGB"]
 J --> K["Compare with original RGB"]
 D --> K
 class A data
 class B,C,D,E,F,G,H,K work
 class I,J test
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

### Why replace only Y?

Y carries brightness, while Cr and Cb carry color differences. A grayscale image can supply brightness but cannot reconstruct color on its own. I used the following operation inside `fuse_intensity` after checking that both images had the same dimensions.

```python
ycrcb = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2YCrCb)
ycrcb[..., 0] = intensity
return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2RGB)
```

| Input condition | Bayer only | With intensity | Gain |
|:---|---:|---:|---:|
| Clean | 43.25 dB | 44.85 dB | **+1.60 dB** |
| Noisy | 21.73 dB | 27.50 dB | **+5.77 dB** |

The clean case uses an ideal brightness reference. The noisy case changes both the available information and the filtering path. A physical sensor pair would also introduce alignment and exposure differences.

### Paired comparison

The original baseline filtered a single-channel mosaic before demosaicing. A stronger baseline restores color first and denoises it with non-local means (NLM). This matters because strong color denoising alone outperformed the original fusion path in the rerun.

| Pipeline | Mean PSNR · five seeds |
|:---|---:|
| Mosaic NLM → VNG | 21.79 dB |
| VNG → intensity fusion | 27.51 dB |
| VNG → color NLM (h = 10) | 27.30 dB |
| VNG → color NLM (h = 25) | **30.71 dB** |
| VNG → color NLM (h = 25) → intensity fusion | **34.79 dB** |

**Paired gain: +4.09 dB**, calculated before rounding. Both final rows share the same denoised color array. Only the last row replaces Y. The grayscale input is simulated from the same scene with less noise and perfect registration.

The original camera file was unavailable. This rerun uses the report illustration cropped to 550 × 686 pixels, seeds 0–4, RGB noise σ = 25 per channel and intensity noise σ = 5. Each seed shares its inputs across methods. Color NLM uses equal luminance and chroma strengths and 7 × 7 / 21 × 21 windows. Five draws measure noise variation on one scene.

```bash
python compare_fusion.py
python compare_fusion.py path/to/another-image.png
```

[Comparison script](compare_fusion.py) · [Per-seed PSNR and differences](docs/fusion-results.csv)

---

## JPEG transforms

**The edge case.** The input had 774 rows and 620 columns. The final 8 × 4 strip could not be divided elementwise by an 8 × 8 quantization table. I added two rows and four columns of zeros, preserving all source pixels and producing **97 × 78 = 7,566 blocks**.

```mermaid
flowchart TD
 A["Grayscale · 774 × 620"] --> B["Pad to 776 × 624"]
 B --> C["8 × 8 blocks · subtract 128"]
 C --> D["DCT · divide by table · round"]
 D --> E["Clean coefficients"]
 D --> F["Apply one corruption model"]
 E --> G["Multiply by table · inverse DCT"]
 F --> G
 G --> H["Add 128 · clip to 0–255"]
 H --> I["Crop in CLI and score"]
 class A,E data
 class B,C,D,G,H,I work
 class F test
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

| Coefficient operation | PSNR ↑ | Change |
|:---|---:|---:|
| **Quantization only** | **39.46 dB** | Reference |
| Zero selected values | 18.90 dB | −20.56 dB |
| Reverse signs | 12.90 dB | −26.56 dB |
| Copy next value | 12.52 dB | −26.94 dB |
| Add Gaussian noise | 7.57 dB | **−31.89 dB** |

The first three errors use a selection probability of 20%. Additive noise affects every coefficient with rounded Gaussian samples at σ = 3. The comparison therefore reflects both error type and exposure. The shift operation uses the flattened frame and can cross block boundaries.

[View baseline reconstruction](docs/assets/jpeg-reconstruction.png) · [Compare all four errors](docs/assets/coefficient-corruption.png)

---

## Coefficient recovery

I sampled a separate loss mask with a 10% probability per coefficient. Every recovery method received the same missing positions. The mask matters because quantization can produce valid zeros that are indistinguishable from missing values by magnitude alone.

```mermaid
flowchart TD
 A["Quantized coefficients"] --> B["coefficient_loss"]
 B -->|"Damaged int32 array + Boolean mask"| C["impute_coefficients"]
 C --> D["Keep zeros"]
 C --> E["Local mean"]
 C --> F["Adjacent DC values"]
 C --> G["Spline within each block"]
 D --> H["Restore and crop"]
 E --> H
 F --> H
 G --> H
 H --> I["Score against grayscale reference"]
 class A,I data
 class B,C,D,E,H work
 class F,G test
 classDef work fill:#D5F6EA,stroke:#077B62,color:#104534
 classDef data fill:#E3EFFF,stroke:#40689D,color:#143359
 classDef test fill:#FFEDBC,stroke:#B88318,color:#553914
```

### Why a local average can fail

In the original report's final table, filling gaps with a local mean scored **19.39 dB**, below zero filling at **22.01 dB**. The original window included missing zeros. It also mixed the DC term, which carries a block's average brightness, with AC terms that encode spatial variation.

I separated those roles. For a missing DC term, the hybrid method looks at the DC positions of neighboring blocks. Missing AC terms stay at zero. The CLI checks which neighbors survived before calculating their mean.

### Which results can be trusted?

- **DC/AC recovery.** The coursework version could access uncorrupted neighbors. Its score is excluded because those values may be unavailable to a decoder.
- **Spline recovery.** The original implementation wrote to a temporary copy while the output retained clean data. A valid test must show that the damaged array changes at missing positions while known positions remain intact.
- **JPEG SSIM.** The report table and screenshot disagree. The JPEG comparisons above use PSNR only.

---

## Run locally

The original coursework used Colab. The repository version exposes the experiments through [multimedia_project.py](multimedia_project.py) and accepts an image path, output directory and random seed.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python multimedia_project.py photo.jpg --output-dir outputs --seed 42
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. Replace `photo.jpg` with your own image.

### Output guide

| File in outputs/ | What to inspect |
|:---|:---|
| `metrics.json` | Scores for the supplied image |
| `demosaicing_comparison.png` | Color artifacts at edges |
| `noise_order_comparison.png` | Texture after each filter sequence |
| `intensity_fusion.png` | Brightness detail under clean and noisy inputs |
| `jpeg_corruption.png` | Artifacts from each error model |
| `coefficient_recovery.png` | Missing-block reconstruction |

### Verification

```bash
python -m pip install pytest
python -m pytest -q
```

**Fixed in this repository.** All seven tests passed locally with OpenCV 4.14.0 and 5.1.0. The regression tests cover GRBG order, spline writeback across adjacent blocks and the BGR interface of color NLM.

| CLI check · reference.png, seed 42 | Before fixes | Fixed |
|:---|---:|---:|
| VNG | 15.94 dB | 46.06 dB |
| Noisy intensity fusion | 15.91 dB | 27.47 dB |
| Spline | 21.58 dB | 19.70 dB |

Explicit GRBG conversion codes preserve RGB channel order. The NLM wrapper converts RGB to BGR and back. Spline estimates now write through `block.flat` even on non-contiguous blocks. Zero filling scored 21.58 dB, so spline interpolation performed worse on this example.

### Scope and sources

The figures are excerpts from the October–November 2025 coursework report. The reported JPEG scores include padding. The CLI removes padding before scoring and uses a configurable seed. Running a new photograph measures a new case. The implementation covers transform coding through reconstruction and does not produce a JPEG bitstream or measure compression ratio.

**Stack** · Python, NumPy, OpenCV, SciPy, scikit-image, Matplotlib

**License** · [MIT](LICENSE)
