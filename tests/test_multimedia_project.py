import numpy as np

from multimedia_project import (
    JPEG_LUMA_QUANTIZATION,
    crop_even,
    dct_quantize,
    impute_coefficients,
    mosaic_grbg,
    restore_from_quantized,
)


def test_crop_even_preserves_existing_pixels():
    image = np.arange(5 * 7 * 3, dtype=np.uint8).reshape(5, 7, 3)
    cropped = crop_even(image)
    assert cropped.shape == (4, 6, 3)
    np.testing.assert_array_equal(cropped, image[:4, :6])


def test_grbg_mosaic_uses_expected_channels():
    image = np.zeros((4, 4, 3), dtype=np.uint8)
    image[..., 0] = 10
    image[..., 1] = 20
    image[..., 2] = 30
    bayer = mosaic_grbg(image)
    assert np.all(bayer[0::2, 0::2] == 20)
    assert np.all(bayer[0::2, 1::2] == 10)
    assert np.all(bayer[1::2, 0::2] == 30)
    assert np.all(bayer[1::2, 1::2] == 20)


def test_dct_round_trip_has_expected_shape_and_range():
    gray = np.tile(np.arange(16, dtype=np.uint8), (16, 1)) * 8
    coeffs, padded_shape, original_shape = dct_quantize(gray)
    restored = restore_from_quantized(coeffs, JPEG_LUMA_QUANTIZATION)
    assert padded_shape == (16, 16)
    assert original_shape == (16, 16)
    assert restored.shape == (16, 16)
    assert restored.dtype == np.uint8


def test_spline_imputation_changes_missing_values_only():
    coeffs = np.arange(64, dtype=np.int32).reshape(8, 8)
    mask = np.ones_like(coeffs, dtype=bool)
    mask[0, 2] = False
    corrupted = coeffs.copy()
    corrupted[~mask] = 0
    recovered = impute_coefficients(corrupted, mask, method="spline")
    np.testing.assert_array_equal(recovered[mask], corrupted[mask])
    assert recovered[0, 2] != 0


def test_demosaic_preserves_rgb_order():
    from multimedia_project import demosaic_grbg

    rgb = np.full((32, 32, 3), [200, 100, 30], dtype=np.uint8)
    for method in ("bilinear", "vng"):
        restored = demosaic_grbg(mosaic_grbg(rgb), method)
        np.testing.assert_array_equal(restored[16, 16], rgb[16, 16])


def test_spline_writes_back_to_non_contiguous_blocks():
    original = np.arange(128, dtype=np.int32).reshape(8, 16)
    mask = np.ones_like(original, dtype=bool)
    mask[0, [2, 10]] = False
    damaged = original.copy()
    damaged[~mask] = 0
    recovered = impute_coefficients(damaged, mask, method="spline")
    np.testing.assert_array_equal(recovered, original)


def test_color_nlm_uses_bgr_internally():
    import cv2
    from multimedia_project import denoise_rgb

    rng = np.random.default_rng(3)
    rgb = rng.integers(0, 90, (32, 32, 3), dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    filtered = cv2.fastNlMeansDenoisingColored(bgr, None, 25, 25, 7, 21)
    np.testing.assert_array_equal(denoise_rgb(rgb, 25), filtered[:, :, ::-1])
