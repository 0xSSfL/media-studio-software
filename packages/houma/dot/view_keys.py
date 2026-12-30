"""Interpolate *artist-authored* compatible SVG path control curves.
This is a view-key helper, not automatic 3D rotation or an occlusion solver.
Never morph incompatible commands, arc flags, or redrawn topology blindly.
"""
import re, math

_RX = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
_TOKEN = re.compile(r'[MmLlHhVvCcSsQqTtZz]|' + _RX)


def _tokens(path):
    """Preserve command topology and validate numeric tokens, including compact syntax."""
    if not isinstance(path, str):
        raise ValueError("SVG path must be a string")
    matches = list(_TOKEN.finditer(path))
    end = 0
    signature, values = [], []
    for m in matches:
        if re.search(r'[^\s,]', path[end:m.start()]):
            raise ValueError("unsupported SVG path command or malformed number")
        end = m.end()
        token = m.group()
        if re.fullmatch(_RX, token):
            value = float(token)
            if not math.isfinite(value):
                raise ValueError("nonfinite SVG coordinate")
            signature.append("#")
            values.append(value)
        else:
            signature.append(token)
    if not matches or re.search(r'[^\s,]', path[end:]):
        raise ValueError("unsupported SVG path command or malformed number")
    return matches, signature, values


def blend_path(a, b, t):
    if not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("blend fraction out of range")
    matches, signature, av = _tokens(a)
    _, other, bv = _tokens(b)
    if signature != other:
        raise ValueError("incompatible view contours; use matching non-arc paths or separate authored exposure")
    values = iter((1-t)*x + t*y for x, y in zip(av, bv))
    result, end, previous_number = [], 0, False
    for m in matches:
        separator = a[end:m.start()]
        numeric = re.fullmatch(_RX, m.group()) is not None
        # Adjacent signed inputs may both become positive; explicit separators
        # preserve the original two numbers after interpolating across zero.
        if previous_number and numeric and not separator:
            separator = " "
        result.append(separator)
        if numeric:
            value = next(values)
            if not math.isfinite(value):
                raise ValueError("nonfinite SVG interpolation")
            result.append(f"{value:.3f}")
        else:
            result.append(m.group())
        previous_number, end = numeric, m.end()
    result.append(a[end:])
    return "".join(result)


def view_path(paths, u):
    """Front (0), authored 3/4 (.5), profile (1). Intermediate contour only."""
    if len(paths) != 3 or not math.isfinite(u) or not 0 <= u <= 1:
        raise ValueError("three view keys and u in [0,1] required")
    a, b = (paths[0], paths[1]) if u <= .5 else (paths[1], paths[2])
    return blend_path(a, b, u*2 if u <= .5 else (u-.5)*2)
