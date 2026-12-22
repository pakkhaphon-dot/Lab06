"""SVG plots for Lab 06 FET Q-point analysis (no external deps)."""
from __future__ import annotations
import math

_FONT = 'font-family="Tahoma,Arial,sans-serif"'


def _nice_max(v):
    if v <= 0:
        return 1.0
    p = 10 ** math.floor(math.log10(v))
    for m in [1, 2, 2.5, 4, 5, 8, 10]:
        if m * p >= v:
            return m * p
    return 10 * p


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def plot_transfer_bias(device, params, result, width=720, height=420):
    """Transfer characteristic + bias line + Q point. x=VGS(V), y=ID(mA)."""
    # determine ranges
    idss = float(params.get("idss", 0) or 0)
    vp = float(params.get("vp", -4) or -4)
    vt = float(params.get("vt", 2) or 2)
    k = float(params.get("k", 1) or 1)
    vdd = float(params.get("vdd", 10) or 10)
    vg = result.get("vg_v", 0) if result else 0
    vgsq = result.get("vgsq_v") if result else None
    idq = result.get("idq_ma") if result else None

    if device in ("jfet", "dmos"):
        x_min = min(vp * 1.1, -1)
        x_max = max(1.0, abs(vp) * 0.6) if device == "dmos" else max(0.5, abs(vp)*0.1)
        if vgsq is not None:
            x_min = min(x_min, vgsq - 1)
            x_max = max(x_max, vgsq + 1)
        y_max = max(idss * 1.25, 1.0)
    else:
        x_min = min(0.0, vt - 1)
        x_max = max(vt + 5, (vg or 0) + 2, (vgsq or 0) + 2)
        y_max = max(k * ((x_max - vt) ** 2) * 0.6, idq * 1.5 if idq else 1, 5)
    if idq is not None:
        y_max = max(y_max, idq * 1.4)
    y_max = _nice_max(y_max)

    # margins
    ml, mr, mt, mb = 70, 30, 40, 55
    pw, ph = width - ml - mr, height - mt - mb

    def sx(x):
        return ml + (x - x_min) / (x_max - x_min) * pw
    def sy(y):
        return mt + ph - (y - 0) / (y_max - 0) * ph

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Transfer curve and bias line graph">']
    parts.append(f'<rect width="{width}" height="{height}" fill="#fbfdfe"/>')
    parts.append(f'<text x="{width/2}" y="22" {_FONT} font-size="14" font-weight="700" fill="#103658" text-anchor="middle">Transfer Characteristic + Bias Line (Q-point)</text>')

    # grid and axes
    # x ticks
    x_range = x_max - x_min
    x_step = _nice_step(x_range)
    x0 = math.ceil(x_min / x_step) * x_step
    # y ticks
    y_step = _nice_step(y_max)
    for t in frange(0, y_max + y_step*0.5, y_step):
        y = sy(t)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#e3ecef"/>')
        parts.append(f'<text x="{ml-8}" y="{y+4:.1f}" {_FONT} font-size="11" fill="#486275" text-anchor="end">{fmt_num(t)}</text>')
    t = x0
    while t <= x_max + x_step*0.5:
        x = sx(t)
        if ml <= x <= ml+pw:
            parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ph}" stroke="#edf2f5"/>')
            parts.append(f'<text x="{x:.1f}" y="{mt+ph+18}" {_FONT} font-size="11" fill="#486275" text-anchor="middle">{fmt_num(t)}</text>')
        t += x_step

    # axes lines
    parts.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#7a96a8" stroke-width="1.5"/>')
    parts.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#7a96a8" stroke-width="1.5"/>')
    # zero line for VGS if in range
    if x_min <= 0 <= x_max:
        xz = sx(0)
        parts.append(f'<line x1="{xz:.1f}" y1="{mt}" x2="{xz:.1f}" y2="{mt+ph}" stroke="#9ab0bf" stroke-width="1" stroke-dasharray="4 4"/>')

    # transfer curve
    curve_pts = []
    n = 240
    for i in range(n+1):
        vgs = x_min + (x_max-x_min)*i/n
        if device in ("jfet","dmos"):
            idv = float(params.get("idss",0)) * (1 - vgs/float(params.get("vp",-1)))**2
            if device == "jfet" and vgs > 0:
                # show as dashed? still compute but mark; clamp not needed
                pass
        else:
            vt = float(params.get("vt",2)); k = float(params.get("k",1))
            idv = k*(vgs-vt)**2 if vgs > vt else 0.0
        if idv < 0: idv = 0
        if idv <= y_max*1.2:
            curve_pts.append((vgs, idv))
    # clip to y_max
    path = []
    for vgs,idv in curve_pts:
        yy = min(idv, y_max)
        path.append(f"{sx(vgs):.1f},{sy(yy):.1f}")
    if path:
        parts.append(f'<polyline points="{" ".join(path)}" fill="none" stroke="#087d87" stroke-width="2.8"/>')

    # bias line
    bias = params.get("bias_type") or result.get("bias") or ""
    rs = float(params.get("rs",0) or 0)
    rd = float(params.get("rd",0) or 0)
    # determine bias line
    if bias in ("fixed","self","divider"):
        if abs(rs) < 1e-12:
            # vertical line at VGS = VG
            vg_line = float(params.get("vg", 0) or 0) if bias=="fixed" else (0.0 if bias=="self" else vdd*float(params.get("r2",1))/(float(params.get("r1",1))+float(params.get("r2",1))))
            if x_min <= vg_line <= x_max:
                parts.append(f'<line x1="{sx(vg_line):.1f}" y1="{mt}" x2="{sx(vg_line):.1f}" y2="{mt+ph}" stroke="#b8602c" stroke-width="2.5"/>')
        else:
            bpts = []
            for i in range(n+1):
                vgs = x_min + (x_max-x_min)*i/n
                if bias == "fixed":
                    vg_line = float(params.get("vg",0) or 0)
                    idv = (vg_line - vgs) / rs
                elif bias == "self":
                    idv = (-vgs) / rs
                else:
                    r1=float(params.get("r1",1)); r2=float(params.get("r2",1))
                    vg_line = vdd*r2/(r1+r2)
                    idv = (vg_line - vgs) / rs
                if -0.2*y_max <= idv <= y_max*1.1:
                    bpts.append(f"{sx(vgs):.1f},{sy(max(0,min(y_max,idv))):.1f}")
            if bpts:
                parts.append(f'<polyline points="{" ".join(bpts)}" fill="none" stroke="#b8602c" stroke-width="2.5"/>')
    elif bias == "feedback":
        if abs(rd) < 1e-12:
            pass
        else:
            bpts=[]
            for i in range(n+1):
                vgs = x_min + (x_max-x_min)*i/n
                idv = (vdd - vgs)/rd
                if -0.2*y_max <= idv <= y_max*1.1:
                    bpts.append(f"{sx(vgs):.1f},{sy(max(0,min(y_max,idv))):.1f}")
            if bpts:
                parts.append(f'<polyline points="{" ".join(bpts)}" fill="none" stroke="#b8602c" stroke-width="2.5"/>')

    # Q point
    if vgsq is not None and idq is not None and math.isfinite(vgsq) and math.isfinite(idq):
        if x_min <= vgsq <= x_max and 0 <= idq <= y_max:
            qx, qy = sx(vgsq), sy(idq)
            parts.append(f'<line x1="{qx:.1f}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{sy(0):.1f}" stroke="#7a96a8" stroke-dasharray="5 4"/>')
            parts.append(f'<line x1="{sx(x_min):.1f}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{qy:.1f}" stroke="#7a96a8" stroke-dasharray="5 4"/>')
            parts.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="5.5" fill="#103658" stroke="#fff" stroke-width="2"/>')
            parts.append(f'<text x="{qx+8:.1f}" y="{qy-10:.1f}" {_FONT} font-size="12" font-weight="700" fill="#103658">Q ({fmt_num(vgsq)} V, {fmt_num(idq)} mA)</text>')

    # labels
    parts.append(f'<text x="{ml+pw/2}" y="{height-8}" {_FONT} font-size="12" fill="#486275" text-anchor="middle">VGS (V)</text>')
    parts.append(f'<text x="16" y="{mt+ph/2}" {_FONT} font-size="12" fill="#486275" transform="rotate(-90 16 {mt+ph/2})" text-anchor="middle">ID (mA)</text>')
    # legend
    parts.append(f'<line x1="{ml+10}" y1="{mt+10}" x2="{ml+35}" y2="{mt+10}" stroke="#087d87" stroke-width="2.8"/>')
    parts.append(f'<text x="{ml+40}" y="{mt+14}" {_FONT} font-size="11" fill="#486275">Transfer curve</text>')
    parts.append(f'<line x1="{ml+150}" y1="{mt+10}" x2="{ml+175}" y2="{mt+10}" stroke="#b8602c" stroke-width="2.5"/>')
    parts.append(f'<text x="{ml+180}" y="{mt+14}" {_FONT} font-size="11" fill="#486275">Bias line</text>')
    parts.append('</svg>')
    return ''.join(parts)


