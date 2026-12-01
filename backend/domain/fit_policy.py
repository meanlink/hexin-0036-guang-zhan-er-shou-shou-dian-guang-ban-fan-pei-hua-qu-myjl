import math

from domain import geometry


def evaluate(baseline, candidate):
    if max(baseline["relative_error"], candidate["relative_error"]) > 0.22:
        return "Re-seat the collet: the raster reconstruction error exceeds 0.22"
    if candidate["center_offset_cells"] > 1.4:
        return "Re-seat the collet: the beam center moves too far from the optical axis"
    if candidate["central_flux"] < 0.85 * baseline["central_flux"]:
        return "The fitted spare reduces useful center flux below 85 percent of baseline"
    reductions = [baseline[name] - candidate[name] for name in ("halo_ratio", "leak_ratio")]
    if max(reductions) < 0.075 or min(reductions) < -0.025:
        return "The fitting must reduce halo or leak by 7.5 points without worsening the other by more than 2.5 points"
    return None


def compare_repeat(candidate_pixels, witness_pixels):
    fitted = geometry.describe(candidate_pixels)
    repeat = geometry.describe(witness_pixels)
    movement = math.dist(fitted["centroid"], repeat["centroid"])
    failure = None
    if abs(repeat["central_flux"] / fitted["central_flux"] - 1) > 0.15:
        failure = "Witness center flux differs from the accepted exposure by more than 15 percent"
    elif abs(repeat["outer_ratio"] - fitted["outer_ratio"]) > 0.06:
        failure = "Witness brightness outside the central disk differs by more than 6 percentage points"
    elif movement > 0.45:
        failure = "Witness beam center moved by more than 0.45 raster cells"
    return repeat, movement, failure
