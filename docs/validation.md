# Lab 04 · Browser Acceptance Results (B1–B8)

วันที่ทดสอบ: 2026-11-24 · URL: `http://127.0.0.1:5000/` · Browser: **Playwright MCP** ผ่าน OpenCode ( Chromium จริง )

## สภาพแวดล้อมและข้อมูลอ้างอิง

| รายการ |ค่าที่ใช้จริง |
|---|---|
| Flask | Python + Flask (_requests ผ่าน `python -m flask --app app run --port 5000`) |
| ngspice | **47** (Windows x64 จาก `ngspice-47_64.7z`, SHA-256 `59225971BD68CDD1199443649AA4615A9E6D684933F205AB49006A3942518F5A`) |
| Executable | `C:\Users\B6828141\AppData\Local\Temp\opencode\ngspice47\Spice64\bin\ngspice.exe` (ส่งผ่าน `NGSPICE_EXE`) |
| Engine status badge | `● ngspice พร้อมใช้งาน · C:\Users\...\ngspice.exe` |
| BJT model | **`CE_NPN`** — `BF=100 VAF=100 CJE=4.0E-12 CJC=3.5E-12 TF=4.0E-10 RB=5 RC=1 RE=0 EG=1.11` |
| วงจรอ้างอิง | CE voltage-divider, **ไม่มี emitter bypass**: VCC 12 V, R1 100 kΩ, R2 22 kΩ, RC 2.2 kΩ, RE 1 kΩ, RL 10 kΩ, Cin=Cout=10 µF |
| แหล่งสัญญาณ | Vin = 10 mV peak ที่ node `src`, f = 1 kHz (ค่าเริ่มต้น); Vout ที่ node `out` |
| การรัน | `ngspice -b -o ce.log ce.cir` ผ่าน `subprocess` ใน working directory ชั่วคราวต่อรัน, timeout 45 s |
| ผล Analytical | `dc_bias.py` ของ Lab 3 (β คงที่ 100, VBE คงที่ 0.70 V) — **คนละแบบจำลองกับ SPICE** |

วิธีตรวจทุกกรณี: `browser_navigate` → `browser_snapshot` → `browser_fill_form` / `browser_click` →
`browser_wait_for` → `browser_evaluate` หรือ `browser_snapshot` → เปรียบเทียบกับ log/netlist ที่แสดงใน
`<details>` “หลักฐานการรัน” → `browser_take_screenshot` เมื่อต้องการหลักฐานภาพ

## ตาราง B1–B8

