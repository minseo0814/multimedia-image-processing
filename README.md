# Bayer Image Reconstruction & JPEG Coefficient Loss

**Individual coursework · 15 October – 16 November 2025**  
멀티미디어공학 개인 프로젝트 · **2025.10.15 – 2025.11.16**

[English](#-english) · [한국어](#-한국어) · [Architecture](#architecture)

I simulated a color sensor and tested how to recover an image when color samples are noisy or transform coefficients go missing. I designed the comparisons, implemented the processing steps using Python and OpenCV, and evaluated them against the source image.

**One-image case study.** With simulated RGB noise σ=25 and an aligned intensity observation at σ=5, the fused pipeline scored **27.50 dB** versus **21.73 dB** for Bayer alone. The 5.77 dB gap includes the benefit of the extra input.

제가 직접 구성한 두 실험은 같은 사진에서 출발합니다. 색 복원에서는 잡음이 적은 밝기 정보를 결합했고, 압축 실험에서는 계수 오류의 종류에 따라 복원 품질이 얼마나 달라지는지 비교했습니다.

## Architecture

Teal boxes show the steps I implemented or integrated. Gray boxes show data. The diagrams follow the current CLI.  
청록색은 직접 구성한 처리 단계, 회색은 데이터입니다. 그림은 현재 저장소의 실행 코드 기준입니다.

### 1. System overview · 전체 구조

```mermaid
flowchart TD
 A["Photo"] --> B["Load and crop RGB"]
 B --> C["Simulate Bayer sampling"]
 C --> D["Restore color and compare filters"]
 B --> E["Grayscale and block DCT"]
 E --> F["Quantize and simulate damage"]
 F --> G["Reconstruct grayscale"]
 D --> H["Evaluate against reference"]
 G --> H
 H --> I["Metrics and plots"]
 class B,C,D,E,F,G,H mine
 class A,I data
 classDef mine fill:#ccfbf1,stroke:#0f766e,color:#134e4a
 classDef data fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

Both experiments start from the same RGB reference. A separate grayscale branch isolates compression effects from demosaicing errors. Each branch compares its output with the matching reference.

### 2. Reference paths · 기준 영상 데이터 흐름

```mermaid
flowchart TD
 A["load_rgb"] -->|"RGB uint8 H×W×3"| B["mosaic_grbg"]
 B -->|"Bayer uint8 H×W"| C["demosaic_grbg"]
 C -->|"RGB uint8 H×W×3"| D["image_metrics"]
 A -->|"Reference uint8 H×W×3"| D
 A -->|"RGB uint8 H×W×3"| E["RGB to gray"]
 E -->|"Gray uint8 H×W"| F["dct_quantize"]
 F -->|"Padded int32 coefficients P×Q"| G["restore_from_quantized and crop"]
 G -->|"Gray uint8 H×W"| H["image_metrics"]
 E -->|"Reference uint8 H×W"| H
 D -->|"PSNR and SSIM floats"| I["metrics.json"]
 H -->|"PSNR and SSIM floats"| I
 class A,B,C,D,E,F,G,H mine
 class I data
 classDef mine fill:#ccfbf1,stroke:#0f766e,color:#134e4a
 classDef data fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

H and W are the even image dimensions. P and Q round each dimension up to a multiple of eight. The CLI crops the reconstruction before scoring, whereas the original coursework included padding in JPEG metrics.

### 3. Intensity fusion · 밝기 결합 상세

```mermaid
flowchart TD
 A["Reference RGB"] --> B["add_rgb_noise · sigma 25"]
 B --> C["mosaic_grbg"]
 C --> D["Single-channel NLM then VNG"]
 C --> E["VNG demosaicing"]
 A --> F["Grayscale plus noise · sigma 5"]
 F --> G["Intensity NLM"]
 E -->|"RGB provides Cr and Cb"| H["fuse_intensity · replace Y"]
 G -->|"Denoised Y"| H
 D --> I["image_metrics"]
 H --> I
 A -->|"Reference"| I
 class B,C,D,E,F,G,H,I mine
 class A data
 classDef mine fill:#ccfbf1,stroke:#0f766e,color:#134e4a
 classDef data fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

Both paths share the same noisy Bayer frame. I kept chroma from VNG and replaced luminance with a denoised grayscale observation. The extra observation is simulated from the original photograph, so this experiment assumes perfect registration.

> **Reading the results** · The tables use original report values, not a benchmark of the refactored CLI. The order comparison also changes the NLM variant.  
> **결과 해석** · 표는 과제 당시 보고서 기준입니다. 현재 코드는 패딩을 제외하고 평가하며, 잡음 제거 순서 실험에서는 필터 종류도 함께 달라집니다.

# 🇰🇷 한국어

## 멀티미디어 영상처리 실험

멀티미디어 영상 파이프라인의 두 핵심 단계인 **Bayer 디모자이킹 및 잡음 제거**와 **JPEG 방식 DCT 압축, 계수 손상 및 복원**을 분석하고 구현한 Python 프로젝트입니다.

멀티미디어공학 수업 프로젝트의 선형적인 Colab 코드를 재사용 가능한 함수와 명령행 프로그램으로 리팩터링하고, 난수 시드를 고정해 실험을 재현할 수 있도록 개선했습니다.

## 핵심 구현

- GRBG Bayer 모자이크 생성 및 Bilinear/VNG 디모자이킹 비교
- 채널별 Gaussian 센서 잡음 시뮬레이션
- 디모자이킹과 잡음 제거의 처리 순서 비교
- Bayer 영상과 intensity 영상의 YCrCb 밝기 채널 결합
- 8x8 DCT, JPEG 양자화, 역변환 및 PSNR/SSIM 평가
- Additive, dropout, sign-flip, coefficient-shift 손상 모델
- Zero, mean, DC/AC hybrid 및 cubic-spline 계수 복원 전략

## 주요 실험 결과

아래 수치는 원본 보고서에서 774x620 입력 영상 한 장을 대상으로 측정한 결과입니다. 잡음 실험 결과는 난수 시드에 따라 달라질 수 있습니다.

| 실험 | 기준 결과 | 제안/최고 결과 |
|---|---:|---:|
| 디모자이킹 | Bilinear 38.22 dB | VNG **43.25 dB** |
| 디모자이킹 SSIM | Bilinear 0.9800 | VNG **0.9901** |
| 채널 잡음 환경의 처리 순서 | Denoise -> demosaic 25.00 dB | Demosaic -> denoise **30.87 dB** |
| 깨끗한 intensity 결합 | VNG 43.25 dB | VNG + intensity **44.85 dB** |
| 잡음 환경의 하이브리드 센싱 | Bayer only 21.73 dB | Bayer + intensity **27.50 dB** |
| JPEG 복원 | - | **39.46 dB** |

## 시각적 결과

아래 비교 이미지는 원본 실험 보고서에서 결과 영역만 추출한 것입니다. 이름, 학번 등 개인정보와 보고서 메타데이터는 포함하지 않았습니다.

### 디모자이킹 및 처리 순서

![원본과 Bilinear 및 VNG 디모자이킹 결과 비교](docs/assets/demosaicing-comparison.png)

VNG는 Bilinear의 38.22 dB보다 높은 43.25 dB를 기록했습니다. 채널별 Bayer 잡음 환경에서는 디모자이킹 후 잡음을 제거하는 순서가 반대 순서보다 세부 정보를 더 잘 보존했습니다.

![디모자이킹 후 잡음 제거와 잡음 제거 후 디모자이킹 비교](docs/assets/noise-order-comparison.png)

### Intensity 채널 결합

![VNG 복원과 Y채널 intensity 결합 결과 비교](docs/assets/clean-intensity-fusion.png)

복원된 밝기 채널을 정렬된 intensity 관측값으로 교체해 깨끗한 영상의 PSNR을 44.85 dB까지 높였습니다. 잡음 환경에서도 Bayer 단독 방식의 21.73 dB를 하이브리드 센싱 방식으로 27.50 dB까지 개선했습니다.

![Bayer 단독 복원과 Bayer 및 intensity 하이브리드 센싱 비교](docs/assets/noisy-hybrid-fusion.png)

### JPEG 방식 변환 실험

![원본 grayscale 영상과 JPEG 방식 DCT 복원 결과](docs/assets/jpeg-reconstruction.png)

8x8 DCT와 양자화 파이프라인은 영상을 PSNR 39.46 dB로 복원했습니다. 서로 다른 계수 손상은 역변환 후 공간 영역에서 손상 유형별로 구분되는 artifact를 만들었습니다.

![Additive, dropout, sign-flip 및 shift 계수 손상 비교](docs/assets/coefficient-corruption.png)

### 재현성 관련 정정

원본 DC/AC 복원은 소실 전 이웃 계수를 읽었고, 스플라인은 원본 복사본에서 시작해 임시 배열에만 기록했습니다. 현재 DC/AC 구현은 마스크로 유효한 이웃을 고릅니다. 스플라인은 8×8 부분 배열을 펼칠 때 복사본이 생길 수 있어 기록 여부를 추가 검증해야 합니다. 두 방식의 기존 점수와 표·화면이 다른 JPEG SSIM은 제외했습니다.

## 설치 및 실행

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python multimedia_project.py path/to/input.jpg --output-dir outputs --seed 42
```

실행 결과로 `metrics.json`과 디모자이킹, 잡음 처리 순서, intensity 결합, JPEG 계수 손상 및 복원 비교 이미지가 생성됩니다.

## 구현 및 검증 관점

- Bayer 샘플링 전 입력 영상의 가로·세로 크기를 보간 없이 짝수로 정리합니다.
- DCT 실험에서는 grayscale 영상을 8의 배수 크기로 padding합니다.
- NumPy `Generator`와 사용자 지정 시드로 난수 실험을 재현합니다.
- PSNR과 SSIM은 위치가 정확히 정렬된 ground truth를 기준으로 계산합니다.
- 공정한 비교를 위해 모든 계수 복원 방법에 동일한 손실 mask를 적용합니다.
- 핵심 처리 함수에 대한 자동 테스트 4개를 GitHub Actions에서 실행합니다.

## 한계

- 보고된 수치는 단일 입력 영상으로 얻은 결과이므로 데이터셋 단위 benchmark로 해석할 수 없습니다.
- Intensity 결합 실험은 두 센서 영상이 정렬되어 있다고 가정합니다.
- Cubic 보간은 JPEG scan 순서가 아닌 평탄화된 계수 순서를 사용하는 단순화된 모델입니다.
- Entropy coding이나 완전한 JPEG bitstream은 구현하지 않았습니다.

## 개인정보 보호

원본 수업 보고서에는 개인정보가 포함되어 있어 저장소에 공개하지 않았습니다. 공개 저장소에는 개인정보를 제거한 결과 이미지, 정량 지표 및 리팩터링한 소스 코드만 포함합니다.

## 라이선스

MIT

---

# 🇺🇸 English

## Multimedia Image Processing Experiments

Python experiments for understanding two core stages of a multimedia imaging pipeline: **Bayer demosaicing and denoising**, and **JPEG-style DCT compression, coefficient corruption, and recovery**.

The project was originally developed as a multimedia engineering course project. It has been refactored from a linear Colab notebook into a reproducible command-line program with reusable functions and deterministic random seeds.

## Highlights

- GRBG Bayer mosaicking and Bilinear/VNG demosaicing comparison
- Channel-dependent Gaussian sensor-noise simulation
- Demosaic-before-denoise vs. denoise-before-demosaic evaluation
- YCrCb intensity fusion for hybrid Bayer/intensity sensing
- 8x8 DCT, JPEG quantization, inverse reconstruction, and PSNR/SSIM evaluation
- Additive, dropout, sign-flip, and coefficient-shift corruption models
- Zero, mean, DC/AC hybrid, and cubic-spline recovery strategies

## Reported Results

The following values were measured in the original report using one 774x620 input image. Noise experiments are stochastic; exact values depend on the random seed.

| Experiment | Baseline | Proposed / Best result |
|---|---:|---:|
| Demosaicing | Bilinear 38.22 dB | VNG **43.25 dB** |
| Demosaicing SSIM | Bilinear 0.9800 | VNG **0.9901** |
| Processing order under channel noise | Denoise -> demosaic 25.00 dB | Demosaic -> denoise **30.87 dB** |
| Clean intensity fusion | VNG 43.25 dB | VNG + intensity **44.85 dB** |
| Noisy hybrid sensing | Bayer only 21.73 dB | Bayer + intensity **27.50 dB** |
| JPEG reconstruction | - | **39.46 dB** |

## Visual Results

All comparisons below are extracted from the original experiment report. Only result regions are included; personal information and report metadata have been removed.

### Demosaicing and Processing Order

![Original image compared with Bilinear and VNG demosaicing](docs/assets/demosaicing-comparison.png)

VNG improved reconstruction from 38.22 dB to 43.25 dB. Under channel-dependent Bayer noise, applying demosaicing before denoising preserved substantially more detail than reversing the order.

![Demosaic-then-denoise compared with denoise-then-demosaic](docs/assets/noise-order-comparison.png)

### Intensity-Channel Fusion

![Clean VNG reconstruction compared with Y-channel intensity fusion](docs/assets/clean-intensity-fusion.png)

Replacing the reconstructed luminance channel with an aligned intensity observation improved the clean result to 44.85 dB. The same strategy increased the noisy hybrid-sensing result from 21.73 dB to 27.50 dB.

![Bayer-only reconstruction compared with hybrid Bayer and intensity sensing](docs/assets/noisy-hybrid-fusion.png)

### JPEG-Style Transform Experiments

![Original grayscale image and JPEG-style DCT reconstruction](docs/assets/jpeg-reconstruction.png)

The 8x8 DCT and quantization pipeline reconstructed the image at 39.46 dB. Coefficient-level perturbations show how different error models produce distinct spatial artifacts after inverse transformation.

![Visual effects of additive, dropout, sign-flip, and shift coefficient corruption](docs/assets/coefficient-corruption.png)

### Reproducibility Correction

The original DC/AC method could read lost neighbors from the clean coefficients. The CLI checks the validity mask. The original spline method started with intact coefficients and wrote to a temporary copy. In the CLI, reshaping a non-contiguous block can still create a copy, so write-back needs verification. Both historical recovery scores are excluded, as is JPEG SSIM because the table and screenshot disagree.

## Installation and Usage

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python multimedia_project.py path/to/input.jpg --output-dir outputs --seed 42
```

The command produces `metrics.json` and visual comparisons for demosaicing, processing order, intensity fusion, JPEG coefficient corruption, and recovery.

## Engineering and Validation Notes

- Input dimensions are cropped to even values without interpolation before Bayer sampling.
- DCT experiments pad the grayscale image to multiples of eight.
- Random experiments use NumPy's explicit `Generator` and a configurable seed.
- PSNR and SSIM are measured against the correctly aligned ground truth.
- Coefficient-recovery methods receive the same loss mask for a fair comparison.
- Four automated tests for core processing functions run through GitHub Actions.

## Limitations

- The reported values were obtained from a single input image and should not be interpreted as dataset-level benchmarks.
- The intensity-fusion experiment assumes an aligned intensity sensor.
- Cubic interpolation follows flattened coefficient order, which is a simplified model rather than a JPEG-specific scan model.
- This repository does not implement entropy coding or a complete JPEG bitstream.

## Privacy

The complete course report is excluded because it contains personal identifiers. The public repository includes only anonymized result crops, aggregate metrics, and refactored source code.

## License

MIT