def plot_load_line(params, result, width=720, height=420):
    """DC Drain Load Line on VDS-ID axes with Q point."""
    vdd = float(params.get("vdd", 10) or 10)
    rd = float(params.get("rd", 1) or 1)
    rs = float(params.get("rs", 0) or 0)
    rtotal = rd + rs
    idq = result.get("idq_ma") if result else None
    vdsq = result.get("vdsq_v") if result else None

    x_max = max(vdd * 1.1, 1.0)
    if vdsq is not None: x_max = max(x_max, vdsq*1.2, vdd*1.05)
    x_max = _nice_max(x_max)
    id_sat = (vdd / rtotal) if rtotal > 1e-12 else (idq*1.5 if idq else 10)
    y_max = max(id_sat * 1.2, 1.0)
    if idq is not None: y_max = max(y_max, idq*1.4)
    y_max = _nice_max(y_max)

    ml,mr,mt,mb = 70,30,40,55
    pw,ph = width-ml-mr, height-mt-mb
    def sx(x): return ml + (x-0)/(x_max-0)*pw
    def sy(y): return mt + ph - (y-0)/(y_max-0)*ph

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="DC drain load line graph">']
    parts.append(f'<rect width="{width}" height="{height}" fill="#fbfdfe"/>')
    parts.append(f'<text x="{width/2}" y="22" {_FONT} font-size="14" font-weight="700" fill="#103658" text-anchor="middle">DC Drain Load Line + Q-point</text>')

    y_step = _nice_step(y_max)
    for t in frange(0, y_max + y_step*0.5, y_step):
        y = sy(t)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#e3ecef"/>')
        parts.append(f'<text x="{ml-8}" y="{y+4:.1f}" {_FONT} font-size="11" fill="#486275" text-anchor="end">{fmt_num(t)}</text>')
    x_step = _nice_step(x_max)
    for t in frange(0, x_max + x_step*0.5, x_step):
        x = sx(t)
        if x <= ml+pw+1:
            parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ph}" stroke="#edf2f5"/>')
            parts.append(f'<text x="{x:.1f}" y="{mt+ph+18}" {_FONT} font-size="11" fill="#486275" text-anchor="middle">{fmt_num(t)}</text>')

    parts.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#7a96a8" stroke-width="1.5"/>')
    parts.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#7a96a8" stroke-width="1.5"/>')

    # load line: VDS = VDD - ID*Rtotal => ID = (VDD - VDS)/Rtotal
    if rtotal > 1e-12:
        # endpoints: (0, VDD/Rtotal) and (VDD, 0)
        y0 = vdd/rtotal
        x1 = vdd
        # clip
        p1 = (0, min(y0, y_max))
        p2 = (min(x1, x_max), max(0, (vdd-min(x1,x_max))/rtotal))
        # better: compute clipped line
        pts = []
        for i in range(201):
            vds = x_max*i/200
            idv = (vdd - vds)/rtotal
            if -0.1*y_max <= idv <= y_max*1.05:
                pts.append(f"{sx(max(0,vds)):.1f},{sy(max(0,min(y_max,idv))):.1f}")
        if pts:
            parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#4a6c9f" stroke-width="2.8"/>')
        # mark intercepts
        if y0 <= y_max:
            parts.append(f'<circle cx="{sx(0):.1f}" cy="{sy(y0):.1f}" r="3.5" fill="#4a6c9f"/>')
            parts.append(f'<text x="{sx(0)+6:.1f}" y="{sy(y0)-6:.1f}" {_FONT} font-size="10" fill="#4a6c9f">ID=VDD/(RD+RS)={fmt_num(y0)} mA</text>')
        if x1 <= x_max:
            parts.append(f'<circle cx="{sx(x1):.1f}" cy="{sy(0):.1f}" r="3.5" fill="#4a6c9f"/>')
            parts.append(f'<text x="{sx(x1)-4:.1f}" y="{sy(0)-8:.1f}" {_FONT} font-size="10" fill="#4a6c9f" text-anchor="end">VDD={fmt_num(x1)}V</text>')

    # Q point
    if vdsq is not None and idq is not None and math.isfinite(vdsq) and math.isfinite(idq):
        if 0 <= vdsq <= x_max and 0 <= idq <= y_max:
            qx,qy = sx(vdsq), sy(idq)
            parts.append(f'<line x1="{qx:.1f}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{sy(0):.1f}" stroke="#7a96a8" stroke-dasharray="5 4"/>')
            parts.append(f'<line x1="{ml}" y1="{qy:.1f}" x2="{qx:.1f}" y2="{qy:.1f}" stroke="#7a96a8" stroke-dasharray="5 4"/>')
            parts.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="5.5" fill="#103658" stroke="#fff" stroke-width="2"/>')
            parts.append(f'<text x="{qx+8:.1f}" y="{qy-10:.1f}" {_FONT} font-size="12" font-weight="700" fill="#103658">Q ({fmt_num(vdsq)} V, {fmt_num(idq)} mA)</text>')

    parts.append(f'<text x="{ml+pw/2}" y="{height-8}" {_FONT} font-size="12" fill="#486275" text-anchor="middle">VDS (V)</text>')
    parts.append(f'<text x="16" y="{mt+ph/2}" {_FONT} font-size="12" fill="#486275" transform="rotate(-90 16 {mt+ph/2})" text-anchor="middle">ID (mA)</text>')
    parts.append(f'<line x1="{ml+10}" y1="{mt+10}" x2="{ml+35}" y2="{mt+10}" stroke="#4a6c9f" stroke-width="2.8"/>')
    parts.append(f'<text x="{ml+40}" y="{mt+14}" {_FONT} font-size="11" fill="#486275">DC Load Line: VDS = VDD - ID(RD+RS)</text>')
    parts.append('</svg>')
    return ''.join(parts)


