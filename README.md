# Odoo 18 Retail Master Data & Variant Import Pipeline

A production-tested Python toolkit for transforming raw vendor catalogs into clean, error-free **Odoo 18** import files — engineered to eliminate the most common Odoo 18 import failures in multi-brand retail operations.

> **Confidentiality Notice:** All vendor catalogs and SKUs in this repository are 100% synthetic (`Veloce Leather`, `Casa Lumina`, `Maison Verve`).

---

## ✅ Odoo 18 Governance & Pitfalls Solved Automatically

| Odoo 18 Pitfall | How This Pipeline Solves It |
|---|---|
| `No matching record found in field 'Vendors'` | Uses exact relational header **`Vendors/Vendor`** (`seller_ids/partner_id`) instead of `Vendors`. |
| `Internal Notes` / `Point of Sale` not mapping | Maps to exact Odoo 18 import labels: **`Description`** and **`Available in POS`** + **`Point of Sale Category`**. |
| `No matching records found` on comma-separated variants | Strips spaces after commas (`Black,Navy,Pink` instead of `Black, Navy, Pink`). |
| Empty attribute lines blocking import | Never emits `Attribute` rows without `Values`; places secondary attributes (`Size`) cleanly on Odoo continuation rows. |
| Duplicate `Internal Reference` across color variants | Uses a two-step workflow: Template creation (`01_Odoo18_Product_Template_Import.csv`) → Variant update (`02_Odoo18_Variant_InternalRef_Update.csv`) with **3-letter color + size unique codes** (`VEL003-BLK-M`, `VEL003-NVY-M`, `VEL003-PNK-M`) preventing 2-letter collisions (`Black`/`Blue` = `BL`). |
| Excel 32,767-char cell limit breaking Base64 image imports | Uses UTF-8 **CSV** for Base64-encoded product & variant image updates matched strictly by Odoo `External ID`. |

---

## ▶️ Quick Start

```bash
python scripts/odoo18_import_pipeline.py
```