| Case | Method | Input | Expected/Reference | Observed | Evidence | Status |
|---|---|---|---|---|---|---|
| B1 · Regression | Playwright MCP + Part A form / mode links | 3 โหมดจาก Lab 3: Divider (R1=100 kΩ, R2=22 kΩ, RE=1 kΩ), Fixed (RB=1 MΩ), Emitter (RB=1 MΩ, RE=1 kΩ); VCC=12 V, RC=2.2 kΩ, β=100, VBE=0.70 V | อ้างอิง A1/A2/A3 เดิมใน Lab 3: Divider IC 1.230 mA / VCE 8.052 V; Fixed IC 1.130 mA / VCE 9.514 V; Emitter IC 1.026 mA / VCE 8.705 V | Divider **IC 1.230 mA · VCE 8.052 V** (VB 1.942, VE 1.242, VC 9.294); Fixed **IC 1.130 mA · VCE 9.514 V** (VB 0.700, VE 0.000, VC 9.514); Emitter **IC 1.026 mA · VCE 8.705 V** (VB 1.737, VE 1.037, VC 9.742) | `browser_evaluate` ของ `.result` หลังกด “คำนวณ” ในแต่ละโหมด; ไม่มี RE spinbutton ใน fixed mode | **PASS** |
| B2 · DC SPICE | Playwright MCP: `#run-btn` กับ `analysis=dc` | วงจรอ้างอิงค่าเริ่มต้นข้างบน | ต้องเป็นค่าจาก ngspice `.op` จริง แสดง VB/VE/VC/VCE/IC, model และ run status; ไม่ใช่ค่าจาก `dc_bias.py` | Status `Success · ngspice (batch mode, external process) · DC · model CE_NPN`; **VB 1.949 V · VE 1.289 V · VC 9.190 V · VCE 7.900 V · IC 1.277 mA**; IE 1.289 mA; Region Forward-Active; log `v(base) = 1.949119e+00`, `v(emitter) = 1.289401e+00`, `v(collector) = 9.189524e+00`, `i(vrc) = 1.277489e-03` | `browser_evaluate` ของ `#sim-status` + `.summary-grid` + `.provenance pre`;ตารางเทียบ Analytical แยกป้าย `LAB 3 · ไม่ใช่ SPICE` | **PASS** |
| B3 · Change RE | เปลี่ยน `#s_re` เดียว 1 → 1.5 kΩ แล้วรัน DC ซ้ำ | RE = 1.5 kΩ, ส่วนอื่นคงเดิม | Operating point ต้องเปลี่ยนจาก B2 ไม่ใช่ค่าค้าง | **VB 2.014 V · VE 1.363 V · VC 10.019 V · VCE 8.656 V · IC 0.900 mA** (จาก 1.949/1.289/9.190/7.900/1.277); ตารางเทียบ Analytical แสดง 2.008 V / 1.308 V / 8.792 V / 0.864 mA | `browser_fill_form` → `browser_click` → `browser_evaluate`; `#s_re` อ่านค่าเป็น `1.5` | **PASS** |
| B4 · AC | เลือก `analysis=ac` แล้วรัน | sweep 0.1 Hz–1 GHz, 20 points/decade, ค่าอ้างอิงคงเดิม (RE ถูกคืนเป็น 1 kΩ) | Bode plot ต้องมีแกนความถี่ (Hz), gain (dB), phase (°) และค่าจาก run จริง | Status `Success · ... · AC · model CE_NPN`; **201 จุด**, gain สูงสุด **4.86 dB**, phase **179.9°** (≈ −180°), fL ≈ **2 Hz** (ค่าดิบ ~1.83 Hz), fH ≈ **170255011 Hz** (~170 MHz); SVG 2 กราฟ (magnitude + phase) พร้อม `<title>` และ sample table 8 แถว | `browser_evaluate`: `.plot svg` จำนวน 2, `.provenance summary` = `ตัวอย่างจุดข้อมูลที่ parse จาก log (201 จุดทั้งหมด)`; graphic มาจาก array ที่ parse ใน `spice_engine.py` | **PASS** |
| B5 · Transient | เลือก `analysis=transient` แล้วรัน | Vin 10 mV peak, 1 kHz; `tstep=1/(100f)`, `tstop=5/f` | เห็น Vin/Vout ตามเวลา มีหน่วย mV/ms และสัญญาณกลับเฟส ~180° | Status `Success · ... · TRANSIENT · model CE_NPN`; **508 จุด**, Vin peak **10.00 mV**, Vout peak **17.49 mV**, \|Vout/Vin\| **1.75**, `inverted (~180°)`, tstop **5.000 ms**; SVG waveform 1 กราฟ | `browser_evaluate` ของ `.summary-grid` และ `.plot svg title`; sample table 8 แถว | **PASS** |
| B6 · Change Source | เปลี่ยน amplitude/frequency แล้วรัน transient ซ้ำ | Vin **20 mV peak**, **2 kHz** (RE คง 1 kΩ) | Waveform/ค่า peak ต้องเปลี่ยนตามแหล่งสัญญาณ ไม่ใช่กราฟ hard-code | Vin peak **20.00 mV** (จาก 10.00), Vout peak **34.99 mV** (จาก 17.49), gain **1.75**, ยัง inverted, tstop **2.500 ms** (จาก 5.000 ms); ช่อง `#s_amplitude`=`20`, `#s_frequency`=`2` | `browser_fill_form` → `browser_click` → `browser_evaluate`; ผลก่อน/หลังในตาราง B5/B6 | **PASS** |
| B7 · Invalid / Fail | (a) ใส่ `s_re=0` แล้วรันบน server ที่มี engine; (b) เปิด server อีกตัวที่ **ไม่ตั้ง** `NGSPICE_EXE` แล้วรัน | `RE=0` และ “engine ไม่พร้อม” | ต้องแจ้ง Error, ไม่ค้าง, ไม่โชว์ผลสำเร็จ/กราฟจากรอบก่อน | (a) Status `Error · s_re ต้องเป็นจำนวนจำกัดที่มากกว่า 0`, alert `การจำลองรอบนี้ไม่สำเร็จ ... ไม่มีการนำผลจากรอบก่อนมาแสดง`, `.summary-grid`=0, `.plot svg`=0, `.provenance`=0; (b) badge `● ngspice ไม่พร้อม ...`, status `Error · ไม่พบ ngspice ใน PATH และไม่พบไฟล์ที่ NGSPICE_EXE ชี้ไป ...`, 0 summary/plot | `browser_evaluate` ของ `#sim-status`, `[role=alert]`, จำนวน element; `browser_console_messages(level=error)` = 0 error ของแอป (มีเพียง favicon 404 ก่อนเพิ่ม `<link rel="icon" href="data:,">` ซึ่งแก้แล้ว) | **PASS** |
| B8 · UI | เปลี่ยน viewport และโหมดวิเคราะห์ | Desktop **1440×900**, Phone **390×844**; สลับ DC/AC/Transient | อ่านหน่วย/ปุ่ม/กราฟได้ ไม่มีเนื้อหาสำคัญถูกตัด | Desktop `document.documentElement.scrollWidth = 1440`; Phone ก่อนแก้ = **522** (engine badge path ยาว + notice) → หลังแก้ CSS = **390**, ไม่มี element ที่ `right > viewport`; สลับโหมดแล้วผลยังถูกต้อง; console error 0 | `browser_resize`, `browser_evaluate`, `browser_take_screenshot` → `docs/captures/b8-desktop.png`, `docs/captures/b8-mobile-before.png`, `docs/captures/b8-mobile-after.png` | **PASS (หลังแก้ CSS)** |

