# ================================================
# IMPORTS
# ================================================
import pdfplumber
import os
from fuzzywuzzy import fuzz
import warnings

# ================================================
# SUPPRESS FONT WARNINGS
# ================================================
warnings.filterwarnings("ignore")

# ================================================
# CONFIGURATION
# ================================================
INVOICE_FOLDER = 'invoices'
PO_FOLDER = 'POs'
MATCH_THRESHOLD = 80  # fuzzy matching threshold for item names

# ================================================
# FUNCTION TO EXTRACT ITEMS AND QUANTITIES FROM TABLES
# ================================================
def extract_items_from_table(pdf_file):
    """
    Reads a PDF and extracts items and quantities from tables.
    Automatically detects columns by looking at header names.
    Returns a list of dictionaries: [{'item': 'Widget A', 'qty': '10'}, ...]
    """
    extracted_items = []

    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                if not table or len(table) < 2:
                    continue  # skip empty or too short tables

                header = [str(cell).strip().lower() for cell in table[0]]  # first row = header
                try:
                    # Find indices for item and quantity columns
                    item_col = next(i for i, h in enumerate(header) if 'item' in h or 'description' in h)
                    qty_col = next(i for i, h in enumerate(header) if 'qty' in h or 'quantity' in h)
                except StopIteration:
                    # Cannot find columns, skip table
                    continue

                # Extract rows (skip header)
                for row in table[1:]:
                    if row[item_col] and row[qty_col]:
                        extracted_items.append({
                            'item': str(row[item_col]).strip(),
                            'qty': str(row[qty_col]).strip()
                        })
    return extracted_items

# ================================================
# FUNCTION TO COMPARE INVOICE AND PO ITEMS REGARDLESS OF ORDER
# ================================================
def compare_items(invoice_items, po_items):
    """
    Compares items between invoice and PO regardless of order.
    Prints matches and mismatches.
    """
    po_items_copy = po_items.copy()

    for inv in invoice_items:
        inv_item = inv['item']
        inv_qty = inv['qty']
        matched = False

        for po in po_items_copy:
            po_item = po['item']
            po_qty = po['qty']

            item_score = fuzz.partial_ratio(inv_item.lower(), po_item.lower())
            if item_score >= MATCH_THRESHOLD and inv_qty == po_qty:
                print(f"✅ Match: {inv_item} - Quantity: {inv_qty}")
                po_items_copy.remove(po)  # remove matched PO item
                matched = True
                break

        if not matched:
            print(f"❌ Mismatch for Invoice Item: {inv_item} - Quantity: {inv_qty}")
            # Optional: check if item exists but quantity differs
            for po in po_items_copy:
                item_score = fuzz.partial_ratio(inv_item.lower(), po['item'].lower())
                if item_score >= MATCH_THRESHOLD:
                    print(f"   Quantity mismatch -> PO Quantity: {po['qty']}")

    # Remaining PO items that were not matched
    for po in po_items_copy:
        print(f"❌ PO Item not in invoice: {po['item']} - Quantity: {po['qty']}")

# ================================================
# MAIN SCRIPT
# ================================================
for invoice_file in os.listdir(INVOICE_FOLDER):
    if invoice_file.lower().endswith('.pdf'):
        invoice_path = os.path.join(INVOICE_FOLDER, invoice_file)
        invoice_items = extract_items_from_table(invoice_path)

        for po_file in os.listdir(PO_FOLDER):
            if po_file.lower().endswith('.pdf'):
                po_path = os.path.join(PO_FOLDER, po_file)
                po_items = extract_items_from_table(po_path)

                print(f"\n--- Comparing Invoice '{invoice_file}' with PO '{po_file}' ---")
                compare_items(invoice_items, po_items)
