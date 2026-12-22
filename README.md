# Lab 06 — FET Bias & Q-Point Analyzer

เว็บแอปสำหรับวิเคราะห์ DC bias และหาจุดทำงาน (Q-point) ของทรานซิสเตอร์ FET (N-channel) 3 ตระกูล  
พัฒนาต่อยอดจากโปรเจกต์ Lab 5 (Flask web app) ตามโจทย์ ENG29 2121 Lab 06

## สิ่งที่ระบบรองรับ (EE01–EE09)
- **JFET**: Fixed Bias (EE01), Self-Bias (EE02), Voltage-Divider Bias (EE03)
- **d-MOSFET**: Fixed Bias (EE04), Self-Bias (EE05), Voltage-Divider Bias (EE06)
- **e-MOSFET**: Fixed Bias (EE07), Voltage-Divider Bias (EE08), Drain-to-Gate Feedback Bias (EE09)

## ฟังก์ชันหลัก
- เลือกกรณี EE01–EE09 และปรับพารามิเตอร์วงจร (VDD, RD, RS, R1/R2, VG, IDSS, VP, VT, K)
- คำนวณ `IDQ`, `VGSQ`, `VDSQ` และแรงดันโหนด `VG`, `VS`, `VD`
- แสดงสมการที่ใช้และสถานะการทำงาน (MODEL_VALID / CUTOFF / NOT VALID)
- กราฟ **Transfer Characteristic + Bias Line** พร้อมจุด Q
- กราฟ **DC Drain Load Line** พร้อมจุด Q
- ปรับค่าแล้วคำนวณใหม่ได้ทันที (ผลลัพธ์อิง input ปัจจุบัน)

## สมการที่ใช้
- JFET / d-MOSFET (Shockley): `ID = IDSS * (1 - VGS/VP)^2`
- e-MOSFET: `ID = K * (VGS - VT)^2` เมื่อ `VGS > VT`, และ `ID = 0` เมื่อ `VGS <= VT` (Cutoff)
- Bias relations:
  - Fixed: `VGS = VG - ID*RS`
  - Self: `VG = 0`, `VGS = -ID*RS`
  - Divider: `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS`
  - Drain-feedback (e-MOSFET): `VGS = VD = VDD - ID*RD` (source grounded, IG≈0)
- Load line: `VDS = VDD - ID*(RD + RS)`

## การตรวจเงื่อนไข (Operating Region)
- JFET/d-MOSFET (Shockley saturation assumption): ตรวจ `VDS >= VGS - VP`
- e-MOSFET: ตรวจ `VGS > VT` และ `VDS >= VGS - VT` (เมื่อเปิดนำกระแส)
- หากไม่ผ่านเงื่อนไข ระบบจะแสดง warning/status และไม่ยืนยันว่าเป็น Q-point ใช้งานได้จริง

## วิธีรัน
1. ติดตั้ง dependency
   ```bash
   pip install -r requirements.txt
   ```
2. รันแอป
   ```bash
   python app.py
   ```
3. เปิดเบราว์เซอร์ที่ `http://127.0.0.1:5000`

## โครงสร้างไฟล์สำคัญ
- `app.py` — Flask routes และการเชื่อม UI กับตัวคำนวณ
- `fet_bias.py` — สมการคำนวณ Q-point สำหรับ EE01–EE09 และการตรวจ region
- `fet_plots.py` — สร้างกราฟ SVG (Transfer+Bias, Load line) และ schematic
- `templates/index.html` — หน้าเว็บ UI
- `static/style.css` — สไตล์

## หมายเหตุ
- โมเดลเป็น DC ideal model (IG≈0) เพื่อการเรียนรู้การไบอัส
- หน่วยที่ใช้ใน UI: V, kΩ, mA, และ K = mA/V²
- ค่าตัวอย่างอ้างอิงตามใบงาน Lab 06 ถูกตั้งเป็นค่าเริ่มต้นของแต่ละกรณี