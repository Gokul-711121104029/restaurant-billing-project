
import os
import tkinter as tk
from tkinter import ttk, messagebox
from utils.db_utils import init_db, seed_menu, get_menu, create_order
from utils.calculator import compute_bill
from utils.pdf_utils import generate_bill_pdf
import pandas as pd
from datetime import datetime

DB_PATH = os.path.join("db","restaurant.db")
DATA_DIR = os.path.join("data")
MENU_CSV = os.path.join(DATA_DIR, "menu.csv")
BILLS_DIR = os.path.join(DATA_DIR, "bills")
os.makedirs(BILLS_DIR, exist_ok=True)

class BillingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Restaurant Billing (Tkinter)")
        self.geometry("900x600")

        self.conn = init_db(DB_PATH)
        if os.path.exists(MENU_CSV):
            df = pd.read_csv(MENU_CSV)
            rows = [(r["name"], r.get("category","General"), float(r["price"]), float(r.get("gst_rate",0.05))) for _, r in df.iterrows()]
            seed_menu(self.conn, rows)

        self.order_items = []
        self.create_widgets()
        self.refresh_menu()

    def create_widgets(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)

        self.mode_var = tk.StringVar(value="Dine-In")
        ttk.Radiobutton(top, text="Dine-In", variable=self.mode_var, value="Dine-In").pack(side="left")
        ttk.Radiobutton(top, text="Takeaway", variable=self.mode_var, value="Takeaway").pack(side="left", padx=(10,0))

        ttk.Label(top, text="Payment:").pack(side="left", padx=(20,5))
        self.payment_var = tk.StringVar(value="Cash")
        ttk.Combobox(top, textvariable=self.payment_var, values=["Cash","Card","UPI"], width=8, state="readonly").pack(side="left")

        ttk.Label(top, text="Discount %:").pack(side="left", padx=(20,5))
        self.discount_var = tk.IntVar(value=0)
        ttk.Spinbox(top, from_=0, to=50, textvariable=self.discount_var, width=5).pack(side="left")

        main = ttk.Frame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # Left: menu + add
        left = ttk.Frame(main)
        left.pack(side="left", fill="both", expand=True)

        ttk.Label(left, text="Menu").pack(anchor="w")
        self.menu_box = tk.Listbox(left, height=15)
        self.menu_box.pack(fill="x", pady=5)
        qty_frame = ttk.Frame(left); qty_frame.pack(anchor="w", pady=5)
        ttk.Label(qty_frame, text="Qty:").pack(side="left")
        self.qty_var = tk.IntVar(value=1)
        ttk.Spinbox(qty_frame, from_=1, to=50, textvariable=self.qty_var, width=5).pack(side="left", padx=5)
        ttk.Button(left, text="Add Item", command=self.add_item).pack(anchor="w")

        # Right: items tree and totals
        right = ttk.Frame(main)
        right.pack(side="left", fill="both", expand=True, padx=(10,0))

        ttk.Label(right, text="Current Items").pack(anchor="w")
        columns = ("name","qty","price","line_total")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", height=12)
        for c in columns:
            self.tree.heading(c, text=c.capitalize())
        self.tree.column("name", width=220)
        self.tree.column("qty", width=60, anchor="e")
        self.tree.column("price", width=90, anchor="e")
        self.tree.column("line_total", width=110, anchor="e")
        self.tree.pack(fill="x", pady=5)

        btns = ttk.Frame(right); btns.pack(fill="x", pady=5)
        ttk.Button(btns, text="Remove Selected", command=self.remove_selected).pack(side="left")
        ttk.Button(btns, text="Clear", command=self.clear_items).pack(side="left", padx=5)

        # Totals
        totals = ttk.LabelFrame(right, text="Bill")
        totals.pack(fill="x", pady=10)
        self.subtotal_var = tk.StringVar(value="₹0.00")
        self.gst_var = tk.StringVar(value="₹0.00")
        self.discount_amt_var = tk.StringVar(value="₹0.00")
        self.total_var = tk.StringVar(value="₹0.00")

        def row(parent, label, var):
            f = ttk.Frame(parent); f.pack(fill="x", pady=2)
            ttk.Label(f, text=label).pack(side="left")
            ttk.Label(f, textvariable=var).pack(side="right")
        row(totals, "Subtotal:", self.subtotal_var)
        row(totals, "GST:", self.gst_var)
        row(totals, "Discount:", self.discount_amt_var)
        row(totals, "Total:", self.total_var)

        ttk.Button(right, text="Finalize & Save Bill (PDF)", command=self.finalize).pack(anchor="e")

    def refresh_menu(self):
        self.menu = get_menu(self.conn)
        self.menu_box.delete(0, "end")
        for m in self.menu:
            self.menu_box.insert("end", f"{m['name']} - ₹{m['price']:.2f}")

    def add_item(self):
        sel = self.menu_box.curselection()
        if not sel:
            messagebox.showerror("Error", "No item selected (Edge Case).")
            return
        m = self.menu[sel[0]]
        qty = max(1, int(self.qty_var.get()))
        self.order_items.append({"name": m["name"], "price": float(m["price"]), "qty": qty, "gst_rate": float(m["gst_rate"])})
        self.refresh_items()

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel: return
        idxs = [self.tree.index(s) for s in sel]
        for i in sorted(idxs, reverse=True):
            del self.order_items[i]
        self.refresh_items()

    def clear_items(self):
        self.order_items = []
        self.refresh_items()

    def refresh_items(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for it in self.order_items:
            line_total = it["qty"]*it["price"]
            self.tree.insert("", "end", values=(it["name"], it["qty"], f"₹{it['price']:.2f}", f"₹{line_total:.2f}"))
        self.update_totals()

    def update_totals(self):
        disc = int(self.discount_var.get())
        bill = compute_bill(self.order_items, discount_percent=disc) if self.order_items else {
            "subtotal":0.0,"gst":0.0,"discount_amount":0.0,"total_payable":0.0,"discount_percent":disc
        }
        self.current_bill = bill
        self.subtotal_var.set(f"₹{bill['subtotal']:.2f}")
        self.gst_var.set(f"₹{bill['gst']:.2f}")
        self.discount_amt_var.set(f"₹{bill['discount_amount']:.2f}")
        self.total_var.set(f"₹{bill['total_payable']:.2f}")

    def finalize(self):
        if not self.order_items:
            messagebox.showwarning("Empty", "Add items before finalizing.")
            return
        self.update_totals()
        order_id = create_order(self.conn, self.mode_var.get(), self.order_items, self.current_bill, self.payment_var.get())
        meta = {"mode": self.mode_var.get(), "payment_method": self.payment_var.get(), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        out_pdf = os.path.join(BILLS_DIR, f"bill_{order_id}.pdf")
        generate_bill_pdf(order_id, meta, self.order_items, self.current_bill, out_pdf)
        messagebox.showinfo("Saved", f"Order #{order_id} saved.\nPDF: {out_pdf}")
        self.clear_items()

if __name__ == "__main__":
    app = BillingApp()
    app.mainloop()
