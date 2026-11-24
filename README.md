# ENG29 2121 · Lab 04 — BJT Amplifier Simulator v1

Flask web app ที่ต่อยอดจาก Lab 03 โดย **ยังใช้ DC Bias แบบ Analytical เดิมได้ทั้ง 3 โหมด**
(Voltage Divider / Fixed / Emitter) และเพิ่ม **CE Amplifier Simulator** ที่รันจริงด้วย ngspice
ภายนอกผ่าน `subprocess` สำหรับการวิเคราะห์ `.op`, `.ac` และ `.tran`

- **Part A** — ผลจาก `dc_bias.py` (β คงที่, V<sub>BE</sub> คงที่) มีป้าย `ANALYTICAL`
- **Part B** — ผล/กราฟจาก ngspice มีป้าย `SPICE`/`ngspice` และแสดง netlist + log ที่อ่านผลจริง
- ข้อมูลจากสองแบบจำลองนี้ **ไม่บังคับให้ตรงทุกหลัก** และแยกป้ายไว้ชัดเจนบนหน้าเว็บ

## 1. ติดตั้ง

ต้องมี Python 3.9+ และ ngspice (โปรแกรมภายนอก ไม่ใช่แพ็กเกจ pip)

```powershell
python -m pip install -r requirements.txt
```

`requirements.txt` มีเพียง `Flask>=3.0` — กราฟเป็น inline SVG ที่สร้างเอง จึงไม่มี chart dependency เพิ่ม

### ติดตั้ง / ชี้ตำแหน่ง ngspice

ทดสอบว่าพร้อมใช้งาน:

```powershell
ngspice -v
```

ถ้า `ngspice` ไม่ได้อยู่ใน PATH ให้ใช้วิธีใดวิธีหนึ่งต่อไปนี้:

1. ตั้ง environment variable ก่อนรัน Flask (วิธีที่ใช้ทดสอบจริงในเครื่องนี้):

   ```powershell
   $env:NGSPICE_EXE = 'C:\path\to\ngspice.exe'
   ```

2. หรือ copy executable ไปไว้ที่ `tools/ngspice/bin/ngspice.exe` ในโปรเจกต์
3. หรือติดตั้ง ngspice แล้วเพิ่มโฟลเดอร์ `bin` ลง PATH (เช่น `C:\Spice64\bin`)

แอปตรวจลำดับ: `NGSPICE_EXE` → `PATH` → `tools/ngspice/bin/ngspice.exe` →
`C:\Spice64\bin\ngspice.exe` โดย **ไม่เรียก shell** และจะแสดง badge สถานะที่ header ทันที

> เวอร์ชันที่ใช้ทดสอบ: **ngspice 47** (Windows x64 จาก `ngspice-47_64.7z`,
> SHA-256 `59225971BD68CDD1199443649AA4615A9E6D684933F205AB49006A3942518F5A`)
> บน Windows บาง build คำสั่ง `--version` ไม่พิมพ์ข้อความลง console แต่รัน batch ได้ปกติ

## 2. รันเซิร์ฟเวอร์

```powershell
python -m flask --app app run --port 5000
```

เปิด <http://127.0.0.1:5000/> — ถ้า Flask เลือกพอร์ตอื่นให้ใช้ URL ที่แสดงในหน้าต่างคำสั่งแทน

หากไม่พบ ngspice หน้าเว็บจะแสดง `● ngspice ไม่พร้อม ...` และการกด **Run Simulation**
จะได้ `Error` พร้อมข้อความ ไม่มีการแสดงผล/กราฟเก่าปลอมเป็นผลสำเร็จ

## 3. วิธีใช้หน้าเว็บ

1. **Part A · Analytical DC Bias** — เลือกโหมด กรอกค่า แล้วกด **คำนวณ** (เหมือน Lab 03 ทุกประการ)
2. **Part B · CE Amplifier Simulator** — กรอกค่าของวงจรอ้างอิง เลือก Analysis Mode แล้วกด **Run Simulation**
   - `DC · .op` → VB/VE/VC/VCE/IC + ตารางเทียบกับ Analytical
   - `AC · .ac` → กราฟ magnitude (dB) และ phase (°) พร้อม gain/f<sub>L</sub>/f<sub>H</sub>
   - `Transient · .tran` → กราฟ Vin/Vout ตามเวลา พร้อม peak, gain และความสัมพันธ์เฟส
3. เปิด `<details>` **“หลักฐานการรัน · netlist และ ngspice log”** เพื่อดูคำสั่ง, engine path,
   netlist ที่ใช้จริง และ log ที่อ่านค่าออกมา

### หน่วยบนฟอร์ม

| ส่วน | ช่อง | หน่วย |
|---|---|---|
| Part A | VCC, VBE | V |
| Part A | RC, R1, R2, RE | kΩ |
| Part A | RB | MΩ |
| Part A | β | ไม่มีหน่วย |
| Part B | VCC, VBE | V |
| Part B | R1, R2, RC, RE, RL | kΩ |
| Part B | Vin amplitude | mV peak |
| Part B | Source frequency | kHz |

ผลที่แสดง: แรงดันเป็น V, กระแสเป็น mA, ความถี่เป็น Hz, เวลาเป็น ms และ gain เป็น dB หรืออัตราส่วน