สถานะที่ใช้: `PASS` / `FAIL` / `NOT RUN`

## หลักฐานเพิ่มเติม

### Netlist ที่รันจริง (ส่วนสำคัญ)

```text
* CE voltage-divider amplifier (v1, unbypassed RE) - generated by spice_engine.py
* BJT model: CE_NPN (BF=100, VAF=100, CJE/CJC/TF included)
VCC vcc 0 12
R1 vcc base 100000
R2 base 0 22000
RC vcc rcnode 2200
VRC rcnode collector 0
RE emitter 0 1000
VIN src 0 AC 1 SIN(0 0.01 1000)
CIN src base 1e-05
Q1 collector base emitter CE_NPN
COUT collector out 1e-05
RL out 0 10000
```

Netlist เต็ม, คำสั่ง, engine path และ log ที่อ่านผลแสดงอยู่ในหน้าเว็บใต้
`<details>` **“หลักฐานการรัน · netlist และ ngspice log”** ทุกครั้งที่รันสำเร็จ

### ทำไม B4/B5/B6 จึงเป็นผลจำลองจริง ไม่ใช่ mock data

- Flask สร้าง netlist ใหม่ทุกครั้งจากค่าฟอร์ม แล้วเรียก `ngspice -b -o ce.log ce.cir`
- ตัวเลขบนหน้าเว็บอ่านจากบรรทัดที่ ngspice **พิมพ์เอง** ใน `ce.log` (`v(base)`, `i(vrc)`,
  `Index frequency vdb vphase`, `Index time vin vout`) ไม่มีค่ากำหนดไว้ล่วงหน้าในโค้ด
- กราฟ SVG ถูกสร้างจาก array ที่ parse ได้จริง (AC 201 จุด, Transient 508 จุด) และแสดง sample table ให้ตรวจ
- เปลี่ยน RE (B3) และเปลี่ยนแหล่งสัญญาณ (B6) แล้วค่าตอบสนองเปลี่ยนตามทันที

### UI review / polish (manual critique → polish → audit)

Impeccable skill **ไม่ได้อยู่ในรายการ skill ของ session นี้** (มีเฉพาะ `opencode`, `report`)
จึงบันทึกเป็น **NOT RUN สำหรับการใช้ Skill** และใช้การตรวจด้วยตนเองแทน:

1. **Critique:** ที่ viewport 390 px พบ `document.documentElement.scrollWidth = 522`
   เพราะ path ของ executable ใน `.engine-badge` และข้อความ “Engine status” ใน `.notice.info`
   ไม่ตัดบรรทัด (ภาพ `docs/captures/b8-mobile-before.png`)
