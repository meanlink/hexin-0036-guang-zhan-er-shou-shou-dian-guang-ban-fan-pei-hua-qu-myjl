import math

import numpy as np

from core.errors import DomainError

CELLS = np.indices((9, 9), dtype=float).reshape(2, -1).T - 4
RADIUS = np.linalg.norm(CELLS, axis=1)


def subtract_dark(pixels, dark):
    return np.maximum(np.asarray(pixels, dtype=float) - dark, 0)


def require_exposure(profile, exposure):
    if (profile["distance_mm"], profile["cell_mm"]) != (exposure.distance_mm, exposure.cell_mm):
        raise DomainError(422, "Exposure distance and raster spacing must match the bench profile")
    if exposure.pixels.count(4095) > 2:
        raise DomainError(422, "More than two detector cells are saturated")
    if subtract_dark(exposure.pixels, profile["dark_adu"]).sum() < 30:
        raise DomainError(422, "The raster is too dark after fixture dark subtraction")


def describe(pixels):
    total = pixels.sum()
    centroid = np.sum(CELLS * pixels[:, None], axis=0) / total
    return {
        "central_flux": float(pixels[RADIUS <= 2].sum()),
        "outer_ratio": float(pixels[RADIUS > 2].sum() / total),
        "center_offset_cells": float(math.hypot(*centroid)),
        "centroid": [float(x) for x in centroid],
    }
