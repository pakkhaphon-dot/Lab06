"""Small dependency-free SVG plot builders for real ngspice result arrays.

The functions receive numbers parsed from an ngspice batch log and return an
inline SVG string. No example curve, no smooth interpolation, and no cached
data are used here.
"""

from __future__ import annotations

import math
from typing import Sequence

_FONT = 'font-family="Tahoma,Arial,sans-serif"'
_GRID = "#d9e5ed"
_AXIS = "#6d899d"
_TEAL = "#0c8176"
_ORANGE = "#b8602c"


def _downsample(points: Sequence, limit: int = 700) -> list:
    if len(points) <= limit:
        return list(points)
    step = math.ceil(len(points) / limit)
    return list(points[::step]) + ([points[-1]] if (len(points) - 1) % step else [])


def _lin(value: float, low: float, high: float, start: float, size: float) -> float:
    if high == low:
        return start + size / 2.0
    return start + (value - low) / (high - low) * size


def _axis_frame(x0: float, y0: float, width: float, height: float) -> list[str]:
    return [
        f'<line x1="{x0}" y1="{y0 + height}" x2="{x0 + width}" '
        f'y2="{y0 + height}" stroke="{_AXIS}" stroke-width="1.2"/>',
        f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + height}" '
        f'stroke="{_AXIS}" stroke-width="1.2"/>',
    ]