2. **Polish:** แก้ `static/style.css` ให้ `max-width:100%`, `overflow-wrap:anywhere`,
   `word-break:break-word` กับ `.engine-badge`, `.notice`, `.error`, `.status-bar`
   และเพิ่ม `<link rel="icon" href="data:,">` ใน `templates/index.html` เพื่อกัน favicon 404
3. **Audit:** รัน B8 ซ้ำได้ `scrollWidth = 390`, ไม่มี element ล้น viewport,
   สลับ DC/AC/Transient แล้วผลยังถูกต้อง (ภาพ `docs/captures/b8-mobile-after.png`)

### ความคลาดเคลื่อนและข้อจำกัด

- ผล SPICE กับ Analytical **ไม่ตรงทุกหลัก** เพราะโมเดลคนละแบบ: `CE_NPN` มี `VAF`, `CJE/CJC/TF`
  ส่วน `dc_bias.py` สมมติ β=100 และ VBE=0.70 V คงที่ ตัวอย่าง B2: IC 1.277 mA vs 1.230 mA
- fL/fH ในหน้าเว็บปัดเป็น Hz เต็ม (แสดง `2 Hz`, `170255011 Hz`) ค่าดิบจาก log ละเอียดกว่า
- เฟส AC แสดง `179.9°` ซึ่งสมมูลกับ `−180°` สำหรับ CE amplifier
- v1 ใช้วงจรอ้างอิงเดียว ไม่มี emitter bypass; ไม่ได้รัน bypass variants หรือ import starter kit
  (ผู้สอนไม่ได้แจก starter kit/model file)
- กราฟเป็น inline SVG ที่สร้างเอง ไม่มี chart dependency เพิ่มเติม
- **Git commit: PASS (local)** — ติดตั้ง Git 2.56.1 แล้ว commit ไฟล์ทั้งหมดในเครื่อง
  Commit SHA: `ee8f97a91240d50381b76b83013f24dc682fa423`
- **GitHub push: NOT RUN** — ยังไม่มี repository URL จากผู้ใช้ จึงยังไม่มี Repo URL สำหรับ Lab 4
- Impeccable skill: **NOT RUN** (ใช้ manual UI review แทน ดังข้างบน)

### บันทึก 3–5 บรรทัด: AI ทำอะไร / นักศึกษาตรวจอะไร

AI สร้าง `spice_engine.py`, `plots.py`, route `/simulate`, UI Part B และแก้ CSS responsiveness
นักศึกษาตรวจ netlist/โมเดล/ค่าที่ ngspice พิมพ์, ทดสอบ B1–B8 ใน browser จริง,
ยืนยันว่าเปลี่ยน RE/แหล่งสัญญาณแล้วผลเปลี่ยน และตรวจว่า error ไม่โชว์ผลเก่า

---

# Lab 03 · Browser Acceptance Results (historical)


ค่าร่วมทุกกรณี: VCC = 12 V, RC = 2.2 kΩ, β = 100, VBE = 0.70 V

วิธีตรวจทุกกรณี: **Playwright MCP** (`browser_navigate` → `browser_fill_form` →
`browser_click` → `browser_snapshot`) กับ URL `http://127.0.0.1:5000/`

## ค่าอ้างอิงอิสระ (คำนวณจากสมการก่อนรัน ไม่ได้เอาค่าจากโปรแกรม)

กรณีที่เลือก: **A2 · Fixed Bias** (RB = 1 MΩ)

สมการที่ใช้ (หน่วย Ω และ A):
```
I_B = (V_CC − V_BE) / R_B = (12 − 0.70) / 1,000,000 = 11.3 µA
I_C = β I_B = 100 × 11.3 µA = 1.130 mA
V_E = 0 V (Fixed bias, emitter ต่อกราวด์โดยตรง)
V_C = V_CC − I_C R_C = 12 − (1.130 mA × 2.2 kΩ) = 9.514 V
V_CE = V_C − V_E = 9.514 − 0 = 9.514 V
```

ค่าคาดหมาย (ยังไม่ปัดเศษ): **I_C = 1.130000 mA · V_CE = 9.514000 V**