def _nice_step(span):
    if span <= 0: return 1
    raw = span / 6
    p = 10 ** math.floor(math.log10(raw))
    for m in [1,2,2.5,5,10]:
        if m*p >= raw: return m*p
    return 10*p

def frange(start, stop, step):
    v = start
    while v <= stop + 1e-9:
        yield v
        v += step

def fmt_num(v):
    if abs(v) >= 100: return f"{v:.0f}"
    if abs(v) >= 10: return f"{v:.1f}".rstrip('0').rstrip('.')
    if abs(v) >= 1: return f"{v:.2f}".rstrip('0').rstrip('.')
    return f"{v:.3f}".rstrip('0').rstrip('.')
def circuit_svg(device, bias, params, result, width=520, height=360):
    # Simple schematic representation (not to scale, but wiring/labels correct)
    d = device
    b = bias
    W,H=width,height
    p=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Circuit schematic">']
    p.append(f'<rect width="{W}" height="{H}" fill="#fbfdfe"/>')
    # styles
    line='stroke="#2f4f63" stroke-width="2" fill="none"'
    thin='stroke="#2f4f63" stroke-width="1.5" fill="none"'
    txt=f'font-family="Tahoma,Arial,sans-serif" font-size="12" fill="#17344b"'
    # coordinates
    xD,xG,xS = 300, 240, 300
    yTop,yD,yG,yS,yBot = 40, 110, 170, 230, 320
    # VDD rail
    p.append(f'<line x1="60" y1="{yTop}" x2="430" y2="{yTop}" {line}/>')
    p.append(f'<text x="245" y="30" {txt} text-anchor="middle" font-weight="700">VDD = {params.get("vdd","?")} V</text>')
    # RD
    p.append(f'<line x1="{xD}" y1="{yTop}" x2="{xD}" y2="{yD-35}" {line}/>')
    p.append(_resistor_v(xD, yD-35, yD-5))
    p.append(f'<text x="{xD+10}" y="{yD-15}" {txt}>RD={params.get("rd","?")}kΩ</text>')
    p.append(f'<line x1="{xD}" y1="{yD-5}" x2="{xD}" y2="{yD+15}" {line}/>')
    # Drain node
    p.append(f'<line x1="{xD}" y1="{yD+15}" x2="{xD}" y2="{yD+30}" {line}/>')
    # FET symbol
    p.append(_fet_symbol(xG, yG, d))
    # connections D/G/S
    p.append(f'<line x1="{xD}" y1="{yD+30}" x2="{xD}" y2="{yG-30}" {line}/>') # drain up
    p.append(f'<line x1="{xD}" y1="{yG-30}" x2="{xD-18}" y2="{yG-30}" {line}/>')
    p.append(f'<line x1="{xD-18}" y1="{yG-30}" x2="{xD-18}" y2="{yG-20}" {line}/>')
    # gate
    p.append(f'<line x1="{xG-50}" y1="{yG}" x2="{xG-30}" y2="{yG}" {line}/>')
    # source
    p.append(f'<line x1="{xD-18}" y1="{yG+20}" x2="{xD-18}" y2="{yG+30}" {line}/>')
    p.append(f'<line x1="{xD-18}" y1="{yG+30}" x2="{xS}" y2="{yG+30}" {line}/>')
    p.append(f'<line x1="{xS}" y1="{yG+30}" x2="{xS}" y2="{yS}" {line}/>')
    # RS to ground (if any) or direct ground
    rs = float(params.get("rs",0) or 0)
    if rs > 0.0001:
        p.append(_resistor_v(xS, yS, yS+40))
        p.append(f'<text x="{xS+10}" y="{yS+25}" {txt}>RS={params.get("rs","?")}kΩ</text>')
        p.append(f'<line x1="{xS}" y1="{yS+40}" x2="{xS}" y2="{yBot}" {line}/>')
    else:
        p.append(f'<line x1="{xS}" y1="{yS}" x2="{xS}" y2="{yBot}" {line}/>')
        p.append(f'<text x="{xS+8}" y="{yS+20}" {txt} font-size="11" fill="#557082">RS=0</text>')
    # ground
    p.append(_ground(xS,yBot))
    # gate bias network
    gate_x = xG-50
    if b == "fixed":
        # VG source connected to gate, gate resistor optional
        p.append(f'<line x1="{gate_x}" y1="{yG}" x2="{gate_x-60}" y2="{yG}" {line}/>')
        p.append(_resistor_v(gate_x-60, yG-50, yG-10))
        p.append(f'<line x1="{gate_x-60}" y1="{yG-10}" x2="{gate_x-60}" y2="{yG}" {line}/>')
        p.append(f'<line x1="{gate_x-60}" y1="{yG-50}" x2="{gate_x-60}" y2="{yG-90}" {line}/>')
        p.append(f'<text x="{gate_x-95}" y="{yG-95}" {txt} font-weight="700">VG={params.get("vg","?")}V</text>')
        p.append(f'<text x="{gate_x-50}" y="{yG-25}" {txt} font-size="11">RG</text>')
        # ground reference for VG
        p.append(f'<line x1="{gate_x-60}" y1="{yG}" x2="{gate_x-60}" y2="{yBot}" {line}/>')
        p.append(_ground(gate_x-60,yBot))
        p.append(f'<text x="{gate_x-55}" y="{yG+15}" {txt} font-size="10" fill="#557082">(gate bias source)</text>')
    elif b == "self":
        p.append(f'<line x1="{gate_x}" y1="{yG}" x2="{gate_x-60}" y2="{yG}" {line}/>')
        p.append(_resistor_v(gate_x-60, yG, yG+40))
        p.append(f'<text x="{gate_x-95}" y="{yG+25}" {txt}>RG</text>')
        p.append(f'<line x1="{gate_x-60}" y1="{yG+40}" x2="{gate_x-60}" y2="{yBot}" {line}/>')
        p.append(_ground(gate_x-60,yBot))
        p.append(f'<text x="{gate_x-95}" y="{yG-8}" {txt} font-size="11" fill="#557082">VG≈0V</text>')
    elif b == "divider":
        # R1 to VDD, R2 to ground at gate node
        p.append(f'<line x1="{gate_x}" y1="{yG}" x2="{gate_x-50}" y2="{yG}" {line}/>')
        p.append(f'<line x1="{gate_x-50}" y1="{yTop}" x2="{gate_x-50}" y2="{yG-55}" {line}/>')
        p.append(_resistor_v(gate_x-50, yG-55, yG-15))
        p.append(f'<text x="{gate_x-90}" y="{yG-30}" {txt}>R1={params.get("r1","?")}k</text>')
        p.append(f'<line x1="{gate_x-50}" y1="{yG-15}" x2="{gate_x-50}" y2="{yG}" {line}/>')
        p.append(_resistor_v(gate_x-50, yG, yG+40))
        p.append(f'<text x="{gate_x-90}" y="{yG+25}" {txt}>R2={params.get("r2","?")}k</text>')
        p.append(f'<line x1="{gate_x-50}" y1="{yG+40}" x2="{gate_x-50}" y2="{yBot}" {line}/>')
        p.append(_ground(gate_x-50,yBot))
        p.append(f'<circle cx="{gate_x-50}" cy="{yG}" r="3" fill="#2f4f63"/>')
    elif b == "feedback":
        # RG from gate to drain node
        p.append(f'<line x1="{gate_x}" y1="{yG}" x2="{gate_x-70}" y2="{yG}" {line}/>')
        p.append(f'<line x1="{gate_x-70}" y1="{yG}" x2="{gate_x-70}" y2="{yD+15}" {line}/>')
        p.append(f'<line x1="{gate_x-70}" y1="{yD+15}" x2="{xD-60}" y2="{yD+15}" {line}/>')
        p.append(_resistor_h(xD-60, xD-20, yD+15))
        p.append(f'<text x="{xD-75}" y="{yD+5}" {txt}>RG</text>')
        p.append(f'<line x1="{xD-20}" y1="{yD+15}" x2="{xD}" y2="{yD+15}" {line}/>')
        p.append(f'<circle cx="{xD}" cy="{yD+15}" r="3" fill="#2f4f63"/>')
        p.append(f'<text x="{gate_x-120}" y="{yG+20}" {txt} font-size="10" fill="#557082">Drain-Gate feedback</text>')

    # node labels
    if result and result.get('ok'):
        p.append(f'<text x="{xD+40}" y="{yD+20}" {txt} fill="#0a6a60">VD={fmt_num(result.get("vd_v",0))}V</text>')
        p.append(f'<text x="{xD+40}" y="{yG+45}" {txt} fill="#0a6a60">VS={fmt_num(result.get("vs_v",0))}V</text>')
        p.append(f'<text x="20" y="{yG-10}" {txt} fill="#0a6a60">VG={fmt_num(result.get("vg_v",0))}V</text>')
    p.append(f'<text x="{xD+40}" y="{yG-10}" {txt} font-size="11">D</text>')
    p.append(f'<text x="{xG-45}" y="{yG-10}" {txt} font-size="11">G</text>')
    p.append(f'<text x="{xD+40}" y="{yG+55}" {txt} font-size="11">S</text>')
    # title
    p.append(f'<text x="{W/2}" y="{H-8}" {txt} text-anchor="middle" fill="#557082">{("JFET" if d=="jfet" else "d-MOSFET" if d=="dmos" else "e-MOSFET")} / {b} bias (schematic)</text>')
    p.append('</svg>')
    return ''.join(p)

