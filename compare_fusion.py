"""Run from the repository root to compare paired noise realizations."""
import sys
from pathlib import Path
import cv2
import numpy as np
from multimedia_project import denoise_rgb, load_rgb, mosaic_grbg, demosaic_grbg, add_rgb_noise, fuse_intensity

def compare(image, seed):
    rng = np.random.default_rng(seed)
    bayer = mosaic_grbg(add_rgb_noise(image, (25, 25, 25), rng))
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    noisy = np.clip(gray.astype(np.float32) + rng.normal(0, 5, gray.shape), 0, 255).astype(np.uint8)
    intensity = cv2.fastNlMeansDenoising(noisy, None, 5, 7, 21)
    baseline = demosaic_grbg(cv2.fastNlMeansDenoising(bayer, None, 10, 7, 21), 'vng')
    rgb = demosaic_grbg(bayer, 'vng')
    strong = denoise_rgb(rgb, 25)
    outputs = [baseline, fuse_intensity(rgb, intensity), denoise_rgb(rgb, 10), strong, fuse_intensity(strong, intensity)]
    return [cv2.PSNR(image, out) for out in outputs]

if __name__ == '__main__':
    source = Path(sys.argv[1] if len(sys.argv)>1 else 'docs/assets/results/reference.png')
    image = load_rgb(source)
    print('OpenCV',cv2.__version__, 'shape',image.shape)
    print('seed,raw_nlm_vng,vng_fusion,vng_nlm10,vng_nlm25,vng_nlm25_fusion,paired_gain')
    rows = []
    for seed in range(5):
        scores = compare(image, seed)
        rows.append(scores + [scores[-1]-scores[-2]])
        print(seed, *rows[-1], sep=',', flush=True)
    print('mean', *np.mean(rows,axis=0), sep=',')