def _bode_panel(
    values: list[tuple[float, float]],
    y_label: str,
    color: str,
    y_low: float,
    y_high: float,
    reference: float | None,
    reference_label: str,
    title: str,
) -> str:
    x0, y0, width, height = 58.0, 26.0, 548.0, 206.0
    series = _downsample(values)
    freqs = [f for f, _ in series]
    log_low = math.log10(min(freqs))
    log_high = math.log10(max(freqs))

    parts = [
        '<svg viewBox="0 0 640 280" xmlns="http://www.w3.org/2000/svg" '
        'role="img" aria-labelledby="bode-title bode-desc">',
        f"<title id=\"bode-title\">{title}</title>",
        '<desc id="bode-desc">กราฟที่สร้างจากตัวเลขที่ ngspice พิมพ์ใน log '
        "ของรอบที่รันจริง แกนความถี่เป็นสเกลลอการิทึม</desc>",
        f'<rect width="640" height="280" fill="#fbfdfe"/>',
        f'<text x="14" y="16" {_FONT} font-size="12" font-weight="700" '
        f'fill="#17344b">{title}</text>',
        *_axis_frame(x0, y0, width, height),
    ]

    for decade in range(math.ceil(log_low), math.floor(log_high) + 1):
        x = x0 + (decade - log_low) / (log_high - log_low) * width
        parts.append(
            f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y0 + height}" '
            f'stroke="{_GRID}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y0 + height + 15}" {_FONT} font-size="10" '
            f'fill="#486275" text-anchor="middle">10^{decade}</text>'
        )

    for step in range(5):
        y_value = y_low + (y_high - y_low) * step / 4.0
        y = y0 + height - (y_value - y_low) / (y_high - y_low) * height
        parts.append(
            f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + width}" y2="{y:.1f}" '
            f'stroke="{_GRID}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x0 - 6}" y="{y + 3:.1f}" {_FONT} font-size="10" '
            f'fill="#486275" text-anchor="end">{y_value:.0f}</text>'
        )

    if reference is not None and y_low <= reference <= y_high:
        y = y0 + height - (reference - y_low) / (y_high - y_low) * height
        parts.append(
            f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + width}" y2="{y:.1f}" '
            'stroke="#a65a2c" stroke-width="1.2" stroke-dasharray="5 4"/>'
        )
        parts.append(
            f'<text x="{x0 + width - 4}" y="{y - 5:.1f}" {_FONT} font-size="10" '
            f'fill="#a65a2c" text-anchor="end">{reference_label}</text>'
        )

    polyline = " ".join(
        f"{x0 + (math.log10(f) - log_low) / (log_high - log_low) * width:.1f},"
        f"{y0 + height - (v - y_low) / (y_high - y_low) * height:.1f}"
        for f, v in series
    )
    parts.append(
        f'<polyline points="{polyline}" fill="none" stroke="{color}" '
        'stroke-width="2" stroke-linejoin="round"/>'
    )
    parts.append(
        f'<text x="{x0 + width / 2}" y="272" {_FONT} font-size="11" '
        'fill="#486275" text-anchor="middle">Frequency (Hz, log scale)</text>'
    )
    parts.append(
        f'<text x="14" y="{y0 + height / 2}" {_FONT} font-size="11" '
        f'fill="#486275" transform="rotate(-90 14 {y0 + height / 2})" '
        f'text-anchor="middle">{y_label}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def bode_svg(points: Sequence[dict]) -> tuple[str, str]:
    """Return (magnitude SVG, phase SVG) for parsed AC points."""
    series = [
        (float(p["frequency_hz"]), float(p["gain_db"]))
        for p in points
        if float(p["gain_db"]) > -250
    ]
    phase_series = [
        (float(p["frequency_hz"]), float(p["phase_deg"])) for p in points
    ]
    if len(series) < 2 or len(phase_series) < 2:
        return (
            '<p class="plot-error">ไม่มีข้อมูล .ac เพียงพอสำหรับสร้างกราฟ</p>',
            '<p class="plot-error">ไม่มีข้อมูล .ac เพียงพอสำหรับสร้างกราฟ</p>',
        )

    gains = [v for _, v in series]
    y_low = math.floor((min(gains) - 5) / 10.0) * 10.0
    y_high = math.ceil((max(gains) + 5) / 10.0) * 10.0
    reference = max(gains) - 3.0
    magnitude = _bode_panel(
        series,
        "Gain |Vout/Vin| (dB)",
        _TEAL,
        y_low,
        y_high,
        reference,
        "−3 dB from midband",
        "AC magnitude response · ngspice .ac",
    )
    phase = _bode_panel(
        phase_series,
        "Phase (degrees)",
        _ORANGE,
        -180.0,
        180.0,
        0.0,
        "0°",
        "AC phase response · ngspice .ac",
    )
    return magnitude, phase


def waveform_svg(points: Sequence[dict]) -> str:
    """Return an inline SVG of Vin and Vout versus time."""
    series = _downsample(
        [
            (
                float(p["time_s"]),
                float(p["vin_v"]) * 1e3,
                float(p["vout_v"]) * 1e3,
            )
            for p in points
        ]
    )
    if len(series) < 2:
        return '<p class="plot-error">ไม่มีข้อมูล .tran เพียงพอสำหรับสร้างกราฟ</p>'

    x0, y0, width, height = 62.0, 26.0, 790.0, 236.0
    times = [p[0] for p in series]
    voltages = [v for p in series for v in (p[1], p[2])]
    t_min, t_max = min(times), max(times)
    span = max(max(voltages) - min(voltages), 1.0)
    v_low = min(voltages) - span * 0.12
    v_high = max(voltages) + span * 0.12

    parts = [
        '<svg viewBox="0 0 900 320" xmlns="http://www.w3.org/2000/svg" '
        'role="img" aria-labelledby="tran-title tran-desc">',
        '<title id="tran-title">Transient Vin and Vout · ngspice .tran</title>',
        '<desc id="tran-desc">สัญญาณแรงดันตามเวลาที่อ่านจากผล .tran ของ ngspice '
        "Vin วัดที่ node src ก่อน Cin, Vout วัดที่ node out หลัง Cout</desc>",
        '<rect width="900" height="320" fill="#fbfdfe"/>',
        f'<text x="14" y="16" {_FONT} font-size="12" font-weight="700" '
        'fill="#17344b">Transient response · ngspice .tran</text>',
        *_axis_frame(x0, y0, width, height),
    ]

    for step in range(5):
        fraction = step / 4.0
        x = x0 + width * fraction
        t = t_min + (t_max - t_min) * fraction
        parts.append(
            f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y0 + height}" '
            f'stroke="{_GRID}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y0 + height + 16}" {_FONT} font-size="10" '
            f'fill="#486275" text-anchor="middle">{t * 1e3:.3f}</text>'
        )

        y = y0 + height - height * fraction
        v = v_low + (v_high - v_low) * fraction
        parts.append(
            f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + width}" y2="{y:.1f}" '
            f'stroke="{_GRID}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x0 - 6}" y="{y + 3:.1f}" {_FONT} font-size="10" '
            f'fill="#486275" text-anchor="end">{v:.1f}</text>'
        )

    zero_y = y0 + height - (0.0 - v_low) / (v_high - v_low) * height
    if y0 <= zero_y <= y0 + height:
        parts.append(
            f'<line x1="{x0}" y1="{zero_y:.1f}" x2="{x0 + width}" '
            f'y2="{zero_y:.1f}" stroke="#9db5c6" stroke-width="1"/>'
        )

    for column, color in ((1, _TEAL), (2, _ORANGE)):
        polyline = " ".join(
            f"{x0 + (p[0] - t_min) / (t_max - t_min) * width:.1f},"
            f"{y0 + height - (p[column] - v_low) / (v_high - v_low) * height:.1f}"
            for p in series
        )
        parts.append(
            f'<polyline points="{polyline}" fill="none" stroke="{color}" '
            'stroke-width="1.8" stroke-linejoin="round"/>'
        )

    parts.extend(
        [
            f'<text x="{x0 + width / 2}" y="307" {_FONT} font-size="11" '
            'fill="#486275" text-anchor="middle">Time (ms)</text>',
            f'<text x="14" y="{y0 + height / 2}" {_FONT} font-size="11" '
            f'fill="#486275" transform="rotate(-90 14 {y0 + height / 2})" '
            'text-anchor="middle">Voltage (mV)</text>',
            f'<line x1="{x0 + 16}" y1="8" x2="{x0 + 40}" y2="8" '
            f'stroke="{_TEAL}" stroke-width="2.5"/>',
            f'<text x="{x0 + 45}" y="11" {_FONT} font-size="10" '
            'fill="#486275">Vin @ src</text>',
            f'<line x1="{x0 + 150}" y1="8" x2="{x0 + 174}" y2="8" '
            f'stroke="{_ORANGE}" stroke-width="2.5"/>',
            f'<text x="{x0 + 179}" y="11" {_FONT} font-size="10" '
            'fill="#486275">Vout @ out</text>',
            "</svg>",
        ]
    )
    return "\n".join(parts)
