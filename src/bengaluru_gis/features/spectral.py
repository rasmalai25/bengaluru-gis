"""Sentinel-2 reflectance and normalized difference feature definitions."""

from ..datasets import INDICES, S2_BANDS

REFLECTANCE_SCALE = 0.0001
MIN_DENOMINATOR = 1e-6
S2_FEATURES = S2_BANDS + INDICES
INDEX_INPUTS = {"NDVI": ("B8", "B4"), "NDBI": ("B11", "B8"), "MNDWI": ("B3", "B11")}


def normalized_difference(a, b, name):
    denominator = a.add(b)
    valid = denominator.abs().gte(MIN_DENOMINATOR)
    return a.subtract(b).divide(denominator.where(valid.Not(), 1)).updateMask(valid).rename(name)


def spectral_features(reflectance):
    indices = [
        normalized_difference(reflectance.select(a), reflectance.select(b), name)
        for name, (a, b) in INDEX_INPUTS.items()
    ]
    return reflectance.addBands(indices).select(list(S2_FEATURES)).toFloat()
