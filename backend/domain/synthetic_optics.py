"""Synthetic illumination used by the demo bench references."""
import math


def templates():
    grids = [[], [], []]
    for y in range(-4, 5):
        for x in range(-4, 5):
            radius = math.hypot(y, x)
            grids[0].append(math.exp(-0.5 * (radius / 0.92)**2))
            grids[1].append(math.exp(-0.5 * ((radius - 2.8) / 0.41)**2))
            grids[2].append(math.exp(-0.5 * (((x - 3.1) / 0.72)**2 + ((y + 3.45) / 0.88)**2)))
    return [[x / sum(grid) for x in grid] for grid in grids]


def frame(energies, dark):
    return [
        round(dark + sum(value * e for value, e in zip(cell, energies, strict=True)), 5)
        for cell in zip(*templates(), strict=True)
    ]