## 4. วงจรอ้างอิงและโมเดล

วงจร v1 คือ Common-Emitter แบบ voltage-divider **ไม่มี emitter bypass**:

```text
VCC → R1 → base, VCC → R2 → GND
VCC → RC → VRC(0 V sensor) → collector
emitter → RE → GND
Vin(src) → CIN → base; collector → COUT → RL → GND
CIN = COUT = 10 µF, RL = 10 kΩ
Vin ที่ node src, Vout ที่ node out
```

BJT model ที่ใช้ (`CE_NPN`, กำหนดใน `spice_engine.py`):

```text
BF=100  VAF=100  CJE=4.0E-12  CJC=3.5E-12  TF=4.0E-10  RB=5  RC=1  RE=0  EG=1.11
```

สาเหตุที่ต้องระบุโมเดล: ผู้สอนไม่ได้แจก starter kit/model file ในเครื่องนี้ จึงสร้างโมเดล
ที่ตรวจสอบได้และฝังไว้ใน netlist ที่สร้างทุกครั้ง พร้อมแสดงในหน้าเว็บ

## 5. การทำซ้ำผล (Reproducibility)

ชุดค่าที่ใช้ตรวจ (default):

```text
VCC=12 V, R1=100 kΩ, R2=22 kΩ, RC=2.2 kΩ, RE=1 kΩ, RL=10 kΩ
Vin=10 mV peak, f=1 kHz, Cin=Cout=10 µF
```

ค่าที่ควรได้จาก ngspice 47 + `CE_NPN`:

| Analysis | ผลสำคัญ |
|---|---|
| `.op` | VB 1.949 V · VE 1.289 V · VC 9.190 V · VCE 7.900 V · IC 1.277 mA · Forward-Active |
| `.ac` | gain สูงสุด 4.86 dB · phase ≈ 179.9° (≈ −180°) · fL ≈ 1.83 Hz · fH ≈ 170 MHz · 201 จุด |
| `.tran` | Vin peak 10.00 mV · Vout peak 17.49 mV · gain 1.75 · inverted · tstop 5.000 ms · 508 จุด |

ขั้นตอนสร้างซ้ำ: ติดตั้ง ngspice 47 → ตั้ง `NGSPICE_EXE` หรือ PATH → รัน Flask → เปิด browser →
เลือกโหมดแล้วกด **Run Simulation** → อ่านค่าจากตาราง/กราฟและ `<details>` netlist+log

ผลตรวจรับ B1–B8, วิธีตรวจ, หลักฐานและข้อจำกัดอยู่ใน [`docs/validation.md`](docs/validation.md)
ภาพหน้าจออยู่ใน `docs/captures/` (`b8-desktop.png`, `b8-mobile-before.png`, `b8-mobile-after.png`)

## 6. ตรวจผ่าน Browser ด้วย Playwright MCP

ต้องมี Node.js 18+, Google Chrome และ Playwright MCP ที่ตั้งค่าไว้ใน `opencode.json`
(เปิด/ปิด OpenCode ใหม่หลังติดตั้ง แล้วตรวจสถานะ MCP) — ไม่ต้องลง Playwright ใน `requirements.txt`

ให้ Flask รันค้างไว้ก่อน แล้วใช้ MCP: `browser_navigate` → `browser_snapshot` →
`browser_fill_form`/`browser_click` → `browser_evaluate` → `browser_take_screenshot`
ตามตาราง B1–B8 ใน `docs/validation.md`

## 7. โครงไฟล์

```text
app.py                 Flask routes: / (Lab 3) และ /simulate (Lab 4)
dc_bias.py             สมการ Analytical เดิมของ Lab 3 (ไม่แก้ผล)
spice_engine.py       CircuitParams, netlist, subprocess, parser, error handling, engine status
plots.py              Bode/waveform inline SVG จาก array ที่ parse ได้จริง
templates/index.html  ฟอร์ม Part A + Part B, ตาราง, กราฟ, provenance
templates/circuit_*.html  ภาพวงจร SVG
static/style.css      responsive UI (desktop/mobile)
static/app.js         toggle field ตามโหมด, sync hidden mirror, Running state
docs/validation.md    ผล B1–B8 + ผล A1–A5 เดิม
docs/captures/        screenshot Desktop/Mobile
requirements.txt      Flask>=3.0
```

## 8. สถานะ submission

- ✅ Flask app, ngspice DC/AC/Transient, Lab 3 regression, browser acceptance B1–B8 และ screenshot เสร็จแล้ว
- ✅ **Local commit สำเร็จ**: `ee8f97a91240d50381b76b83013f24dc682fa423`
  (`Lab 04: integrate ngspice CE simulator with DC/AC/transient and browser validation`)
- ⚠️ **GitHub push: ยังไม่ได้ทำ** — ยังไม่มี repository URL จากผู้ใช้ เมื่อพร้อม:

  ```powershell
  git remote add origin <YOUR_GITHUB_REPO_URL>
  git push -u origin master
  ```
- ⚠️ **Impeccable skill: ไม่พร้อมใน session นี้** — ใช้ manual critique → polish → audit แทน
  พร้อมภาพก่อน/หลังใน `docs/captures/` และบันทึกใน `docs/validation.md`