def _fet_symbol(xg, yg, device):
    # xg is gate line end at left, channel centered around xg+? 
    p=[]
    line='stroke="#2f4f63" stroke-width="2" fill="none"'
    # channel vertical line
    cx = xg+20
    p.append(f'<line x1="{cx}" y1="{yg-20}" x2="{cx}" y2="{yg+20}" {line}/>')
    # gate plate
    if device == 'jfet':
        p.append(f'<line x1="{cx-8}" y1="{yg-18}" x2="{cx-8}" y2="{yg+18}" {line}/>')
        p.append(f'<line x1="{xg-30}" y1="{yg}" x2="{cx-8}" y2="{yg}" {line}/>')
        # arrow pointing in for n-channel JFET at gate
        p.append(f'<polygon points="{cx-8},{yg} {cx-18},{yg-5} {cx-18},{yg+5}" fill="#2f4f63"/>')
    else:
        # MOSFET: separated gate
        p.append(f'<line x1="{cx-8}" y1="{yg-18}" x2="{cx-8}" y2="{yg+18}" {line}/>')
        p.append(f'<line x1="{cx-12}" y1="{yg-18}" x2="{cx-12}" y2="{yg+18}" {line}/>')
        p.append(f'<line x1="{xg-30}" y1="{yg}" x2="{cx-12}" y2="{yg}" {line}/>')
        # dashed channel for depletion? solid for enhancement
        if device == 'dmos':
            # dashed segments
            for yy in [(-18,-10),(-6,2),(6,14)]:
                p.append(f'<line x1="{cx}" y1="{yg+yy[0]}" x2="{cx}" y2="{yg+yy[1]}" stroke="#2f4f63" stroke-width="2"/>')
        # arrow on source/body for n-channel pointing in
        p.append(f'<line x1="{cx}" y1="{yg+15}" x2="{cx+12}" y2="{yg+15}" {line}/>')
        p.append(f'<polygon points="{cx},{yg+15} {cx+8},{yg+10} {cx+8},{yg+20}" fill="#2f4f63"/>')
    # drain/source leads
    p.append(f'<line x1="{cx}" y1="{yg-20}" x2="{cx+12}" y2="{yg-20}" {line}/>')
    p.append(f'<line x1="{cx}" y1="{yg+20}" x2="{cx+12}" y2="{yg+20}" {line}/>')
    return ''.join(p)