สมการที่ใช้คำนวณค่าคาดหมายกรณีอื่น (จาก Engineering Electronics):

| กรณี | สมการหลัก | I_C (ไม่ปัด) | V_CE (ไม่ปัด) |
|---|---|---|---|
| A1 Divider | V_TH = 12·22/(100+22) = 2.163934 V, R_TH = 100·22/122 = 18.032787 kΩ, I_B = (V_TH−0.70)/(R_TH+101·1k) = 12.2986 µA | 1.229858 mA | 8.052155 V |
| A3 Emitter | I_B = 11.3/(1 MΩ + 101·1 kΩ) = 10.2634 µA | 1.026340 mA | 8.705450 V |
| A4 Emitter | I_B = 11.3/(1 MΩ + 101·2 kΩ) = 9.4010 µA | 0.940100 mA | 8.032779 V |

## เกณฑ์เปรียบเทียบ

- |ΔI_C| ≤ 0.01 mA
- |ΔV_CE| ≤ 0.02 V
- เทียบกับค่าอ้างอิงที่ยังไม่ปัดเศษ หน้าเว็บแสดง 3 ตำแหน่งทศนิยม

## ตาราง A1–A5

| กรณี | โหมด / อินพุต | ค่าคาดหมาย (กรอกก่อนรัน) | ผลที่เห็นจริง | วิธีตรวจ | สถานะ | หลักฐาน |
|---|---|---|---|---|---|---|
| A1 · โหมดเดิม | Divider · R1=100 kΩ, R2=22 kΩ, RE=1 kΩ | IC 1.230 mA · VCE 8.052 V (ตรงผล Lab 2 ก่อนแก้) | IC **1.230 mA** · VCE **8.052 V** · VB 1.942 V · VE 1.242 V · VC 9.294 V | Playwright MCP | **PASS** | `browser_snapshot`: ผลลัพธ์ · โหมด divider |
| A2 · Fixed | Fixed · RB=1 MΩ (ไม่มีช่อง RE) | IC 1.130 mA · VCE 9.514 V | IC **1.130 mA** · VCE **9.514 V** · VB 0.700 V · VE 0.000 V · VC 9.514 V | Playwright MCP | **PASS** | `browser_snapshot`: ไม่มี spinbutton RE, ผลโหมด fixed |
| A3 · Emitter | Emitter · RB=1 MΩ, RE=1 kΩ | IC 1.026 mA · VCE 8.705 V | IC **1.026 mA** · VCE **8.705 V** · VB 1.737 V · VE 1.037 V · VC 9.742 V | Playwright MCP | **PASS** | `browser_snapshot`: มี spinbutton RE=1, ผลโหมด emitter |
| A4 · เปลี่ยนค่าเดียว | Emitter · เหมือน A3 แต่ RE=2 kΩ | ทำนาย: **IC จะลดลง** เพราะ R_E เพิ่ม → ตัวหาร `R_B+(β+1)R_E` เพิ่ม → I_B ลดลง → I_C ลดลง (คาด ~0.940 mA) | IC **0.940 mA** (ลดจาก 1.026 mA) · VCE **8.033 V** · VE 1.899 V · VC 9.932 V · ภาพวงจรแสดง RE 2 kΩ | Playwright MCP | **PASS** | `docs/validation_a4.png` |
| A5 · อินพุตผิด | Fixed · RB=0 | มีข้อความแจ้งแก้ RB เว็บไม่ล่ม และไม่แสดงผลเดิมเป็นผลรอบนี้ | ข้อความจากฟอร์ม (role=alert): `rb ต้องเป็นจำนวนจำกัดที่มากกว่า 0` + `ไม่มีผลคำนวณสำหรับข้อมูลรอบนี้` ไม่มีตารางผลลัพธ์ | Playwright MCP | **PASS** | `browser_snapshot`: alert ของโหมด fixed, RB=0 |

สถานะที่ใช้: `PASS` / `FAIL` / `NOT RUN`

## หลักฐานเพิ่มเติม

- ภาพหน้าเว็บกรณี A4 (ผล IC=0.940 mA, VCE=8.033 V, RE=2 kΩ): `docs/validation_a4.png`
- ตัวอย่างข้อความจาก snapshot A5:

