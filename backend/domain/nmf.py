from itertools import permutations

import numpy as np
from scipy.optimize import nnls
from sklearn.decomposition import NMF

from domain.geometry import describe, subtract_dark

ANCHORS = ("core", "halo", "leak")


def normalized(pixels):
    return pixels / pixels.sum()


def cosine(x, y):
    return float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))


def learn(frames, dark):
    matrix = np.array([normalized(subtract_dark(frame["pixels"], dark)) for frame in frames])
    model = NMF(n_components=3, init="nndsvda", random_state=36, max_iter=1000, tol=0.0002)
    model.fit(matrix)
    components = np.array([normalized(component) for component in model.components_])
    standards = [
        np.mean([x for x, frame in zip(matrix, frames, strict=True) if frame["anchor"] == anchor], axis=0)
        for anchor in ANCHORS
    ]
    ordering = max(permutations(range(3)), key=lambda order: sum(cosine(components[k], a)
                                                                for k, a in zip(order, standards, strict=True)))
    return components[list(ordering)]


def project(model, pixels):
    sample = normalized(pixels)
    weights, residual = nnls(model.T, sample)
    ratio = weights / weights.sum()
    direct = describe(pixels)
    return {
        "core_ratio": float(ratio[0]), "halo_ratio": float(ratio[1]), "leak_ratio": float(ratio[2]),
        "relative_error": float(residual / np.linalg.norm(sample)),
        "central_flux": direct["central_flux"], "outer_ratio": direct["outer_ratio"],
        "center_offset_cells": direct["center_offset_cells"],
    }
