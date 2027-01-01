import re
from urllib.parse import quote

UPI_ID_RE = re.compile(r"^[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z0-9.\-]{2,32}$")

ORDER_STATUSES = [
    "order_placed",
    "order_confirmed",
    "in_production",
    "quality_check",
    "ready_to_ship",
    "out_for_delivery",
    "delivered",
    "cancelled",
]

TRANSPORT_GATED_STATUSES = {
    "order_confirmed",
    "in_production",
    "quality_check",
    "ready_to_ship",
    "out_for_delivery",
    "delivered",
}

PAYMENT_STATUSES = [
    "pending",
    "verification_pending",
    "cod_pending",
    "paid",
    "failed",
    "refunded",
]

ORDER_STATUS_LABELS = {
    "order_placed": "Order Placed",
    "order_confirmed": "Order Confirmed",
    "in_production": "In Production",
    "quality_check": "Quality Check",
    "ready_to_ship": "Ready to Ship",
    "out_for_delivery": "Out for Delivery",
    "delivered": "Delivered",
    "cancelled": "Cancelled",
    # Legacy fallbacks
    "Pending": "Order Placed",
    "Processing": "In Production",
    "Shipped": "Out for Delivery",
    "Delivered": "Delivered",
    "Cancelled": "Cancelled",
}

PAYMENT_METHOD_LABELS = {
    "upi_qr": "UPI",
    "cod": "Cash on Delivery",
}

PAYMENT_STATUS_LABELS = {
    "pending": "Pending Payment",
    "verification_pending": "Verification Pending",
    "cod_pending": "Pay on Delivery",
    "paid": "Paid",
    "failed": "Failed",
    "refunded": "Refunded",
    # Legacy fallbacks
    "Pending": "Pending Payment",
    "Paid": "Paid",
    "Failed": "Failed",
    "Refunded": "Refunded",
    "Demo Only": "Pending Payment",
}


def is_valid_upi_id(upi_id: str) -> bool:
    """Validate a UPI VPA (e.g., merchant@okaxis or store@ybl)."""
    if not upi_id or not isinstance(upi_id, str):
        return False
    return bool(UPI_ID_RE.match(upi_id.strip()))


def is_upi_ready(settings: dict) -> tuple[bool, str | None]:
    """Return (True, None) only when store UPI settings are valid and currency is INR."""
    if not settings:
        return False, "Store payment settings are not configured."
    if not bool(settings.get("upi_enabled")):
        return False, "UPI QR payment is currently disabled in store settings."
    if (settings.get("currency") or "").upper() != "INR":
        return False, f"UPI QR is only available when store currency is INR (current: {settings.get('currency')})."
    if not is_valid_upi_id(settings.get("upi_id") or ""):
        return False, "Merchant UPI ID is missing or invalid. Configure a valid UPI ID in Admin Settings."
    if not (settings.get("upi_payee_name") or "").strip():
        return False, "Merchant payee name is missing in Admin Settings."
    return True, None


def calculate_cart_totals(items, settings: dict, discount_minor: int = 0) -> dict:
    """Calculate cart totals strictly in integer minor currency units (paise)."""
    subtotal_minor = 0
    for item in items or []:
        if "unit_price_minor" in item and item["unit_price_minor"]:
            unit_minor = int(item["unit_price_minor"])
        else:
            unit_minor = int(round(float(item["price"]) * 100))
        qty = int(item["quantity"])
        subtotal_minor += unit_minor * qty

    discount_minor = max(0, min(int(discount_minor or 0), subtotal_minor))
    shipping_minor = int(settings.get("shipping_minor") or 0) if subtotal_minor > 0 else 0
    taxable_minor = subtotal_minor - discount_minor
    tax_rate_bps = int(settings.get("tax_rate_bps") or 0)
    tax_minor = (taxable_minor * tax_rate_bps + 5000) // 10000 if tax_rate_bps > 0 else 0
    grand_total_minor = subtotal_minor - discount_minor + shipping_minor + tax_minor

    return {
        "subtotal_minor": subtotal_minor,
        "discount_minor": discount_minor,
        "shipping_minor": shipping_minor,
        "tax_minor": tax_minor,
        "grand_total_minor": grand_total_minor,
    }


def format_minor(amount_minor: int, currency: str = "INR") -> str:
    symbol = "₹" if (currency or "INR").upper() == "INR" else f"{currency.upper()} "
    return f"{symbol}{int(amount_minor or 0) / 100:,.2f}"


