import os
import random
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFont

# Create output folder
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data/landing_zone_images"))
os.makedirs(OUTPUT_DIR, exist_ok=True)

VENDORS = ["Acme Corp", "Apex Logistics", "CloudScale AI", "Global Supplies LLC", "Nexus Tech"]

def draw_text_to_image(filename: str, text_content: str):
    """Helper to render text onto a white image canvas (Simulates a scanned receipt/invoice)."""
    # Create white canvas
    img = Image.new("RGB", (700, 900), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    y = 50
    for line in text_content.strip().split("\n"):
        draw.text((50, y), line, fill=(0, 0, 0))
        y += 25
        if y > 850:
            break
            
    filepath = os.path.join(OUTPUT_DIR, filename)
    img.save(filepath, "JPEG")

def generate_clean_image(idx):
    vendor = random.choice(VENDORS)
    date = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
    inv_num = f"INV-IMG-{random.randint(1000, 9999)}"
    total = round(random.uniform(150.0, 4500.0), 2)
    
    content = f"""==================================================
INVOICE: {inv_num}
Vendor Name: {vendor}
Invoice Date: {date}
==================================================

Line Items:
1. Cloud Infrastructure Hosting - Qty: 1 - Price: ${total * 0.7:.2f}
2. Managed Security Services   - Qty: 1 - Price: ${total * 0.3:.2f}

--------------------------------------------------
Total Amount Due: ${total:.2f}
Payment Terms: Net 30
=================================================="""
    return content, f"tier1_clean_img_{idx:02d}.jpg"

def generate_edge_case_image(idx):
    vendor = random.choice(VENDORS)
    content = f"""STATEMENT OF ACCOUNT

Hey team,

Attached is the charge statement for recent services from {vendor}.
Billing Date: 03/04/2026

Summary of Charges:
Sprint consulting work came out to roughly ${random.randint(500, 3500)}.00.

Please process the Balance Owed at your earliest convenience.

Account Manager,
{vendor}"""
    return content, f"tier2_edge_img_{idx:02d}.jpg"

def generate_corrupted_image(idx):
    corrupted_types = [
        "SUPPORT TICKET #4012\nUser reported login failure. Reset account access.",
        "INVOICE SUMMARY\nVendor: Apex Logistics\nDate: 2026-02-12\nTotal: [IMAGE BLURRED / ILLEGIBLE]",
        "RECEIPT ERROR\nTotal Amount: N/A\nReason: Scan corrupt"
    ]
    return random.choice(corrupted_types), f"tier3_corrupted_img_{idx:02d}.jpg"

# Generate 25 synthetic invoice images
file_count = 0

# 15 Tier 1 Clean Images
for i in range(1, 16):
    text, fname = generate_clean_image(i)
    draw_text_to_image(fname, text)
    file_count += 1

# 7 Tier 2 Edge Case Images
for i in range(1, 8):
    text, fname = generate_edge_case_image(i)
    draw_text_to_image(fname, text)
    file_count += 1

# 3 Tier 3 Corrupted Images
for i in range(1, 4):
    text, fname = generate_corrupted_image(i)
    draw_text_to_image(fname, text)
    file_count += 1

print(f"Successfully generated {file_count} JPG image invoices in '{OUTPUT_DIR}/'.")
