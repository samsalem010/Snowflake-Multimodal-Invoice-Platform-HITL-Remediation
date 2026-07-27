import os
import random
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# Create landing directory
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data/landing_zone_pdfs"))
os.makedirs(OUTPUT_DIR, exist_ok=True)

VENDORS = ["Acme Corp", "Apex Logistics", "CloudScale AI", "Global Supplies LLC", "Nexus Tech"]

def build_pdf_invoice(filepath, vendor, date, inv_num, total):
    # Tier 1: Clean, structured layout
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1A365D'),
        spaceAfter=15
    )
    normal_style = styles['Normal']
    bold_style = ParagraphStyle('BoldNormal', parent=normal_style, fontName='Helvetica-Bold')
    
    elements = []
    
    # Title / Header
    elements.append(Paragraph(f"INVOICE: {inv_num}", title_style))
    elements.append(Spacer(1, 10))
    
    # Metadata Table
    meta_data = [
        [Paragraph("Vendor Name:", bold_style), Paragraph(vendor, normal_style)],
        [Paragraph("Invoice Date:", bold_style), Paragraph(date, normal_style)],
        [Paragraph("Payment Terms:", bold_style), Paragraph("Net 30", normal_style)]
    ]
    meta_table = Table(meta_data, colWidths=[120, 300])
    meta_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 20))
    
    # Line Items Table
    line_data = [
        ["Line Items", "Qty", "Price"],
        ["1. Software License Subscription", "1", f"${total * 0.7:.2f}"],
        ["2. Premium Technical Support", "1", f"${total * 0.3:.2f}"],
        ["Total Amount Due", "", f"${total:.2f}"]
    ]
    line_table = Table(line_data, colWidths=[280, 60, 80])
    line_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F7FAFC')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#2D3748')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('ALIGN', (2,0), (2,-1), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LINEBELOW', (0,0), (-1,0), 1, colors.HexColor('#E2E8F0')),
        ('FONTNAME', (0,3), (-1,3), 'Helvetica-Bold'),
        ('LINEABOVE', (0,3), (-1,3), 1, colors.HexColor('#E2E8F0')),
    ]))
    
    elements.append(line_table)
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Thank you for your business!", normal_style))
    
    doc.build(elements)

def build_pdf_edge_case(filepath, vendor, date, total_amount):
    # Tier 2: Conversational / Unstructured PDF layout
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    normal_style = styles['Normal']
    
    elements = []
    text = f"""Hey team,<br/><br/>
Attached is the balance statement for service rendered by {vendor}.<br/>
Date of invoice was {date}.<br/><br/>
Summary:<br/>
Consulting work for last sprint came out to roughly ${total_amount}.00.<br/>
Please process the Balance Owed at your earliest convenience.<br/><br/>
Best regards,<br/>
Account Rep<br/>
{vendor}"""
    
    elements.append(Paragraph(text, normal_style))
    doc.build(elements)

def build_pdf_corrupted(filepath, idx):
    # Tier 3: Corrupted payloads (either completely wrong format/plain text, or broken PDF content)
    corrupted_types = [
        ("text", "Customer Support Ticket: Password reset requested for user john.doe@example.com."),
        ("text", "INVOICE ERROR: Total Amount: [CORRUPTED_BYTES_0x442]"),
        ("pdf", "Vendor: Apex Logistics\nDate: 2026-02-12\nItems: 5x Pallets\nTotal: N/A - See supervisor")
    ]
    choice_type, content = random.choice(corrupted_types)
    
    if choice_type == "text":
        # Write plain text to a PDF file extension (this simulates a corrupt PDF file structure)
        with open(filepath, "w") as f:
            f.write(content)
    else:
        # Create a valid PDF format containing corrupted/unparsable invoice text
        doc = SimpleDocTemplate(filepath, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = [Paragraph(content.replace('\n', '<br/>'), styles['Normal'])]
        doc.build(elements)

# Main generation loop
file_count = 0

# 15 Tier 1 files
for i in range(1, 16):
    vendor = random.choice(VENDORS)
    date = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
    inv_num = f"INV-{random.randint(1000, 9999)}"
    total = round(random.uniform(150.0, 4500.0), 2)
    fname = f"tier1_clean_inv_{i:02d}.pdf"
    build_pdf_invoice(os.path.join(OUTPUT_DIR, fname), vendor, date, inv_num, total)
    file_count += 1

# 7 Tier 2 files
for i in range(1, 8):
    vendor = random.choice(VENDORS)
    date = "03/04/2026"  # Ambiguous date representation
    total_amount = random.randint(500, 3500)
    fname = f"tier2_edge_inv_{i:02d}.pdf"
    build_pdf_edge_case(os.path.join(OUTPUT_DIR, fname), vendor, date, total_amount)
    file_count += 1

# 3 Tier 3 files
for i in range(1, 4):
    fname = f"tier3_corrupted_inv_{i:02d}.pdf"
    build_pdf_corrupted(os.path.join(OUTPUT_DIR, fname), i)
    file_count += 1

print(f"Successfully generated {file_count} raw PDF documents in '{OUTPUT_DIR}/'.")
