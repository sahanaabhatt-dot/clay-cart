def _pdf_escape(text: str) -> str:
    """Escape text for PDF literal strings (Latin-1 safe)."""
    s = str(text or "")
    s = s.replace("₹", "INR ")
    s = s.encode("latin-1", errors="replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _fmt_paise(paise: int, currency: str = "INR") -> str:
    code = (currency or "INR").upper()
    return f"{code} {int(paise or 0) / 100:,.2f}"


def generate_invoice_pdf(order: dict, order_items: list, settings: dict) -> bytes:
    """Generate a PDF 1.4 invoice strictly from the saved Order snapshot and StoreSettings."""
    order_number = order.get("order_number") or f"CC-{int(order['id']):05d}"
    currency = order.get("currency") or (settings.get("currency") if settings else "INR") or "INR"
    store_name = (settings.get("upi_payee_name") if settings else None) or "CLAY CART"

    lines: list[tuple[int, int, str, bool, int]] = []
    # (x, y, text, is_bold, font_size)
    y = 760
    lines.append((50, y, f"{store_name} - TAX INVOICE", True, 18))
    y -= 20
    lines.append((50, y, f"Invoice / Order No: {order_number}", False, 10))
    lines.append((360, y, f"Date: {str(order.get('created_at') or '')[:19]}", False, 10))
    y -= 15
    lines.append((50, y, f"Payment Method: {'UPI QR (100%)' if order.get('payment_method') == 'upi_qr' else 'COD (50% Advance + 50% Delivery)'}", False, 10))
    lines.append((360, y, f"Payment Status: {str(order.get('payment_status') or '').upper()}", True, 10))
    y -= 15
    if order.get("customer_utr"):
        lines.append((50, y, f"UTR / Ref: {order.get('customer_utr')}", False, 9))
        y -= 14

    y -= 8
    lines.append((50, y, "-" * 92, False, 10))
    y -= 18
    lines.append((50, y, "BILL TO / SHIPPING ADDRESS:", True, 10))
    y -= 15
    lines.append((50, y, f"{order.get('customer_name', '')}  |  Phone: {order.get('phone', '')}", False, 10))
    y -= 14
    lines.append((50, y, f"{order.get('address', '')}", False, 10))
    y -= 14
    lines.append((50, y, f"{order.get('city', '')}, {order.get('state', '')} - {order.get('pincode', '')}", False, 10))

    y -= 18
    lines.append((50, y, "-" * 92, False, 10))
    y -= 18
    lines.append((50, y, "Item", True, 10))
    lines.append((310, y, "Qty", True, 10))
    lines.append((370, y, "Unit Price", True, 10))
    lines.append((470, y, "Line Total", True, 10))
    y -= 10
    lines.append((50, y, "-" * 92, False, 10))
    y -= 16

    for item in order_items or []:
        qty = int(item.get("quantity") or 0)
        unit_minor = int(item.get("unit_price_minor") or round(float(item.get("unit_price") or 0) * 100))
        line_minor = unit_minor * qty
        name = str(item.get("product_name") or "")[:42]
        lines.append((50, y, name, False, 10))
        lines.append((310, y, str(qty), False, 10))
        lines.append((370, y, _fmt_paise(unit_minor, currency), False, 10))
        lines.append((470, y, _fmt_paise(line_minor, currency), False, 10))
        y -= 16
        if y < 130:
            break

    y -= 6
    lines.append((50, y, "-" * 92, False, 10))
    y -= 18

    subtotal_minor = int(order.get("subtotal_minor") or 0)
    discount_minor = int(order.get("discount_minor") or 0)
    shipping_minor = int(order.get("shipping_minor") or 0)
    tax_minor = int(order.get("tax_minor") or 0)
    grand_total_minor = int(order.get("grand_total_minor") or round(float(order.get("total_amount") or 0) * 100))

    summary = [
        ("Subtotal:", _fmt_paise(subtotal_minor, currency), False),
        ("Discount:", f"-{_fmt_paise(discount_minor, currency)}" if discount_minor else _fmt_paise(0, currency), False),
        ("Shipping:", _fmt_paise(shipping_minor, currency), False),
        ("Tax:", _fmt_paise(tax_minor, currency), False),
        ("Grand Total:", _fmt_paise(grand_total_minor, currency), True),
    ]
    for label, val, bold in summary:
        lines.append((350, y, label, bold, 11 if bold else 10))
        lines.append((465, y, val, bold, 11 if bold else 10))
        y -= 16

    y -= 16
    lines.append((50, y, "Thank you for your order. This is a computer-generated invoice.", False, 9))

    # Build PDF content stream
    stream_cmds = []
    for x, pos_y, text, is_bold, size in lines:
        font = "/F2" if is_bold else "/F1"
        stream_cmds.append(f"BT {font} {size} Tf 1 0 0 1 {x} {pos_y} Tm ({_pdf_escape(text)}) Tj ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1") + stream_bytes + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"6 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(pdf)
