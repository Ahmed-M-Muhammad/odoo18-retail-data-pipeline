"""
Odoo 18 Retail Product Master & Variant Import Pipeline
Demonstrates production-tested Odoo 18 master data rules:
  1. Price-split logic (same product with different prices by size -> separate templates)
  2. Multi-color variant grouping (same product + same price -> 1 template with Color variants)
  3. Standardized 3-letter Color + Size unique Internal References (e.g., VND001-BLK-L)
  4. Multi-attribute two-row Odoo 18 import layout (no empty attribute lines, no spaces after commas)
  5. Exact Odoo 18 field headers: Vendors/Vendor, Available in POS, Description (Internal Notes)
"""
import csv
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "sample_data")
os.makedirs(DATA_DIR, exist_ok=True)

COLOR_3 = {
    "Black": "BLK", "Blue": "BLU", "Navy": "NVY", "Pink": "PNK",
    "Purple": "PRP", "Gold": "GLD", "Green": "GRN", "Orange": "ORG",
}
SIZE_SHORT = {"Large": "L", "Medium": "M", "Small": "S", "One Size": "OS", "100ml": "100ML", "10ml": "10ML"}

# 100% synthetic anonymized supplier rows
SYNTHETIC_CATALOG = [
    {"Vendor": "Veloce Leather", "VCode": "VEL", "Title": "Nomad Travel Bag", "Size": "Large", "Color": "Black", "SKU": "VL-101", "Price": 580, "Cat": "Consignment / Bags", "SubCat": "Bags", "POSCat": "Bags"},
    {"Vendor": "Veloce Leather", "VCode": "VEL", "Title": "Nomad Travel Bag", "Size": "Medium", "Color": "Black", "SKU": "VL-102", "Price": 480, "Cat": "Consignment / Bags", "SubCat": "Bags", "POSCat": "Bags"},
    {"Vendor": "Veloce Leather", "VCode": "VEL", "Title": "Canvas Zip Pouch", "Size": "Medium", "Color": "Black", "SKU": "VL-201", "Price": 210, "Cat": "Consignment / Bags", "SubCat": "Pouches", "POSCat": "Bags"},
    {"Vendor": "Veloce Leather", "VCode": "VEL", "Title": "Canvas Zip Pouch", "Size": "Medium", "Color": "Navy", "SKU": "VL-202", "Price": 210, "Cat": "Consignment / Bags", "SubCat": "Pouches", "POSCat": "Bags"},
    {"Vendor": "Veloce Leather", "VCode": "VEL", "Title": "Canvas Zip Pouch", "Size": "Medium", "Color": "Pink", "SKU": "VL-203", "Price": 210, "Cat": "Consignment / Bags", "SubCat": "Pouches", "POSCat": "Bags"},
    {"Vendor": "Casa Lumina", "VCode": "CLM", "Title": "Sculpted Drop Choker", "Size": "One Size", "Color": "Gold", "SKU": "CL-301", "Price": 1850, "Cat": "Consignment / Jewelry", "SubCat": "Choker", "POSCat": "Jewelry"},
    {"Vendor": "Maison Verve", "VCode": "MVR", "Title": "Amber Musk Eau de Parfum", "Size": "100ml", "Color": "", "SKU": "MV-401", "Price": 920, "Cat": "Consignment / Perfumes", "SubCat": "Fragrance", "POSCat": "Perfumes"},
    {"Vendor": "Maison Verve", "VCode": "MVR", "Title": "Amber Musk Eau de Parfum", "Size": "10ml", "Color": "", "SKU": "MV-402", "Price": 195, "Cat": "Consignment / Perfumes", "SubCat": "Fragrance", "POSCat": "Perfumes"},
]

