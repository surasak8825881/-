import io
import os
import sqlite3
import urllib.request
import pandas as pd
import plotly.express as px
import streamlit as st
from reportlab.lib.pagesizes import A5, landscape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ---------------------------------------------------------
# 1. จัดการฟอนต์ภาษาไทยสำหรับ PDF
# ---------------------------------------------------------
FONT_PATH = "THSarabunNew.ttf"

def setup_thai_font():
    """ดาวน์โหลดและลงทะเบียนฟอนต์ภาษาไทยสำหรับ ReportLab"""
    if not os.path.exists(FONT_PATH):
        try:
            url = "https://github.com/google/fonts/raw/main/ofl/thsarabunnew/THSarabunNew.ttf"
            urllib.request.urlretrieve(url, FONT_PATH)
        except Exception:
            pass
            
    if os.path.exists(FONT_PATH):
        pdfmetrics.registerFont(TTFont("THSarabun", FONT_PATH))
        return "THSarabun"
    return "Helvetica"

# ---------------------------------------------------------
# 2. จัดการฐานข้อมูล SQLite
# ---------------------------------------------------------
def init_db():
    conn = sqlite3.connect("temple_finance.db", check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            type TEXT,
            category TEXT,
            amount REAL,
            note TEXT
        )
    ''')
    conn.commit()
    return conn

conn = init_db()

# ---------------------------------------------------------
# 3. ฟังก์ชันสร้างไฟล์ PDF ใบอนุโมทนาบัตร
# ---------------------------------------------------------
def create_pdf_receipt(receipt_id, donor_name, category, amount, date_str):
    """สร้างไฟล์ PDF ใบอนุโมทนาบัตรในรูปแบบ Buffer สำหรับดาวน์โหลด"""
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=landscape(A5))
    font_name = setup_thai_font()
    
    # กรอบใบเสร็จ
    p.rect(15, 15, 565, 390)
    p.rect(20, 20, 555, 380)

    # หัวเอกสาร
    p.setFont(font_name, 24 if font_name == "THSarabun" else 16)
    p.drawCentredString(297, 360, "ใบอนุโมทนาบัตร")
    p.setFont(font_name, 16 if font_name == "THSarabun" else 12)
    p.drawCentredString(297, 335, "วัดประจำชุมชน / Temple Receipt")
    
    # เลขที่และวันที่
    p.setFont(font_name, 14 if font_name == "THSarabun" else 10)
    p.drawString(400, 305, f"เลขที่: {receipt_id:05d}")
    p.drawString(400, 285, f"วันที่: {date_str}")
    
    # รายละเอียดการบริจาค
    p.setFont(font_name, 16 if font_name == "THSarabun" else 12)
    display_name = donor_name if donor_name else "ผู้มีจิตศรัทธา (ไม่ประสงค์ออกนาม)"
    p.drawString(50, 250, f"ขออนุโมทนาแก่:  {display_name}")
    p.drawString(50, 220, f"ได้ร่วมบริจาคสมทบทุน:  {category}")
    p.drawString(50, 190, f"เป็นจำนวนเงิน:  {amount:,.2f} บาท")
    
    # ข้อความอวยพร
    p.setFont(font_name, 14 if font_name == "THSarabun" else 10)
    p.drawString(50, 140, "ขออำนวยพรให้ท่านและครอบครัว จงประสบแต่ความสุข ความเจริญ ด้วยอายุ วรรณะ สุขะ พละ เทอญ")
    
    # ลายเซ็น
    p.drawString(360, 70, "ลงชื่อ..........................................................")
    p.drawString(380, 50, "(                                      )")
    p.drawString(380, 32, "ไวยาวัจกร / กรรมการผู้รับเงิน")
    
    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

# ---------------------------------------------------------
# 4. หน้าตาแอปพลิเคชัน Streamlit & ระบบ Login
# ---------------------------------------------------------
st.set_page_config(page_title="ระบบบัญชีวัด & ใบอนุโมทนาบัตร", layout="wide")

# จัดการ State การล็อกอิน
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# แถบด้านข้าง (Sidebar)
st.sidebar.title("🏯 เมนูหลัก")

# ระบบจัดการเข้าสู่ระบบ
if not st.session_state["logged_in"]:
    st.sidebar.subheader("🔒 เข้าสู่ระบบกรรมการ")
    username = st.sidebar.text_input("ชื่อผู้ใช้")
    password = st.sidebar.text_input("รหัสผ่าน", type="password")
    if st.sidebar.button("เข้าสู่ระบบ", type="primary"):
        # ตั้งค่าชื่อผู้ใช้และรหัสผ่านเริ่มต้นที่นี่ (ปรับเปลี่ยนได้ตามต้องการ)
        if username == "admin" and password == "temple123":
            st.session_state["logged_in"] = True
            st.sidebar.success("เข้าสู่ระบบสำเร็จ")
            st.rerun()
        else:
            st.sidebar.error("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")
else:
    st.sidebar.success("สถานะ: กรรมการวัด (เข้าสู่ระบบแล้ว)")
    if st.sidebar.button("ออกจากระบบ"):
        st.session_state["logged_in"] = False
        st.rerun()

st.title("📊 ระบบจัดการรายรับ-รายจ่ายวัดและใบอนุโมทนาบัตร")

# ฟอร์มบันทึกข้อมูล (เฉพาะผู้ที่ล็อกอินแล้วเท่านั้น)
if st.session_state["logged_in"]:
    st.sidebar.markdown("---")
    st.sidebar.subheader("📝 บันทึกรายการใหม่")
    t_type = st.sidebar.selectbox("ประเภทรายการ", ["รายรับ", "รายจ่าย"])

    if t_type == "รายรับ":
        categories = ["เงินทำบุญ/บริจาคทั่วไป", "ตู้รับบริจาค", "งานผ้าป่า/กฐิน", "เช่าวัตถุมงคล", "อื่นๆ"]
    else:
        categories = ["ค่าน้ำ-ค่าไฟ", "ค่าบูรณปฏิสังขรณ์", "ค่าภัตตาหาร/สังฆทาน", "ค่าบำรุงรักษา/อุปกรณ์", "อื่นๆ"]

    category = st.sidebar.selectbox("หมวดหมู่", categories)
    amount = st.sidebar.number_input("จำนวนเงิน (บาท)", min_value=0.0, step=100.0)
    date = st.sidebar.date_input("วันที่ทำรายการ")
    note = st.sidebar.text_input("ชื่อผู้บริจาค / หมายเหตุ")

    if st.sidebar.button("บันทึกข้อมูล", type="primary"):
        if amount > 0:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO transactions (date, type, category, amount, note) VALUES (?, ?, ?, ?, ?)",
                (str(date), t_type, category, amount, note)
            )
            conn.commit()
            st.sidebar.success("บันทึกรายการสำเร็จ!")
            st.rerun()
        else:
            st.sidebar.error("กรุณาระบุจำนวนเงินมากกว่า 0")

# ---------------------------------------------------------
# 5. แดชบอร์ดแสดงผลเรียลไทม์
# ---------------------------------------------------------
df = pd.read_sql_query("SELECT * FROM transactions", conn)

total_income = df[df["type"] == "รายรับ"]["amount"].sum() if not df.empty else 0.0
total_expense = df[df["type"] == "รายจ่าย"]["amount"].sum() if not df.empty else 0.0
net_balance = total_income - total_expense

col1, col2, col3 = st.columns(3)
col1.metric("ยอดรวมรายรับ", f"{total_income:,.2f} บาท")
col2.metric("ยอดรวมรายจ่าย", f"{total_expense:,.2f} บาท")
col3.metric("คงเหลือสุทธิ", f"{net_balance:,.2f} บาท", delta=f"{net_balance:,.2f}")

st.markdown("---")

if not df.empty:
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader("📊 สัดส่วนรายรับ")
        inc_df = df[df["type"] == "รายรับ"]
        if not inc_df.empty:
            fig_inc = px.pie(inc_df, values="amount", names="category", hole=0.4)
            st.plotly_chart(fig_inc, use_container_width=True)
        else:
            st.info("ยังไม่มีข้อมูลรายรับ")

    with chart_col2:
        st.subheader("📉 สัดส่วนรายจ่าย")
        exp_df = df[df["type"] == "รายจ่าย"]
        if not exp_df.empty:
            fig_exp = px.pie(exp_df, values="amount", names="category", hole=0.4)
            st.plotly_chart(fig_exp, use_container_width=True)
        else:
            st.info("ยังไม่มีข้อมูลรายจ่าย")

    st.markdown("---")
    st.subheader("📋 ประวัติรายการและพิมพ์ใบอนุโมทนาบัตร")
    
    # แสดงตารางประวัติรายการ
    for index, row in df.sort_values(by="id", ascending=False).iterrows():
        t_id, t_date, t_type, t_cat, t_amt, t_note = row["id"], row["date"], row["type"], row["category"], row["amount"], row["note"]
        
        c1, c2, c3, c4, c5 = st.columns([1, 2, 2, 2, 2])
        c1.write(f"#{t_id}")
        c2.write(t_date)
        c3.write(f"{t_type} ({t_cat})")
        c4.write(f"{t_amt:,.2f} บาท")
        
        # แสดงปุ่ม พิมพ์ใบอนุโมทนาบัตร เฉพาะรายการที่เป็น "รายรับ"
        if t_type == "รายรับ":
            pdf_bytes = create_pdf_receipt(t_id, t_note, t_cat, t_amt, t_date)
            c5.download_button(
                label="📄 พิมพ์ใบอนุโมทนา",
                data=pdf_bytes,
                file_name=f"Receipt_{t_id:05d}.pdf",
                mime="application/pdf",
                key=f"btn_{t_id}"
            )
        else:
            c5.write("-")
else:
    st.info("ยังไม่มีข้อมูลในระบบ")
