import os
import random
from datetime import datetime, timedelta

# Create landing directory
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../data/landing_zone"))
os.makedirs(OUTPUT_DIR, exist_ok=True)

VENDORS = ["Acme Corp", "Apex Logistics", "CloudScale AI", "Global Supplies LLC", "Nexus Tech"]

def generate_clean_invoice(idx):
    vendor = random.choice(VENDORS)
    date = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
    inv_num = f"INV-{random.randint(1000, 9999)}"
    total = round(random.uniform(150.0, 4500.0), 2)
    
    content = f"""==================================================
INVOICE: {inv_num}
Vendor Name: {vendor}
Invoice Date: {date}
==================================================
Line Items:
1. Software License Subscription - Qty: 1 - Price: ${total * 0.7:.2f}
2. Premium Technical Support     - Qty: 1 - Price: ${total * 0.3:.2f}

--------------------------------------------------
Total Amount Due: ${total:.2f}
Payment Terms: Net 30
Thank you for your business!
=================================================="""
    return content, f"tier1_clean_inv_{idx:02d}.txt"

def generate_edge_case_invoice(idx):
    vendor = random.choice(VENDORS)
    # Casual format, altered keys, ambiguous date format
    content = f"""Hey team,

Attached is the balance statement for service rendered by {vendor}.
Date of invoice was 03/04/2026.

Summary:
Consulting work for last sprint came out to roughly ${random.randint(500, 3500)}.00.
Please process the Balance Owed at your earliest convenience.

Best regards,
Account Rep
{vendor}"""
    return content, f"tier2_edge_inv_{idx:02d}.txt"

def generate_corrupted_payload(idx):
    # Missing crucial total amount, truncated body, or completely wrong document type
    corrupted_types = [
        "Customer Support Ticket: Password reset requested for user john.doe@example.com.",
        "INVOICE ERROR: Total Amount: [CORRUPTED_BYTES_0x442]",
        "Vendor: Apex Logistics\nDate: 2026-02-12\nItems: 5x Pallets\nTotal: N/A - See supervisor"
    ]
    content = random.choice(corrupted_types)
    return content, f"tier3_corrupted_inv_{idx:02d}.txt"

# Generate dataset
file_count = 0

# 15 Tier 1 files
for i in range(1, 16):
    text, fname = generate_clean_invoice(i)
    with open(os.path.join(OUTPUT_DIR, fname), "w") as f:
        f.write(text)
    file_count += 1

# 7 Tier 2 files
for i in range(1, 8):
    text, fname = generate_edge_case_invoice(i)
    with open(os.path.join(OUTPUT_DIR, fname), "w") as f:
        f.write(text)
    file_count += 1

# 3 Tier 3 files
for i in range(1, 4):
    text, fname = generate_corrupted_payload(i)
    with open(os.path.join(OUTPUT_DIR, fname), "w") as f:
        f.write(text)
    file_count += 1

print(f"Successfully generated {file_count} raw documents in '{OUTPUT_DIR}/'.")
