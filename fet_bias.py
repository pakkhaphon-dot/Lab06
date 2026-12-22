"""FET DC bias / Q-point calculations for Lab 06.

Units convention (matches the assignment):
- Voltages: V
- Currents: mA
- Resistances: kOhm
- K: mA/V^2

This keeps V = mA * kOhm consistent throughout.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Optional

CASES = {
    "EE01": {"device": "jfet", "bias": "fixed", "label": "JFET Fixed Bias"},
    "EE02": {"device": "jfet", "bias": "self", "label": "JFET Self-Bias"},
    "EE03": {"device": "jfet", "bias": "divider", "label": "JFET Voltage-Divider Bias"},
    "EE04": {"device": "dmos", "bias": "fixed", "label": "d-MOSFET Fixed Bias"},
    "EE05": {"device": "dmos", "bias": "self", "label": "d-MOSFET Self-Bias"},
    "EE06": {"device": "dmos", "bias": "divider", "label": "d-MOSFET Voltage-Divider Bias"},
    "EE07": {"device": "emos", "bias": "fixed", "label": "e-MOSFET Fixed Bias"},
    "EE08": {"device": "emos", "bias": "divider", "label": "e-MOSFET Voltage-Divider Bias"},
    "EE09": {"device": "emos", "bias": "feedback", "label": "e-MOSFET Drain-Feedback Bias"},
}

DEVICE_NAMES = {"jfet": "N-channel JFET", "dmos": "N-channel d-MOSFET", "emos": "N-channel e-MOSFET"}
BIAS_NAMES = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}


def _isfinite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _shockley_id(vgs, idss, vp):
    # ID = IDSS * (1 - VGS/VP)^2
    return idss * (1.0 - (vgs / vp)) ** 2


def _emos_id(vgs, vt, k):
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def _solve_quadratic(a, b, c):
    # returns list of real roots
    if abs(a) < 1e-15:
        if abs(b) < 1e-15:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if disc < 0:
        disc = 0.0
    s = math.sqrt(disc)
    return [(-b - s) / (2 * a), (-b + s) / (2 * a)]


def _node_voltages(vdd, id_ma, rd_k, rs_k):
    vs = id_ma * rs_k
    vd = vdd - id_ma * rd_k
    vds = vdd - id_ma * (rd_k + rs_k)
    return vs, vd, vds


def _status(ok, reasons):
    if ok:
        return "MODEL_VALID (Saturation / active model assumption holds)"
    return "NOT VALID: " + "; ".join(reasons)


def _base_result(case, params):
    meta = CASES[case]
    return {
        "case": case,
        "case_label": meta["label"],
        "device": meta["device"],
        "device_name": DEVICE_NAMES[meta["device"]],
        "bias": meta["bias"],
        "bias_name": BIAS_NAMES[meta["bias"]],
        "params": params,
    }


def _check_common(vdd, rd, rs, r1=None, r2=None, rg=None):
    errs = []
    for name, val in [("VDD", vdd), ("RD", rd), ("RS", rs)]:
        if not _isfinite(val):
            errs.append(f"{name} ไม่ใช่ตัวเลขที่ถูกต้อง")
        elif name == "VDD" and val <= 0:
            errs.append("VDD ต้องมากกว่า 0")
        elif name in ("RD", "RS") and val < 0:
            errs.append(f"{name} ต้องไม่ติดลบ")
    for name, val in [("R1", r1), ("R2", r2), ("RG", rg)]:
        if val is None:
            continue
        if not _isfinite(val) or val <= 0:
            errs.append(f"{name} ต้องมากกว่า 0")
    return errs


def _pick_root(roots, predicate, prefer=None):
    valid = [r for r in roots if predicate(r)]
    if not valid:
        return None, roots
    if prefer == "max":
        return max(valid), roots
    if prefer == "min":
        return min(valid), roots
    # default: closest to middle / smallest magnitude VGS? pick the one giving moderate ID
    return valid[0] if len(valid) == 1 else min(valid, key=lambda x: abs(x)), roots


def analyze(case: str, inputs: dict) -> dict:
    if case not in CASES:
        return {"ok": False, "error": f"ไม่รู้จักกรณี {case}", "case": case}

    meta = CASES[case]
    device = meta["device"]
    bias = meta["bias"]
    # normalize inputs
    p = dict(inputs)
    result = _base_result(case, p)
    result["ok"] = False

    def fail(msg, **extra):
        result["error"] = msg
        result["status"] = "INPUT_INVALID / NO_SOLUTION"
        result["warnings"] = [msg]
        result.update(extra)
        return result

    # read common
    try:
        vdd = float(p.get("vdd", 0))
        rd = float(p.get("rd", 0))
        rs = float(p.get("rs", 0))
    except Exception:
        return fail("ค่าพารามิเตอร์บางตัวไม่ใช่ตัวเลข")

    r1 = p.get("r1"); r2 = p.get("r2"); rg = p.get("rg")
    r1 = float(r1) if r1 not in (None, "", False) else None
    r2 = float(r2) if r2 not in (None, "", False) else None
    rg = float(rg) if rg not in (None, "", False) else None

    errs = _check_common(vdd, rd, rs, r1, r2, rg)
    if errs:
        return fail("; ".join(errs))

    warnings = []
    notes = []

    # device params
    if device in ("jfet", "dmos"):
        try:
            idss = float(p.get("idss"))
            vp = float(p.get("vp"))
        except Exception:
            return fail("ต้องระบุ IDSS และ VP ให้ถูกต้อง")
        if not _isfinite(idss) or idss <= 0:
            return fail("IDSS ต้องมากกว่า 0")
        if not _isfinite(vp) or vp >= 0:
            return fail("VP (VGS(off)) ต้องเป็นค่าลบสำหรับ N-channel JFET/d-MOSFET")
        result["device_params"] = {"IDSS_mA": idss, "VP_V": vp}
    else:
        try:
            vt = float(p.get("vt"))
            k = float(p.get("k"))
        except Exception:
            return fail("ต้องระบุ VT และ K ให้ถูกต้อง")
        if not _isfinite(vt) or vt <= 0:
            return fail("VT ต้องมากกว่า 0 สำหรับ e-MOSFET (N-channel enhancement)")
        if not _isfinite(k) or k <= 0:
            return fail("K ต้องมากกว่า 0 (หน่วย mA/V^2)")
        result["device_params"] = {"VT_V": vt, "K_mA_per_V2": k}

    # compute VG and relation
    vg = None
    vg_note = ""
    if bias == "fixed":
        try:
            vg = float(p.get("vg"))
        except Exception:
            return fail("Fixed bias ต้องระบุ VG (หรือ VGG) ให้ถูกต้อง")
        if not _isfinite(vg):
            return fail("VG ไม่ถูกต้อง")
        vg_note = "Fixed bias: ใช้ค่า VG ที่กำหนด (กรณี RS=0 จะได้ VGS=VG)"
    elif bias == "self":
        vg = 0.0
        vg_note = "Self-bias: VG ≈ 0 V (gate อ้างกราวด์ผ่าน RG, IG≈0)"
    elif bias == "divider":
        if r1 is None or r2 is None:
            return fail("Voltage-divider bias ต้องระบุ R1 และ R2")
        vg = vdd * r2 / (r1 + r2)
        vg_note = f"Voltage divider: VG = VDD*R2/(R1+R2) = {vg:.6g} V"
    elif bias == "feedback":
        # drain-gate feedback, source grounded assumed (rs should be 0)
        vg = None
        vg_note = "Drain-feedback: gate ต่อ drain ผ่าน RG (IG≈0) และ source grounded, จึง VG = VD = VGS"

    # solve for VGS/ID
    idq = None
    vgsq = None
    roots_info = []

    if device in ("jfet", "dmos"):
        # Shockley: ID = IDSS*(1 - VGS/VP)^2
        # Bias relation gives VGS = VG - ID*RS (for fixed/self/divider)
        if bias in ("fixed", "self", "divider"):
            # substitute: ID = IDSS*(1 - (VG - ID*RS)/VP)^2
            # Let A = 1 - VG/VP (constant), Bc = RS/VP
            # ID = IDSS*(A + Bc*ID)^2 = IDSS*(A^2 + 2*A*Bc*ID + Bc^2*ID^2)
            A = 1.0 - (vg / vp)
            Bc = rs / vp  # note vp negative
            # IDSS*Bc^2 * ID^2 + (2*IDSS*A*Bc - 1)*ID + IDSS*A^2 = 0
            qa = idss * (Bc * Bc)
            qb = 2.0 * idss * A * Bc - 1.0
            qc = idss * (A * A)
            roots = _solve_quadratic(qa, qb, qc)
            roots_info = roots
            # candidate filter
            def ok_root(idv):
                vgs = vg - idv * rs
                if idv < -1e-9:
                    return False
                if device == "jfet" and vgs > 1e-6:
                    # JFET gate junction should not be forward biased in this model
                    return False
                # also keep within reasonable shockley domain
                if vgs < vp - 1e-6 and idv > 1e-6:
                    # below pinch-off gives ~0 in reality but equation gives positive; reject as non-physical here
                    return False
                # VD must not be wildly below VS? checked later; keep basic
                return True
            # For JFET/dmos, prefer root with VGS between VP and VG+small and ID>=0
            valid = []
            for idv in roots:
                vgs = vg - idv * rs
                if idv < -1e-9:
                    continue
                if device == "jfet" and vgs > 1e-6:
                    continue
                if vgs < vp - 1e-6:
                    continue
                valid.append((idv, vgs))
            if not valid:
                # maybe cutoff case: VGS <= VP
                # check cutoff explicitly
                vgs_cut = vg - 0.0 * rs
                if vgs_cut <= vp + 1e-9:
                    idq, vgsq = 0.0, vgs_cut
                    notes.append("อุปกรณ์อยู่ในภาวะ Cutoff (VGS <= VP) จึง ID ≈ 0")
                else:
                    # no physical root
                    # try relaxed pick (for dmos VGS can be positive etc.)
                    relaxed = []
                    for idv in roots:
                        vgs = vg - idv * rs
                        if idv >= -1e-9:
                            relaxed.append((max(idv,0.0), vgs))
                    if relaxed:
                        # choose the one with smallest |id| that is plausible
                        relaxed.sort(key=lambda t: abs(t[0]))
                        idq, vgsq = relaxed[0]
                        warnings.append("พบรากจากสมการแต่ไม่อยู่ในช่วงที่โมเดล Shockley รับรองอย่างชัดเจน")
                    else:
                        return fail("ไม่พบรากทางฟิสิกส์ที่ใช้ได้จากสมการ Shockley + bias line", roots=roots)
            else:
                # choose root with smaller ID (usually the physical one for self/divider)
                valid.sort(key=lambda t: t[0])
                # for divider/self usually the lower ID root is physical (VGS closer to 0 than extreme)
                idq, vgsq = valid[0]
                if len(valid) > 1:
                    notes.append(f"สมการให้ 2 รากที่เป็นไปได้ทางคณิตศาสตร์; เลือกรากที่สอดคล้องกับช่วงทำงานจริง (ID={idq:.6g} mA, VGS={vgsq:.6g} V)")
        else:
            return fail("รูปแบบไบอัสนี้ไม่รองรับสำหรับอุปกรณ์ชนิดนี้")
    else:
        # e-MOSFET
        if bias == "fixed":
            vgsq = vg - 0.0 * rs  # rs usually 0
            if vgsq <= vt + 1e-9:
                idq = 0.0
                notes.append("VGS <= VT จึงอุปกรณ์อยู่ในภาวะ Cutoff (ID ≈ 0)")
            else:
                idq = _emos_id(vgsq, vt, k)
        elif bias == "divider":
            # VGS = VG - ID*RS, ID = K*(VGS - VT)^2
            # Let x = VGS - VT. Then VGS = VT + x, ID = K*x^2
            # VT + x = VG - K*x^2*RS => K*RS*x^2 + x + (VT - VG) = 0
            qa = k * rs
            qb = 1.0
            qc = vt - vg
            roots = _solve_quadratic(qa, qb, qc)
            roots_info = roots
            candidates = []
            for x in roots:
                vgs = vt + x
                idv = k * x * x if x > 0 else 0.0
                if x <= 1e-9:
                    # cutoff candidate
                    continue
                if idv < -1e-9:
                    continue
                candidates.append((idv, vgs))
            if not candidates:
                # cutoff?
                if vg <= vt + 1e-9:
                    idq, vgsq = 0.0, vg
                    notes.append("VG <= VT (และ/หรือ VGS <= VT) จึงอุปกรณ์อยู่ในภาวะ Cutoff")
                else:
                    # maybe RS=0
                    if abs(rs) < 1e-12:
                        vgsq = vg
                        idq = _emos_id(vgsq, vt, k)
                    else:
                        return fail("ไม่พบรากที่ให้ VGS > VT สำหรับ e-MOSFET divider", roots=roots)
            else:
                # choose root that gives valid VGS (>VT) and reasonable ID; usually smaller x? both may be >VT
                # physical root: VGS should be > VT and <= VG (since VS>=0)
                valid = [(idv, vgs) for idv, vgs in candidates if vgs <= vg + 1e-6 and vgs > vt]
                if valid:
                    # prefer the one with smaller VGS (larger drop across RS)? Actually both can be physical mathematically; pick one consistent
                    # For MOSFET divider, the smaller ID root (closer to VT) is common? Let's pick root giving VDS in range later; choose min ID first
                    valid.sort(key=lambda t: t[0])
                    idq, vgsq = valid[0]
                    if len(valid) > 1:
                        notes.append(f"สมการกำลังสองให้ 2 ราก; เลือกราก ID={idq:.6g} mA, VGS={vgsq:.6g} V (ตรวจ region เพิ่มเติม)")
                else:
                    candidates.sort(key=lambda t: t[0])
                    idq, vgsq = candidates[0]
                    warnings.append("รากที่ได้อยู่นอกช่วงคาดหวังปกติ (ตรวจสอบค่า VG/RS)")
        elif bias == "feedback":
            # Drain-to-gate feedback, source grounded: VGS = VD = VDD - ID*RD
            # ID = K*(VGS - VT)^2, x=VGS-VT => VGS=VT+x
            # VT+x = VDD - K*x^2*RD => K*RD*x^2 + x + (VT - VDD) = 0
            if abs(rs) > 1e-9:
                notes.append("Feedback bias นี้คำนวณแบบ source grounded (RS ควรเป็น 0); จะใช้ RS ที่ระบุในการคำนวณ VS/VDS")
            qa = k * rd
            qb = 1.0
            qc = vt - vdd
            roots = _solve_quadratic(qa, qb, qc)
            roots_info = roots
            candidates = []
            for x in roots:
                if x <= 1e-9:
                    continue
                vgs = vt + x
                idv = k * x * x
                candidates.append((idv, vgs))
            if not candidates:
                if vdd <= vt + 1e-9:
                    idq, vgsq = 0.0, min(vdd, 0.0)
                    notes.append("VDD <= VT ทำให้ไม่สามารถเปิดอุปกรณ์ในแบบจำลองนี้ (Cutoff)")
                else:
                    return fail("ไม่พบรากที่เหมาะสมสำหรับ Drain-feedback bias", roots=roots)
            else:
                # VGS must be <= VDD (since VD = VDD-ID*RD)
                valid = [(idv, vgs) for idv, vgs in candidates if vgs <= vdd + 1e-6]
                pick = valid if valid else candidates
                pick.sort(key=lambda t: t[0])
                idq, vgsq = pick[0]
                if len(pick) > 1:
                    notes.append(f"สมการกำลังสองให้ 2 ราก; เลือกราก ID={idq:.6g} mA, VGS={vgsq:.6g} V")
        else:
            return fail("รูปแบบไบอัสนี้ไม่รองรับสำหรับ e-MOSFET ใน Lab นี้")

    if idq is None or vgsq is None:
        return fail("ไม่สามารถหาจุดทำงานได้")

    # node voltages
    vs, vd, vds = _node_voltages(vdd, idq, rd, rs)
    # For feedback case with RS=0, VG = VD = VGS
    if bias == "feedback":
        vg_calc = vd
    elif bias == "fixed":
        vg_calc = vg
    elif bias == "self":
        vg_calc = 0.0
    else:
        vg_calc = vdd * r2 / (r1 + r2)

    # sanity / model checks
    model_ok = True
    reasons = []
    if idq < -1e-6:
        model_ok = False
        reasons.append("ID ติดลบ (ไม่เป็นไปตามฟิสิกส์)")
    if abs(idq) <= 1e-9:
        # cutoff
        if device in ("jfet", "dmos"):
            if vgsq <= vp + 1e-9:
                notes.append("สถานะ: Cutoff (VGS <= VP)")
        else:
            if vgsq <= vt + 1e-9:
                notes.append("สถานะ: Cutoff (VGS <= VT)")
    # region checks
    if device in ("jfet", "dmos"):
        vds_sat_min = vgsq - vp  # VDS >= VGS - VP
        result["vds_saturation_min"] = vds_sat_min
        if vgsq > 0 and device == "jfet":
            model_ok = False
            reasons.append("JFET N-channel ไม่ควรทำงานที่ VGS > 0 (gate junction forward bias)")
        if vgsq < vp - 1e-6 and idq > 1e-6:
            model_ok = False
            reasons.append("VGS ต่ำกว่า VP แต่ได้ ID > 0 (อยู่นอกช่วง Shockley ที่สมเหตุสมผล)")
        if idq > 1e-9 and vds < vds_sat_min - 1e-6:
            model_ok = False
            reasons.append(f"VDS={vds:.4g} V < VGS-VP={vds_sat_min:.4g} V (ไม่อยู่ใน saturation region ของ Shockley model)")
        if vds < -1e-6:
            model_ok = False
            reasons.append("VDS ติดลบ (จุดทำงานไม่สมเหตุสมผล)")
    else:
        vds_sat_min = vgsq - vt if vgsq > vt else 0.0
        result["vds_saturation_min"] = vds_sat_min
        if vgsq <= vt + 1e-9:
            # cutoff is a valid modeled state but not an active Q-point
            if idq > 1e-6:
                model_ok = False
                reasons.append("VGS <= VT แต่ได้ ID > 0 (ขัดแย้ง)")
            else:
                notes.append("Cutoff: ใช้โมเดลได้แต่ไม่มีการนำกระแส (ID≈0)")
                # cutoff is acceptable as a reported state
        else:
            if vds < vds_sat_min - 1e-6:
                model_ok = False
                reasons.append(f"VDS={vds:.4g} V < VGS-VT={vds_sat_min:.4g} V (อยู่นอก saturation ตามสมมติฐาน square-law)")
            if vds < -1e-6:
                model_ok = False
                reasons.append("VDS ติดลบ (จุดทำงานไม่สมเหตุสมผล)")

    if idq > idss + 1e-6 if device in ("jfet","dmos") else False:
        warnings.append("ID มากกว่า IDSS (ควรตรวจสอบพารามิเตอร์/โมเดล)")

    status = _status(model_ok and not (abs(idq) <= 1e-9 and (("Cutoff" in " ".join(notes)) or (device=='emos' and vgsq <= vt+1e-9))), reasons)
    # refine status label for cutoff
    is_cutoff = abs(idq) <= 1e-9 and ((device in ('jfet','dmos') and vgsq <= vp + 1e-9) or (device=='emos' and vgsq <= vt + 1e-9))
    if is_cutoff:
        status = "CUTOFF (ID ≈ 0) - โมเดลระบุว่าอุปกรณ์ไม่เปิดนำกระแส"
        model_ok = True  # cutoff is a valid outcome to report

    result.update({
        "ok": True,
        "idq_ma": idq,
        "vgsq_v": vgsq,
        "vdsq_v": vds,
        "vg_v": vg_calc,
        "vs_v": vs,
        "vd_v": vd,
        "status": status,
        "model_valid": model_ok,
        "is_cutoff": is_cutoff,
        "warnings": warnings,
        "notes": notes,
        "vg_note": vg_note,
        "roots": roots_info,
        "equations": _equations_text(device, bias),
    })
    return result


def _equations_text(device, bias):
    eq = []
    if device in ("jfet", "dmos"):
        eq.append("Shockley: ID = IDSS * (1 - VGS/VP)^2")
    else:
        eq.append("Square-law: ID = K * (VGS - VT)^2  (เมื่อ VGS > VT)")
        eq.append("Cutoff: VGS <= VT => ID = 0")
    if bias == "fixed":
        eq.append("Fixed bias: VGS = VG - ID*RS (ถ้า RS=0 แล้ว VGS=VG)")
    elif bias == "self":
        eq.append("Self-bias: VG=0, VGS = -ID*RS")
    elif bias == "divider":
        eq.append("Divider: VG = VDD*R2/(R1+R2), VGS = VG - ID*RS")
    elif bias == "feedback":
        eq.append("Drain-feedback (source grounded): VGS = VD = VDD - ID*RD")
    eq.append("Load line: VDS = VDD - ID*(RD + RS)")
    return eq


def transfer_curve(device, params, vgs_min=None, vgs_max=None, points=200):
    xs = []
    ys = []
    if device in ("jfet", "dmos"):
        idss = float(params["idss"]); vp = float(params["vp"])
        lo = vp if vgs_min is None else vgs_min
        hi = 0.0 if vgs_max is None else vgs_max
        if device == "dmos":
            hi = max(hi, abs(vp) * 0.6)  # show positive VGS region too
        if lo >= hi:
            lo, hi = vp, hi
        for i in range(points+1):
            vgs = lo + (hi-lo)*i/points
            idv = _shockley_id(vgs, idss, vp)
            if idv < 0: idv = 0.0
            # for jfet, curve above VGS>0 not typical but equation gives it; clamp display
            xs.append(vgs); ys.append(idv)
    else:
        vt = float(params["vt"]); k = float(params["k"])
        lo = 0.0 if vgs_min is None else vgs_min
        hi = vt + 5.0 if vgs_max is None else vgs_max
        if hi <= lo: hi = lo + 5
        for i in range(points+1):
            vgs = lo + (hi-lo)*i/points
            xs.append(vgs); ys.append(_emos_id(vgs, vt, k))
    return xs, ys


def bias_line(bias, params, vgs_values):
    # returns ID values (mA) for given VGS values using circuit relation ID = f(VGS)
    ids = []
    vdd = float(params.get("vdd", 0))
    rs = float(params.get("rs", 0))
    rd = float(params.get("rd", 0))
    r1 = params.get("r1"); r2 = params.get("r2")
    if bias == "fixed":
        vg = float(params.get("vg", 0))
        # VGS = VG - ID*RS => ID = (VG - VGS)/RS (if RS>0) else vertical line (handled separately)
        for vgs in vgs_values:
            if abs(rs) < 1e-12:
                ids.append(None)  # vertical line at VGS=VG
            else:
                ids.append((vg - vgs) / rs)
    elif bias == "self":
        # VGS = -ID*RS => ID = -VGS/RS
        for vgs in vgs_values:
            if abs(rs) < 1e-12:
                ids.append(None)
            else:
                ids.append((-vgs) / rs)
    elif bias == "divider":
        r1 = float(r1); r2 = float(r2)
        vg = vdd * r2/(r1+r2)
        for vgs in vgs_values:
            if abs(rs) < 1e-12:
                ids.append(None)
            else:
                ids.append((vg - vgs) / rs)
    elif bias == "feedback":
        # VGS = VDD - ID*RD => ID = (VDD - VGS)/RD
        for vgs in vgs_values:
            if abs(rd) < 1e-12:
                ids.append(None)
            else:
                ids.append((vdd - vgs) / rd)
    return ids


def load_line(params, vds_max=None, points=200):
    vdd = float(params.get("vdd", 0))
    rd = float(params.get("rd", 0))
    rs = float(params.get("rs", 0))
    rtotal = rd + rs
    if vds_max is None:
        vds_max = max(vdd, 1.0)
    xs = []
    ys = []
    for i in range(points+1):
        vds = vds_max * i / points
        if abs(rtotal) < 1e-12:
            idv = 0.0
        else:
            idv = (vdd - vds) / rtotal
        xs.append(vds); ys.append(idv)
    return xs, ys
