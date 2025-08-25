
from typing import List, Dict, Tuple

DEFAULT_GST_RATE = 0.05  # 5% GST by default

def compute_subtotal(items: List[Dict]) -> float:
    """
    items: list of {"name": str, "price": float, "qty": int, "gst_rate": float}
    """
    return round(sum(i["price"] * i.get("qty", 1) for i in items), 2)

def compute_gst(items: List[Dict]) -> float:
    """
    Calculates GST per item using its gst_rate (if provided) else default.
    """
    total_gst = 0.0
    for i in items:
        rate = i.get("gst_rate", DEFAULT_GST_RATE)
        total_gst += (i["price"] * i.get("qty", 1)) * rate
    return round(total_gst, 2)

def apply_discount(amount: float, discount_percent: float) -> Tuple[float, float]:
    """
    Returns (discount_amount, net_after_discount)
    """
    discount_amount = round(amount * (discount_percent / 100.0), 2) if discount_percent else 0.0
    return discount_amount, round(amount - discount_amount, 2)

def compute_bill(items: List[Dict], discount_percent: float = 0.0) -> Dict:
    subtotal = compute_subtotal(items)
    gst = compute_gst(items)
    gross = subtotal + gst
    discount_amt, net = apply_discount(gross, discount_percent)
    return {
        "subtotal": subtotal,
        "gst": gst,
        "gross": round(gross, 2),
        "discount_percent": discount_percent,
        "discount_amount": discount_amt,
        "total_payable": net
    }