def build_upi_uri(order: dict, settings: dict) -> str:
    """Build an NPCI-compatible upi://pay deep-link URI from the saved order snapshot and store settings."""
    upi_id = (settings.get("upi_id") or "").strip()
    payee_name = (settings.get("upi_payee_name") or "CLAY CART").strip()
    order_number = order.get("order_number") or f"CC-{int(order['id']):05d}"

    payable_minor = int(order.get("grand_total_minor") or round(float(order.get("total_amount", 0)) * 100))

    rupees = f"{payable_minor / 100:.2f}"
    # Keep '@' unencoded in pa= for maximum compatibility across GPay, PhonePe, Paytm, and BHIM.
    # Omit merchant-only 'tr=' so personal UPI handles (e.g. @ybl, @okaxis) do not fail validation.
    return (
        f"upi://pay?pa={quote(upi_id, safe='@._-')}"
        f"&pn={quote(payee_name)}"
        f"&am={rupees}"
        f"&cu=INR"
        f"&tn={quote(f'Clay Cart {order_number}')}"
    )


def can_advance_to_status(order: dict, target_status: str) -> tuple[bool, str | None]:
    """Enforce order lifecycle and payment verification rules."""
    if target_status not in ORDER_STATUSES:
        return False, "Invalid order status."

    current_status = order.get("order_status")
    if current_status in ("cancelled", "Cancelled") and target_status != "cancelled":
        return False, "A cancelled order cannot be reopened."
    if current_status in ("delivered", "Delivered") and target_status != "delivered":
        return False, "A delivered order cannot be moved back or cancelled."

    if target_status in TRANSPORT_GATED_STATUSES:
        method = order.get("payment_method")
        p_status = order.get("payment_status")
        if method == "upi_qr" and p_status != "paid":
            return False, "UPI payment must be verified as paid before confirming or dispatching this order."

    return True, None


# ---------------------------------------------------------------------------
# Pure-Python QR Code SVG Generator (ISO/IEC 18004 Byte mode, ECC Level L)
# Supports versions 1..10 (up to 271 bytes, ample for UPI URIs)
# ---------------------------------------------------------------------------
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_gen_poly(deg: int) -> list[int]:
    poly = [1]
    for i in range(deg):
        nxt = [0] * (len(poly) + 1)
        factor = _GF_EXP[i]
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, factor)
        poly = nxt
    return poly


def _rs_encode(data: list[int], ecc_len: int) -> list[int]:
    gen = _rs_gen_poly(ecc_len)
    res = list(data) + [0] * ecc_len
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


# (version, total_data_codewords, ecc_per_block, g1_blocks, g1_data, g2_blocks, g2_data, align_centers)
_QR_VERSIONS_L = [
    (1, 19, 7, 1, 19, 0, 0, []),
    (2, 34, 10, 1, 34, 0, 0, [6, 18]),
    (3, 55, 15, 1, 55, 0, 0, [6, 22]),
    (4, 80, 20, 1, 80, 0, 0, [6, 26]),
    (5, 108, 26, 1, 108, 0, 0, [6, 30]),
    (6, 136, 18, 2, 68, 0, 0, [6, 34]),
    (7, 156, 20, 2, 78, 0, 0, [6, 22, 38]),
    (8, 194, 24, 2, 97, 0, 0, [6, 24, 42]),
    (9, 232, 30, 2, 116, 0, 0, [6, 26, 46]),
    (10, 274, 18, 2, 68, 2, 69, [6, 28, 50]),
]

_FORMAT_STRINGS_L = [
    0b111011111000100,
    0b111001011110011,
    0b111110110101010,
    0b111100010011101,
    0b110011000101111,
    0b110001100011000,
    0b110110001000001,
    0b110100101110110,
]

_VERSION_STRINGS = {
    7: 0x07C94,
    8: 0x085BC,
    9: 0x09A99,
    10: 0x0A4D3,
}


