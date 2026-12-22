"""Lab 06 - FET Bias & Q-Point Analyzer (Flask)."""
from __future__ import annotations
import math
from flask import Flask, render_template, request

import fet_bias
import fet_plots

app = Flask(__name__)

# Reference defaults per case (from assignment + reasonable picks for EE01/EE05)
CASE_DEFAULTS = {
    "EE01": {"vdd":15,"rd":2,"rs":0,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":-2,"r1":100,"r2":100},
    "EE02": {"vdd":15,"rd":2,"rs":1,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":0,"r1":100,"r2":100},
    "EE03": {"vdd":15,"rd":1,"rs":1,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":0,"r1":400,"r2":100},
    "EE04": {"vdd":15,"rd":0.5,"rs":0,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":1,"r1":100,"r2":100},
    "EE05": {"vdd":15,"rd":2,"rs":1,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":0,"r1":100,"r2":100},
    "EE06": {"vdd":15,"rd":0.5,"rs":0.2,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":0,"r1":400,"r2":100},
    "EE07": {"vdd":15,"rd":2,"rs":0,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":4,"r1":100,"r2":100},
    "EE08": {"vdd":15,"rd":2,"rs":0.5,"rg":1000,"idss":8,"vp":-4,"vt":2,"k":0.5,"vg":0,"r1":200,"r2":100},
    "EE09": {"vdd":12,"rd":2,"rs":0,"rg":10000,"idss":8,"vp":-4,"vt":2,"k":1,"vg":0,"r1":100,"r2":100},
}

FIELD_LABELS = {
    "vdd": ("VDD (V)", "แหล่งจ่าย Drain"),
    "vg": ("VG / VGG (V)", "แรงดัน Gate bias (Fixed bias)"),
    "rd": ("RD (kΩ)", "ตัวต้านทาน Drain"),
    "rs": ("RS (kΩ)", "ตัวต้านทาน Source"),
    "rg": ("RG (MΩ)", "ตัวต้านทาน Gate (เพื่อ DC, IG≈0)"),
    "r1": ("R1 (kΩ)", "ตัวแบ่งแรงดันด้านบน"),
    "r2": ("R2 (kΩ)", "ตัวแบ่งแรงดันด้านล่าง"),
    "idss": ("IDSS (mA)", "กระแส Drain เมื่อ VGS=0"),
    "vp": ("VP = VGS(off) (V)", "แรงดัน pinch-off (ค่าลบ)"),
    "vt": ("VT / VGS(th) (V)", "Threshold voltage"),
    "k": ("K (mA/V²)", "ค่าคงที่อุปกรณ์"),
}

def fields_for_case(case):
    meta = fet_bias.CASES[case]
    device = meta["device"]
    bias = meta["bias"]
    fields = ["vdd"]
    if bias == "fixed":
        fields.append("vg")
    if bias == "divider":
        fields += ["r1","r2"]
    fields += ["rd","rs"]
    # RG shown as info/optional for most (dc ideal), include for completeness
    fields.append("rg")
    if device in ("jfet","dmos"):
        fields += ["idss","vp"]
    else:
        fields += ["vt","k"]
    return fields


def parse_inputs(form, case):
    raw = {}
    defaults = CASE_DEFAULTS[case]
    for key in ["vdd","vg","rd","rs","rg","r1","r2","idss","vp","vt","k"]:
        val = form.get(key, "")
        if val is None or str(val).strip() == "":
            # use default only if field relevant? keep raw for display
            raw[key] = str(defaults.get(key, ""))
        else:
            raw[key] = str(val).strip()
    # numeric
    nums = {}
    for key, val in raw.items():
        try:
            nums[key] = float(val)
        except Exception:
            nums[key] = None
    return raw, nums


@app.route("/", methods=["GET","POST"])
def index():
    case = request.values.get("case", "EE02")
    if case not in fet_bias.CASES:
        case = "EE02"
    meta = fet_bias.CASES[case]
    defaults = CASE_DEFAULTS[case]
    raw = {k: str(v) for k,v in defaults.items()}
    result = None
    error = None
    transfer_svg = None
    loadline_svg = None

    if request.method == "POST":
        action = request.form.get("action","analyze")
        if action == "load_defaults":
            # keep defaults
            pass
        else:
            raw, nums = parse_inputs(request.form, case)
            # build params for analysis
            params = {}
            for k in ["vdd","vg","rd","rs","rg","r1","r2","idss","vp","vt","k"]:
                if nums.get(k) is not None:
                    params[k] = nums[k]
            # RG is in MOhm in UI, but DC ideal gate current -> doesn't enter equations; keep as display only
            # but keep rs/rd/r1/r2 in kOhm (consistent)
            result = fet_bias.analyze(case, params)
            if not result.get("ok"):
                error = result.get("error")
            # build plots
            plot_params = dict(params)
            plot_params["bias_type"] = meta["bias"]
            try:
                transfer_svg = fet_plots.plot_transfer_bias(meta["device"], plot_params, result)
                loadline_svg = fet_plots.plot_load_line(plot_params, result)
            except Exception as e:
                # don't crash UI
                error = (error + " | " if error else "") + f"Plot error: {e}"
    else:
        # GET: show defaults and auto-calc
        params = dict(defaults)
        result = fet_bias.analyze(case, params)
        plot_params = dict(params)
        plot_params["bias_type"] = meta["bias"]
        transfer_svg = fet_plots.plot_transfer_bias(meta["device"], plot_params, result)
        loadline_svg = fet_plots.plot_load_line(plot_params, result)

    # also handle POST load defaults (recalc with defaults)
    if request.method == "POST" and request.form.get("action") == "load_defaults":
        raw = {k: str(v) for k,v in defaults.items()}
        params = dict(defaults)
        result = fet_bias.analyze(case, params)
        plot_params = dict(params)
        plot_params["bias_type"] = meta["bias"]
        transfer_svg = fet_plots.plot_transfer_bias(meta["device"], plot_params, result)
        loadline_svg = fet_plots.plot_load_line(plot_params, result)
        error = None

    # on POST analyze, ensure raw includes submitted values for display
    if request.method == "POST" and request.form.get("action") != "load_defaults":
        for k in defaults.keys():
            if request.form.get(k) is not None and str(request.form.get(k)).strip() != "":
                raw[k] = str(request.form.get(k)).strip()

    fields = fields_for_case(case)
    field_meta = {k: FIELD_LABELS[k] for k in fields}

    circuit_svg = None
    try:
        plot_params = dict(raw)
        # ensure numeric strings are usable
        for k in ["vdd","vg","rd","rs","rg","r1","r2","idss","vp","vt","k"]:
            try:
                plot_params[k] = float(raw.get(k, defaults.get(k, 0)))
            except Exception:
                plot_params[k] = defaults.get(k, 0)
        circuit_svg = fet_plots.circuit_svg(meta["device"], meta["bias"], plot_params, result)
    except Exception:
        circuit_svg = None

    return render_template(
        "index.html",
        cases=fet_bias.CASES,
        case=case,
        meta=meta,
        fields=fields,
        field_meta=field_meta,
        raw=raw,
        result=result,
        error=error,
        transfer_svg=transfer_svg,
        loadline_svg=loadline_svg,
        circuit_svg=circuit_svg,
        defaults=defaults,
    )


if __name__ == "__main__":
    app.run(debug=True)
