
# Restaurant Billing Software (Streamlit + SQLite)

## Project Structure
```
restaurant_billing/
├── app.py
├── db/
│   └── restaurant.db
├── data/
│   ├── menu.csv
│   ├── sample_bills.json
│   └── sales_report.csv
├── ui/
│   └── main_ui.py
├── utils/
│   ├── calculator.py
│   └── db_utils.py
└── README.md
```

## Quick Start
1. **Install dependencies**
   ```bash
   pip install streamlit pandas
   ```
   *(Python stdlib covers `sqlite3`, `json`, `datetime`).*

2. **Run the app**
   ```bash
   cd restaurant_billing
   streamlit run ui/main_ui.py
   ```

3. **Usage**
   - Go to **Admin** tab to upload/replace `data/menu.csv` (format: `name,category,price,gst_rate`).
   - Build an order in **New Bill** tab (Dine-In/Takeaway, add items, set discount, choose payment).
   - Click **Finalize & Save Bill** to write to SQLite and to export **bill JSON**.
   - Check **Reports** for sales table and **Export CSV**.

## Test Items Covered
- Orders with multiple items ✅
- GST only ✅
- GST + Discount ✅
- UPI vs Cash payments ✅
- Edge case: No item selected ✅ (shows error and prevents add)

## Notes
- The app seeds the DB from `data/menu.csv` on first run.
- To reset, delete `db/restaurant.db` and rerun.
- PDF export can be added later with `fpdf` or `reportlab`.


---
## Tkinter Desktop App
Run the desktop version with:

```bash
pip install fpdf2 pandas
python ui_tkinter/main_tk.py
```

A PDF is generated for each finalized bill under `data/bills/`.

## Streamlit + PDF Export
For Streamlit, also install `fpdf2` to enable PDF generation when extended there (already used in Tkinter):

```bash
pip install streamlit pandas fpdf2
```