def _resistor_v(x, y1, y2):
    # vertical zigzag
    mid=(y1+y2)/2; h=y2-y1; step=h/6
    pts=[f"{x},{y1}",f"{x},{y1+step}"]
    for i in range(4):
        yy=y1+step*(i+1.5)
        dx = 8 if i%2==0 else -8
        pts.append(f"{x+dx},{yy}")
    pts += [f"{x},{y2-step}",f"{x},{y2}"]
    return f'<polyline points="{" ".join(pts)}" stroke="#2f4f63" stroke-width="2" fill="none"/>'

def _resistor_h(x1, x2, y):
    w=x2-x1; step=w/6
    pts=[f"{x1},{y}",f"{x1+step},{y}"]
    for i in range(4):
        xx=x1+step*(i+1.5)
        dy = -8 if i%2==0 else 8
        pts.append(f"{xx},{y+dy}")
    pts += [f"{x2-step},{y}",f"{x2},{y}"]
    return f'<polyline points="{" ".join(pts)}" stroke="#2f4f63" stroke-width="2" fill="none"/>'

def _ground(x,y):
    return ''.join([
        f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+5}" stroke="#2f4f63" stroke-width="2"/>',
        f'<line x1="{x-18}" y1="{y+5}" x2="{x+18}" y2="{y+5}" stroke="#2f4f63" stroke-width="2"/>',
        f'<line x1="{x-11}" y1="{y+11}" x2="{x+11}" y2="{y+11}" stroke="#2f4f63" stroke-width="2"/>',
        f'<line x1="{x-4}" y1="{y+17}" x2="{x+4}" y2="{y+17}" stroke="#2f4f63" stroke-width="2"/>',
    ])