def build_odoo18_import_files():
    # Group by (Title, Price) so different prices split into separate Odoo templates
    groups = {}
    for row in SYNTHETIC_CATALOG:
        key = (row["Title"], row["Price"])
        groups.setdefault(key, []).append(row)

    # Detect titles with multiple price points to append Size to product name
    title_prices = {}
    for title, price in groups:
        title_prices.setdefault(title, set()).add(price)

    template_rows = []
    variant_ref_rows = []
    model_seq = {}

    for (title, price), items in groups.items():
        vcode = items[0]["VCode"]
        model_seq[vcode] = model_seq.get(vcode, 0) + 1
        base_ref = f"{vcode}{model_seq[vcode]:03d}"

        needs_split = len(title_prices[title]) > 1
        odoo_name = f"{title} - {items[0]['Size']}" if (needs_split and items[0]["Size"]) else title

        colors = sorted({it["Color"] for it in items if it["Color"]})
        sizes = sorted({it["Size"] for it in items if it["Size"]})
        is_multi_variant = len(colors) > 1 or len(sizes) > 1

        attrs = []
        if colors:
            attrs.append(("Color", ",".join(colors)))  # No spaces after comma (Odoo 18 M2M rule!)
        if sizes:
            attrs.append(("Size", ",".join(SIZE_SHORT.get(s, s) for s in sizes)))

        single_iref = ""
        if not is_multi_variant:
            parts = [base_ref]
            if colors: parts.append(COLOR_3.get(colors[0], colors[0][:3].upper()))
            if sizes: parts.append(SIZE_SHORT.get(sizes[0], sizes[0].upper()))
            single_iref = "-".join(parts)

        base_row = {
            "Name": odoo_name,
            "Internal Reference": single_iref,
            "Product Type": "Goods",
            "Available in POS": "TRUE",
            "Track Inventory": "TRUE",
            "Invoicing Policy": "Delivered quantities",
            "Unit of Measure": "Units",
            "Sales Price": f"{price:.2f}",
            "Cost": f"{price:.2f}",
            "Product Category": items[0]["Cat"],
            "Sub Category": items[0]["SubCat"],
            "Point of Sale Category": items[0]["POSCat"],
            "Vendors/Vendor": items[0]["Vendor"],
            "Product Attributes/Attribute": attrs[0][0] if attrs else "",
            "Product Attributes/Values": attrs[0][1] if attrs else "",
        }
        template_rows.append(base_row)

        # Second attribute goes on a continuation row with blank product fields
        for extra_attr, extra_val in attrs[1:]:
            cont = {k: "" for k in base_row}
            cont["Product Attributes/Attribute"] = extra_attr
            cont["Product Attributes/Values"] = extra_val
            template_rows.append(cont)

        # Build Step-2 Variant Internal Ref update table for multi-variant models
        if is_multi_variant:
            for it in sorted(items, key=lambda x: x["Color"]):
                parts = [base_ref]
                if it["Color"]: parts.append(COLOR_3.get(it["Color"], it["Color"][:3].upper()))
                if it["Size"]: parts.append(SIZE_SHORT.get(it["Size"], it["Size"].upper()))
                variant_ref_rows.append({
                    "External ID": "<Paste from Odoo Product Variants Export>",
                    "Display Name": f"{odoo_name} ({it['Color']})",
                    "Internal Reference": "-".join(parts),
                    "Supplier SKU": it["SKU"],
                    "Cost": f"{it['Price']:.2f}",
                })

    p1 = os.path.join(DATA_DIR, "01_Odoo18_Product_Template_Import.csv")
    with open(p1, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(template_rows[0].keys()))
        w.writeheader()
        w.writerows(template_rows)

    p2 = os.path.join(DATA_DIR, "02_Odoo18_Variant_InternalRef_Update.csv")
    with open(p2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(variant_ref_rows[0].keys()))
        w.writeheader()
        w.writerows(variant_ref_rows)

    print(f"Odoo 18 Pipeline complete: {len(template_rows)} template rows -> {p1}; {len(variant_ref_rows)} variant update rows -> {p2}")

if __name__ == "__main__":
    build_odoo18_import_files()
