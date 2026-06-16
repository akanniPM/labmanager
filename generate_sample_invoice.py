"""Generate a realistic sample wholesale purchase invoice PDF for testing the FixFlow PDF Importer."""
import os

# We'll build a proper PDF using basic PDF operators (no extra dependencies needed)
def generate_invoice_pdf(output_path):
    """Generate a text-based PDF invoice that pypdf can extract text from."""
    
    # --- PDF page content stream (text drawing commands) ---
    lines = []
    y = 750  # Start near top of page

    def add_text(x, ypos, text, size=11, bold=False):
        font = "/F2" if bold else "/F1"
        lines.append(f"BT {font} {size} Tf {x} {ypos} Td ({text}) Tj ET")

    def add_line(x1, y1, x2, y2):
        lines.append(f"{x1} {y1} m {x2} {y2} l S")

    # Header
    add_text(72, y, "SKYLINE ELECTRONICS WHOLESALE LTD", 16, bold=True)
    y -= 18
    add_text(72, y, "45 Ikeja Computer Village, Lagos, Nigeria", 9)
    y -= 14
    add_text(72, y, "Tel: +234 802 345 6789  |  Email: sales@skylineelectronics.ng", 9)
    y -= 30

    # Invoice title
    add_text(72, y, "WHOLESALE PURCHASE INVOICE", 14, bold=True)
    y -= 22

    # Invoice metadata
    add_text(72, y, "Invoice Number: INV-SKY-2026-0847", 11, bold=True)
    y -= 16
    add_text(72, y, "Date: 15 June 2026", 10)
    y -= 16
    add_text(72, y, "Supplier: Skyline Electronics Wholesale Ltd", 10)
    y -= 16
    add_text(72, y, "Buyer: FixFlow Repair Hub - Abuja Branch", 10)
    y -= 28

    # Divider
    add_line(72, y, 540, y)
    y -= 20

    # Table header
    add_text(72, y, "ITEM", 10, bold=True)
    add_text(280, y, "QTY", 10, bold=True)
    add_text(340, y, "UNIT COST (NGN)", 10, bold=True)
    add_text(460, y, "LINE TOTAL (NGN)", 10, bold=True)
    y -= 6
    add_line(72, y, 540, y)
    y -= 18

    # Invoice line items (realistic Nigerian phone repair parts)
    items = [
        ("iPhone 13 OLED Screen Assembly",    3,  45000),
        ("iPhone 11 LCD Screen",              5,  12000),
        ("Samsung Galaxy A54 LCD Display",    4,  18000),
        ("Samsung Galaxy S22 Battery",       10,   3500),
        ("iPhone 11 Battery Replacement",     8,   2500),
        ("USB-C Charging Port Flex Cable",   15,   1200),
        ("iPhone 13 Rear Camera Module",      3,  22000),
        ("Tecno Spark 10 Screen Assembly",    6,   8500),
        ("Universal Phone Repair Tool Kit",   2,   5000),
        ("Anti-Static Wrist Strap Pack",      5,    800),
    ]

    subtotal = 0
    for name, qty, cost in items:
        total = qty * cost
        subtotal += total
        add_text(72, y, name, 10)
        add_text(290, y, str(qty), 10)
        add_text(360, y, f"{cost:,.0f}", 10)
        add_text(475, y, f"{total:,.0f}", 10)
        y -= 18

    y -= 6
    add_line(72, y, 540, y)
    y -= 22

    # Totals
    add_text(340, y, "Subtotal:", 11, bold=True)
    add_text(470, y, f"NGN {subtotal:,.0f}", 11)
    y -= 18

    vat = int(subtotal * 0.075)
    add_text(340, y, "VAT (7.5%):", 10)
    add_text(470, y, f"NGN {vat:,.0f}", 10)
    y -= 18

    grand_total = subtotal + vat
    add_text(340, y, "GRAND TOTAL:", 12, bold=True)
    add_text(465, y, f"NGN {grand_total:,.0f}", 12, bold=True)
    y -= 30

    add_line(72, y, 540, y)
    y -= 22

    # Payment terms
    add_text(72, y, "Payment Terms: Cash on Delivery", 9)
    y -= 14
    add_text(72, y, "Bank: GTBank  |  Account: 0123456789  |  Skyline Electronics Ltd", 9)
    y -= 28
    add_text(72, y, "Thank you for your business!", 10, bold=True)

    # Join all content stream commands
    stream_content = "\n".join(lines)
    stream_bytes = stream_content.encode("latin-1")
    stream_length = len(stream_bytes)

    # --- Assemble the full PDF structure ---
    pdf_objects = []
    
    # Object 1: Catalog
    pdf_objects.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj")
    
    # Object 2: Pages
    pdf_objects.append("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj")
    
    # Object 3: Page
    pdf_objects.append(
        "3 0 obj\n"
        "<< /Type /Page\n"
        "   /Parent 2 0 R\n"
        "   /MediaBox [0 0 612 792]\n"
        "   /Resources << /Font <<\n"
        "     /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
        "     /F2 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\n"
        "   >> >>\n"
        "   /Contents 4 0 R\n"
        ">>\nendobj"
    )
    
    # Object 4: Content stream
    pdf_objects.append(
        f"4 0 obj\n<< /Length {stream_length} >>\nstream\n"
        f"{stream_content}\n"
        f"endstream\nendobj"
    )

    # Build the raw PDF bytes
    pdf_out = b"%PDF-1.4\n"
    offsets = []
    
    for obj_str in pdf_objects:
        offsets.append(len(pdf_out))
        pdf_out += obj_str.encode("latin-1") + b"\n"
    
    # Cross-reference table
    xref_offset = len(pdf_out)
    pdf_out += b"xref\n"
    pdf_out += f"0 {len(pdf_objects) + 1}\n".encode()
    pdf_out += b"0000000000 65535 f \n"
    for off in offsets:
        pdf_out += f"{off:010d} 00000 n \n".encode()
    
    # Trailer
    pdf_out += b"trailer\n"
    pdf_out += f"<< /Size {len(pdf_objects) + 1} /Root 1 0 R >>\n".encode()
    pdf_out += b"startxref\n"
    pdf_out += f"{xref_offset}\n".encode()
    pdf_out += b"%%EOF\n"
    
    # Write to file
    with open(output_path, "wb") as f:
        f.write(pdf_out)
    
    print(f"[OK] Sample invoice PDF generated: {output_path}")
    print(f"     File size: {len(pdf_out):,} bytes")
    print(f"     Contains {len(items)} line items, Grand Total: NGN {grand_total:,.0f}")


if __name__ == "__main__":
    output = os.path.join(os.path.dirname(__file__), "sample_invoice.pdf")
    generate_invoice_pdf(output)