```
- alert:
    - strong: "โหมดที่เลือก:"
    - text: fixed
    - strong: "ข้อผิดพลาด:"
    - text: rb ต้องเป็นจำนวนจำกัดที่มากกว่า 0
    - paragraph: ไม่มีผลคำนวณสำหรับข้อมูลรอบนี้
```

## ทวนผลเองอย่างน้อย 1 กรณี

กรณีที่ทวน: **A4** (เปลี่ยน R_E จาก 1 เป็น 2 kΩ แล้ว IC ลดจาก 1.026 → 0.940 mA)

เส้นทางข้อมูล R_E ใน A4 (ฟอร์ม → Flask → แปลงหน่วย → ฟังก์ชัน → ผล):

```
1. ฟอร์ม: <input id="re" name="re" type="number" value="2">  (หน่วย kΩ)
2. Flask (app.py): request.form.get("re") → "2"
3. _parse_positive() → 2.0 (ตรวจว่าเป็นตัวเลข จำนวนจำกัด และ > 0)
4. SCALE_TO_OHMS["re"] = 1000 → values["re"] = 2000.0 Ω  (แปลงครั้งเดียวที่จุดรับข้อมูล)
5. MODE_FIELDS["emitter"] = ("rb", "re") → ส่ง 2000.0 เป็น argument ที่ 6
6. CALCULATORS["emitter"] → dc_bias.emitter_bias(vcc, rc, beta, vbe, rb, re)
7. dc_bias.py: ib = (vcc - vbe) / (rb + (beta + 1) * re)
                 = 11.3 / (1,000,000 + 101 × 2,000) = 9.4010 µA
8. _finish(): ic_ma = (beta * ib) * 1e3 = 0.940100 mA
9. templates/index.html: {{ "%.3f"|format(result.ic_ma) }} mA → "0.940 mA"
```

ผลการทวน: ค่าที่เห็นตรงกับค่าคาดหมายอิสระ (0.940100 mA → 0.940 mA,
8.032779 V → 8.033 V) ภายใต้ tolerance ที่กำหนด

## คำถามปิด Lab

**ถ้าตัวเลขคำนวณมือถูก แต่เปลี่ยน R_E แล้วผลบนหน้าเว็บไม่เปลี่ยน จะตรวจอย่างไร?**

ไล่ทีละจุดตามเส้นทางข้อมูล:

1. **ค่าที่ส่งจากฟอร์ม** — อ่าน `browser_snapshot` หลังเปลี่ยน R_E ว่าช่องมีค่าใหม่จริง
   หรือไม่ ถ้า UI ใช้ JS toggle ให้ตรวจว่าช่องนั้นไม่ได้ `disabled` (input ที่ disabled
   จะไม่ถูกส่ง) และปุ่มถูกกดจริง
2. **ชื่อฟิลด์ที่ Flask รับ** — ตรวจว่า `name` ของ input ตรงกับ `_parse_positive(request.form, ...)`
   และอยู่ใน `MODE_FIELDS[mode]` (เช่น `"re"`); ถ้าชื่อไม่ตรง Flask จะได้ค่าเริ่มต้นหรือ error
3. **การแปลงหน่วย** — ตรวจ `SCALE_TO_OHMS["re"] = 1000` ว่าค่า kΩ ถูกคูณเป็น Ω
   (2 → 2000 Ω) ไม่ใช่ปล่อยเป็น 2 Ω
4. **ฟังก์ชันที่ถูกเรียก** — ตรวจ `CALCULATORS[mode]` ว่าเป็น `emitter_bias` ไม่ใช่
   `fixed_bias` หรือ `voltage_divider_bias` และ `re` ถูกส่งเป็น argument ที่ถูกตำแหน่ง
5. **ค่าที่แสดง** — ตรวจว่ากำลังอ่าน snapshot หลังส่งฟอร์มรอบนี้ ไม่ใช่ผลรอบก่อน
   และรูปแบบ `%.3f` ไม่ได้ปัดจนค่าต่างหายไป

หากทุกจุดถูกต้องแต่ผลยังเท่าเดิม ให้ดู `git diff` ของไฟล์ที่เปลี่ยนแล้วรันกรณีที่
ได้รับผลกระทบซ้ำ อย่าแก้สมการก่อนยืนยันเส้นทางข้อมูล
