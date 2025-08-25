
from fpdf import FPDF
from datetime import datetime

class BillPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 8, "Restaurant Bill", ln=True, align="C")
        self.ln(2)
        self.set_draw_color(200,200,200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

def generate_bill_pdf(order_id: int, meta: dict, items: list, bill: dict, out_path: str):
    """
    meta: {"mode": str, "payment_method": str, "created_at": str}
    items: [{"name":..., "qty":..., "price":..., "gst_rate":...}, ...]
    """
    pdf = BillPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Meta
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 6, f"Order ID: {order_id}", ln=True)
    pdf.cell(0, 6, f"Mode: {meta.get('mode','')}", ln=True)
    pdf.cell(0, 6, f"Payment: {meta.get('payment_method','')}", ln=True)
    pdf.cell(0, 6, f"Date: {meta.get('created_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))}", ln=True)
    pdf.ln(4)

    # Table header
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(90, 8, "Item", border=1)
    pdf.cell(20, 8, "Qty", border=1, align="R")
    pdf.cell(40, 8, "Price", border=1, align="R")
    pdf.cell(40, 8, "Line Total", border=1, ln=True, align="R")

    pdf.set_font("Helvetica", "", 11)
    for it in items:
        line_total = it["qty"] * it["price"]
        pdf.cell(90, 8, str(it["name"]), border=1)
        pdf.cell(20, 8, f"{it['qty']}", border=1, align="R")
        pdf.cell(40, 8, f"₹{it['price']:.2f}", border=1, align="R")
        pdf.cell(40, 8, f"₹{line_total:.2f}", border=1, ln=True, align="R")

    pdf.ln(3)
    # Totals
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(150, 8, "Subtotal", align="R")
    pdf.cell(40, 8, f"₹{bill['subtotal']:.2f}", ln=True, align="R")
    pdf.cell(150, 8, "GST", align="R")
    pdf.cell(40, 8, f"₹{bill['gst']:.2f}", ln=True, align="R")
    pdf.cell(150, 8, f"Discount ({bill['discount_percent']}%)", align="R")
    pdf.cell(40, 8, f"-₹{bill['discount_amount']:.2f}", ln=True, align="R")
    pdf.cell(150, 8, "Total Payable", align="R")
    pdf.cell(40, 8, f"₹{bill['total_payable']:.2f}", ln=True, align="R")

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(0, 6, "Thank you! No returns/exchanges on food items. This is a computer generated bill.")

    pdf.output(out_path)
    return out_path