def _encode_qr_matrix(text: str) -> list[list[bool]]:
    raw = text.encode("utf-8")
    ver_info = None
    for spec in _QR_VERSIONS_L:
        ver, total_data = spec[0], spec[1]
        cc_bits = 8 if ver <= 9 else 16
        cap_bits = total_data * 8
        needed_bits = 4 + cc_bits + len(raw) * 8
        if needed_bits <= cap_bits:
            ver_info = spec
            break
    if ver_info is None:
        raise ValueError("URI too long for QR version 10")

    ver, total_data, ecc_len, g1_b, g1_d, g2_b, g2_d, align = ver_info
    size = ver * 4 + 17

    # Bit stream: Byte mode (0100) + length + payload + terminator + padding
    bits: list[int] = [0, 1, 0, 0]
    cc_bits = 8 if ver <= 9 else 16
    for shift in range(cc_bits - 1, -1, -1):
        bits.append((len(raw) >> shift) & 1)
    for b in raw:
        for shift in range(7, -1, -1):
            bits.append((b >> shift) & 1)
    cap_bits = total_data * 8
    for _ in range(min(4, cap_bits - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)
    pad_bytes = [0xEC, 0x11]
    pad_idx = 0
    while len(bits) < cap_bits:
        pb = pad_bytes[pad_idx % 2]
        for shift in range(7, -1, -1):
            bits.append((pb >> shift) & 1)
        pad_idx += 1

    codewords = [
        sum(bits[i + j] << (7 - j) for j in range(8))
        for i in range(0, len(bits), 8)
    ]

    # Split into blocks and compute ECC
    data_blocks: list[list[int]] = []
    ecc_blocks: list[list[int]] = []
    offset = 0
    for count, length in ((g1_b, g1_d), (g2_b, g2_d)):
        for _ in range(count):
            blk = codewords[offset:offset + length]
            offset += length
            data_blocks.append(blk)
            ecc_blocks.append(_rs_encode(blk, ecc_len))

    interleaved: list[int] = []
    max_d = max(len(b) for b in data_blocks)
    for i in range(max_d):
        for blk in data_blocks:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ecc_len):
        for blk in ecc_blocks:
            interleaved.append(blk[i])

    final_bits: list[int] = []
    for cw in interleaved:
        for shift in range(7, -1, -1):
            final_bits.append((cw >> shift) & 1)

    grid = [[False] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    def set_mod(r: int, c: int, val: bool):
        grid[r][c] = val
        reserved[r][c] = True

    def place_finder(r0: int, c0: int):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_inner = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_mod(r, c, in_outer and (on_border or in_inner))

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment patterns
    for r0 in align:
        for c0 in align:
            if reserved[r0][c0]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)
                    set_mod(r0 + dr, c0 + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        if not reserved[6][i]:
            set_mod(6, i, i % 2 == 0)
        if not reserved[i][6]:
            set_mod(i, 6, i % 2 == 0)

    # Dark module & format/version reserve
    set_mod(size - 8, 8, True)
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(8):
        reserved[8][size - 1 - i] = True
        reserved[size - 1 - i][8] = True

    if ver >= 7:
        v_bits = _VERSION_STRINGS[ver]
        for i in range(18):
            bit = bool((v_bits >> i) & 1)
            r, c = i // 3, size - 11 + (i % 3)
            set_mod(r, c, bit)
            set_mod(c, r, bit)

    # Place data bits
    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    val = bool(final_bits[bit_idx]) if bit_idx < len(final_bits) else False
                    grid[r][c] = val
                    bit_idx += 1
        upward = not upward
        col -= 2

    # Apply mask 0 ((r + c) % 2 == 0) for simplicity and determinism
    mask_id = 0
    for r in range(size):
        for c in range(size):
            if not reserved[r][c] and (r + c) % 2 == 0:
                grid[r][c] = not grid[r][c]

    # Write format info (ISO/IEC 18004 Section 7.9.1, MSB-first)
    fmt = _FORMAT_STRINGS_L[mask_id]
    # Copy 1 around top-left finder: (8,0..5), (8,7), (8,8), (7,8), (5..0,8)
    for i in range(15):
        bit = bool((fmt >> (14 - i)) & 1)
        if i < 6:
            grid[8][i] = bit
        elif i == 6:
            grid[8][7] = bit
        elif i == 7:
            grid[8][8] = bit
        elif i == 8:
            grid[7][8] = bit
        else:
            grid[14 - i][8] = bit

    # Copy 2 around bottom-left and top-right finders:
    # (size-1..size-7, 8) for bits 14..8, then (8, size-8..size-1) for bits 7..0
    for i in range(15):
        bit = bool((fmt >> (14 - i)) & 1)
        if i < 7:
            grid[size - 1 - i][8] = bit
        else:
            grid[8][size - 15 + i] = bit

    return grid


def generate_qr_svg(data: str, module_px: int = 6, border: int = 4) -> str:
    """Render a crisp, ISO-compliant inline <svg> QR code (4-module quiet zone)."""
    matrix = _encode_qr_matrix(data)
    n = len(matrix)
    total = (n + border * 2) * module_px
    # Merge adjacent dark modules per row for smaller, sharper SVG rendering.
    paths = []
    for r in range(n):
        c = 0
        while c < n:
            if matrix[r][c]:
                start = c
                while c < n and matrix[r][c]:
                    c += 1
                x = (start + border) * module_px
                y = (r + border) * module_px
                w = (c - start) * module_px
                paths.append(f"M{x},{y}h{w}v{module_px}h-{w}z")
            else:
                c += 1
    return (
        f'<svg class="qr-code-svg" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {total} {total}" width="240" height="240" '
        f'shape-rendering="crispEdges" role="img" aria-label="UPI Payment QR Code" '
        f'style="display:block;max-width:100%;height:auto;background:#ffffff;">'
        f'<rect width="{total}" height="{total}" fill="#ffffff"/>'
        f'<path d="{"".join(paths)}" fill="#000000"/>'
        f'</svg>'
    )
