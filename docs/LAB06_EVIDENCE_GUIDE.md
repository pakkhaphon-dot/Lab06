# Lab 06 Evidence Guide (สำหรับถ่ายหลักฐานส่งงาน)

## วิธีใช้
1. รัน `python app.py`
2. เปิด `http://127.0.0.1:5000`
3. เลือก case ตามตารางด้านล่าง กด **คำนวณ Q-point** แล้วจับภาพหน้าจอ (ให้เห็น input + ผลลัพธ์ + กราฟทั้ง 2 อัน)

## A) ครอบคลุม EE01–EE09 (Coverage)
| Case | ค่าที่ใช้ (ค่าเริ่มต้นแนะนำ) | ผลที่ควรได้ (ตรวจสอบ) |
|---|---|---|
| EE01 JFET Fixed | VDD=15, VG=-2, RD=2, RS=0, RG=1000, IDSS=8, VP=-4 | IDQ=2 mA, VGSQ=-2 V, VDSQ=11 V, MODEL_VALID |
| EE02 JFET Self | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=-4 | IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, MODEL_VALID |
| EE03 JFET Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, RG=1000, IDSS=8, VP=-4 | IDQ=4.127 mA, VGSQ=-1.127 V, VDSQ=6.746 V |
| EE04 d-MOS Fixed | VDD=15, VG=1, RD=0.5, RS=0, RG=1000, IDSS=8, VP=-4 | IDQ=12.5 mA, VGSQ=1 V, VDSQ=8.75 V |
| EE05 d-MOS Self | VDD=15, RD=2, RS=1, RG=1000, IDSS=8, VP=-4 | IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V |
| EE06 d-MOS Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, RG=1000, IDSS=8, VP=-4 | IDQ=11.266 mA, VGSQ=0.7468 V, VDSQ=7.114 V |
| EE07 e-MOS Fixed | VDD=15, VG=4, RD=2, RS=0, RG=1000, VT=2, K=1 | IDQ=4 mA, VGSQ=4 V, VDSQ=7 V |
| EE08 e-MOS Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, RG=1000, VT=2, K=0.5 | IDQ=2 mA, VGSQ=4 V, VDSQ=10 V |
| EE09 e-MOS Feedback | VDD=12, RD=2, RS=0, RG=10000, VT=2, K=1 | IDQ=4 mA, VGSQ=4 V, VDSQ=4 V |

> หมายเหตุ: EE01 และ EE05 เป็นค่าที่เลือกให้เหมาะสม (อ้างอิงพฤติกรรมเดียวกับตัวอย่าง Shockley) ควรอธิบายตอนสาธิตได้ว่าทำไมเลือกค่านั้น

## B) ตรวจสมการอย่างน้อย 3 ตัวอย่าง (ครอบคลุม 3 ชนิด)
### 1) JFET (EE02)
- Shockley: `ID = IDSS(1 - VGS/VP)^2 = 8*(1 - (-2)/(-4))^2 = 8*(0.5)^2 = 2 mA`
- Self-bias: `VGS = -ID*RS = -2*1 = -2 V`
- Load line: `VDS = VDD - ID(RD+RS) = 15 - 2*(3) = 9 V` (ตรงกับผลโปรแกรม)

### 2) d-MOSFET (EE06)
- Divider: `VG = 15*100/(400+100)=3 V`, `VGS = VG - ID*RS = 3 - 0.2*ID`
- Shockley: `ID = 8*(1 - VGS/(-4))^2 = 8*(1 + VGS/4)^2`
- ได้รากที่เหมาะสม `IDQ=11.266 mA`, `VGSQ=0.7468 V`, `VDSQ=7.114 V`

### 3) e-MOSFET (EE09)
- Feedback: `VGS = VD = VDD - ID*RD = 12 - 2*ID`
- Square-law: `ID = K(VGS-VT)^2 = 1*(VGS-2)^2`
- แทน `x=VGS-2`: `2x^2 + x -10 = 0` => `x=2`, `VGS=4 V`, `ID=4 mA`, `VDS=4 V`

## C) Sensitivity (เปลี่ยนพารามิเตอร์แล้ว Q เปลี่ยน)
ตัวอย่างแนะนำ (จับภาพก่อน/หลัง):
- **EE02** เปลี่ยน `RS` จาก `1` เป็น `2 kΩ`
  - ก่อน: IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V
  - หลัง: IDQ=1.219 mA, VGSQ=-2.438 V, VDSQ=10.123 V
  - สรุป: RS มากขึ้นทำให้ bias line เปลี่ยน, IDQ ลดลง, จุด Q เลื่อนลงตามกราฟ

## D) Model Limit / Warning
- **EE07 Cutoff**: ตั้ง `VG=1 V` (ต่ำกว่า VT=2 V)
  - ผล: IDQ=0 mA, สถานะ CUTOFF
- **EE02 Region ไม่ผ่าน**: ตั้ง `VDD=5 V` (ค่าอื่นเท่าเดิม)
  - ผล: สมการให้ IDQ=2 mA, VGSQ=-2 V แต่ VDS=-1 V (ไม่ผ่านเงื่อนไข saturation)
  - ระบบต้องแสดง NOT VALID และอธิบายว่าโมเดล/จุดทำงานนี้ใช้ยืนยัน Q จริงไม่ได้

## E) คำถามสรุปที่ควรตอบได้
1. จุดตัด Transfer curve กับ Bias line คือ `(VGSQ, IDQ)` ที่ทั้งอุปกรณ์และวงจรพอใจพร้อมกัน
2. e-MOSFET ต้องมี `VGS > VT` ถึงจะนำกระแส และใช้ square-law; JFET/d-MOSFET ใช้ Shockley และช่วง VGS ต่างกัน
3. เพิ่ม `RS` ทำให้ `VGS` ลบมากขึ้น/เลื่อน bias line ส่งผลให้ `IDQ` ลดลงและจุด Q เปลี่ยน
4. Self-bias ใช้แรงดันตกคร่อม `RS` สร้าง `VGS` อัตโนมัติ; Drain-feedback ใช้แรงดัน drain ป้อนกลับไป gate
5. เพราะคำตอบจากสมการอาจอยู่นอก operating region, เป็น cutoff, หรือเป็นรากที่ไม่สมเหตุสมผลทางฟิสิกส์
