"""Lab 04 — BJT amplifier simulator (Flask + Jinja).

The Lab 3 analytical routes are preserved unchanged. Lab 4 adds one external
ngspice path for the reference CE voltage-divider circuit only.
"""

import math
from urllib.parse import urlencode

from flask import Flask, render_template, request

import dc_bias
import plots
from spice_engine import CircuitParams, SimulationError, engine_status, run_simulation

app = Flask(__name__)

# Field order matters: it must match each calculator's argument order.
MODE_FIELDS = {
    "divider": ("r1", "r2", "re"),
    "fixed": ("rb",),
    "emitter": ("rb", "re"),
}

CALCULATORS = {
    "divider": dc_bias.voltage_divider_bias,
    "fixed": dc_bias.fixed_bias,
    "emitter": dc_bias.emitter_bias,
}

# Convert the units shown on the form into ohms (beta stays dimensionless).
SCALE_TO_OHMS = {
    "vcc": 1.0,
    "rc": 1_000.0,       # kΩ -> Ω
    "beta": 1.0,
    "vbe": 1.0,
    "rb": 1_000_000.0,   # MΩ -> Ω
    "re": 1_000.0,       # kΩ -> Ω
    "r1": 1_000.0,       # kΩ -> Ω
    "r2": 1_000.0,       # kΩ -> Ω
}

DEFAULTS = {
    "vcc": "12",
    "rc": "2.2",
    "beta": "100",
    "vbe": "0.70",
    "r1": "100",
    "r2": "22",
    "re": "1",
    "rb": "1",
}

# Separate names keep the Lab 3 form and the SPICE form independent.
SPICE_DEFAULTS = {
    "s_vcc": "12",       # V
    "s_r1": "100",       # kΩ
    "s_r2": "22",        # kΩ
    "s_rc": "2.2",       # kΩ
    "s_re": "1",         # kΩ
    "s_rl": "10",        # kΩ
    "s_amplitude": "10", # mV peak
    "s_frequency": "1",  # kHz
    "analysis": "dc",
}

SPICE_SCALE = {
    "s_vcc": 1.0,
    "s_r1": 1_000.0,
    "s_r2": 1_000.0,
    "s_rc": 1_000.0,
    "s_re": 1_000.0,
    "s_rl": 1_000.0,
    "s_amplitude": 0.001,   # mV -> V
    "s_frequency": 1_000.0, # kHz -> Hz
}

SPICE_LIMITS = {
    "s_vcc": (1.0, 60.0),
    "s_r1": (0.001, 10_000.0),
    "s_r2": (0.001, 10_000.0),
    "s_rc": (0.001, 10_000.0),
    "s_re": (0.001, 10_000.0),
    "s_rl": (0.001, 10_000.0),
    "s_amplitude": (0.001, 1_000.0),
    "s_frequency": (0.01, 1_000.0),
}

ANALYSIS_MODES = ("dc", "ac", "transient")


def _parse_positive(form, name):
    """Read one required field; reject missing, non-numeric, non-finite, <= 0."""
    raw = form.get(name, "").strip()
    if not raw:
        raise ValueError(f"กรอก {name} ด้วย")
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{name} ต้องเป็นตัวเลข") from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} ต้องเป็นจำนวนจำกัดที่มากกว่า 0")
    return value


def _parse_spice_value(form, name):
    """Validate the displayed value, then convert it once to SI units."""
    value = _parse_positive(form, name) * SPICE_SCALE[name]
    low, high = SPICE_LIMITS[name]
    if not (low <= value / SPICE_SCALE[name] <= high):
        raise ValueError(
            f"{name} ต้องอยู่ระหว่าง {low:g}–{high:g} ตามหน่วยที่แสดงบนฟอร์ม"
        )
    return value


def _sample(items, count=8):
    """Evenly spaced representative rows for the 'parsed points' table."""
    if len(items) <= count:
        return list(items)
    step = (len(items) - 1) / (count - 1)
    return [items[round(i * step)] for i in range(count)]


