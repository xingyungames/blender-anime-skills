"""Fit aligned detail pixels to master pixels. See references/calibration.md."""
import argparse
import json
import math
from pathlib import Path


def fit(data):
    if not isinstance(data, dict) or set(data) - {"fit", "check", "pin"}:
        raise ValueError("Expected fit, optional check and pin")
    points, check = data.get("fit"), data.get("check", {})
    if not isinstance(points, dict) or len(points) < 2 or not isinstance(check, dict):
        raise ValueError("Provide at least two named fit points and an optional check object")
    if points.keys() & check.keys():
        raise ValueError("Keep check points separate from fit points")
    for name, row in {**points, **check}.items():
        if (not isinstance(row, list) or len(row) != 4 or
                not all(type(v) in (float, int) and math.isfinite(v) for v in row)):
            raise ValueError(f"{name} expects [x, y, X, Y] in pixels")
    pin = data.get("pin")
    if pin is None:
        center = [sum(axis) / len(points) for axis in zip(*points.values())]
    elif isinstance(pin, str) and pin in points:
        center = points[pin]
    else:
        raise ValueError("pin must name a fit point")
    x, y, X, Y = center
    pairs = [(row[j] - center[j], row[j+2] - center[j+2])
             for row in points.values() for j in (0, 1)]
    den = sum(u*u for u, _ in pairs)
    if den == 0:
        raise ValueError("Fit landmarks coincide in the source")
    scale = sum(u*v for u, v in pairs) / den
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Check axis directions, landmark order and view")
    dx, dy = X - scale*x, Y - scale*y

    def residuals(rows):
        errors = {}
        for name, (u, v, U, V) in rows.items():
            ex, ey = scale*u + dx - U, scale*v + dy - V
            errors[name] = [round(t, 4) for t in (ex, ey, math.hypot(ex, ey))]
        return errors

    return dict(scale=scale, offset=[dx, dy], fit_px=residuals(points),
                check_px=residuals(check))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("landmarks", type=Path)
    args = cli.parse_args()
    try:
        doc = json.loads(args.landmarks.read_text(encoding="utf-8-sig"))
        print(json.dumps(fit(doc), ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, OverflowError) as error:
        cli.error(str(error))