def _spice_context(values=None, result=None, error=None):
    """Context shared by GET / and POST /simulate."""
    engine = engine_status()
    context = {
        "engine": engine,
        "spice_values": {**SPICE_DEFAULTS, **(values or {})},
        "spice_result": result,
        "spice_error": error,
        "spice_plots": None,
        "model_source": None,
    }
    if result is not None:
        from spice_engine import BJT_MODEL

        context["model_source"] = BJT_MODEL
        if result["mode"] == "ac":
            points = result["values"]["points"]
            magnitude, phase = plots.bode_svg(points)
            context["spice_plots"] = {
                "magnitude": magnitude,
                "phase": phase,
                "sample": _sample(points),
            }
        elif result["mode"] == "transient":
            points = result["values"]["points"]
            context["spice_plots"] = {
                "waveform": plots.waveform_svg(points),
                "sample": _sample(points[int(len(points) * 0.6) :] or points),
            }
    return context


def _mode_urls(values):
    return {key: "/?" + urlencode({"mode": key, **values}) for key in MODE_FIELDS}


@app.route("/", methods=["GET", "POST"])
def index():
    # Both GET (mode links) and POST (calculate) supply the displayed values.
    source = request.form if request.method == "POST" else request.args
    mode = source.get("mode", "divider")
    if request.method == "GET" and mode not in MODE_FIELDS:
        mode = "divider"

    # Raw strings for the form and circuit diagram; missing fields use defaults.
    values = {name: source.get(name, default) for name, default in DEFAULTS.items()}

    error = None
    result = None

    if request.method == "POST":
        if mode not in MODE_FIELDS:
            error = f"ไม่รู้จักโหมด {mode!r} กรุณาเลือกวงจรใหม่"
        else:
            try:
                names = ("vcc", "rc", "beta", "vbe", *MODE_FIELDS[mode])
                parsed = {
                    name: _parse_positive(source, name) * SCALE_TO_OHMS[name]
                    for name in names
                }
                result = CALCULATORS[mode](
                    parsed["vcc"],
                    parsed["rc"],
                    parsed["beta"],
                    parsed["vbe"],
                    *(parsed[name] for name in MODE_FIELDS[mode]),
                )
            except ValueError as exc:
                error = str(exc)
            except ZeroDivisionError:
                error = "ตัวหารเป็นศูนย์ กรุณาตรวจค่าที่กรอก"

        # Lab 02 extras (IB, IE, VTH, RTH, region) are appended to the mode
        # links so the URL itself carries the values from last week's app.
        if result is not None and mode == "divider":
            values.update({
                "ib": f"{result['ib_ma']:.6f}",
                "ie": f"{result['ie_ma']:.6f}",
                "vth": f"{result['vth_v']:.6f}",
                "rth": f"{result['rth_kohm']:.6f}",
                "region": result["region"],
            })

    return render_template(
        "index.html",
        mode=mode,
        modes=MODE_FIELDS,
        error=error,
        result=result,
        values=values,
        mode_urls=_mode_urls(values),
        defaults=DEFAULTS,
        **_spice_context(source),
    )


@app.route("/simulate", methods=["POST"])
def simulate():
    """Run one real ngspice analysis for the CE voltage-divider reference."""
    source = request.form
    analysis = source.get("analysis", "dc")
    spice_values = {name: source.get(name, default) for name, default in SPICE_DEFAULTS.items()}
    values = {name: source.get(name, default) for name, default in DEFAULTS.items()}
    mode = source.get("mode", "divider")
    if mode not in MODE_FIELDS:
        mode = "divider"

    spice_result = None
    error = None
    try:
        if analysis not in ANALYSIS_MODES:
            raise ValueError(f"ไม่รู้จักโหมดวิเคราะห์ {analysis!r}")
        field_to_argument = {
            "s_vcc": "vcc",
            "s_r1": "r1",
            "s_r2": "r2",
            "s_rc": "rc",
            "s_re": "re",
            "s_rl": "rl",
            "s_amplitude": "amplitude",
            "s_frequency": "frequency",
        }
        params = CircuitParams(
            **{
                field_to_argument[field]: _parse_spice_value(source, field)
                for field in SPICE_SCALE
            }
        )
        spice_result = run_simulation(params, analysis)
        if analysis == "dc":
            # Independent Lab 3 approximation, clearly labelled in the UI.
            spice_result["analytical"] = dc_bias.voltage_divider_bias(
                params.vcc, params.rc, 100.0, 0.70, params.r1, params.r2, params.re
            )
    except (ValueError, SimulationError) as exc:
        error = str(exc)

    return render_template(
        "index.html",
        mode=mode,
        modes=MODE_FIELDS,
        error=None,
        result=None,
        values=values,
        mode_urls=_mode_urls(values),
        defaults=DEFAULTS,
        **_spice_context(spice_values, spice_result, error),
    )


if __name__ == "__main__":
    app.run(debug=True)
