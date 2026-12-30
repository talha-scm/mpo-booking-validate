# MPO Booking Validator

Python pre-check for Material Purchase Order (MPO) booking CSVs before final sign-off.

## Current Repo Files
- `src/validate_mpo.py` — validates bookings against approved rates and splits clean vs. flagged rows.
- `master_data.csv` — reference unit prices by `Item_Code`.
- `mpo_booking_sample_data.csv` — sample MPO booking rows.

## What It Checks
- Missing `Job_ID`, `PO_Number`, `Item_Code`, or `Supplier`
- Duplicate `(PO_Number, Item_Code)` pairs
- Non-numeric or non-positive quantities
- `Total_Amount` vs. `Order_Qty * Unit_Price` mismatches
- Price variance > 2% against `master_data.csv` (or missing item codes)

## Run
Run `src/validate_mpo.py` from the repo root (or adjust the CSV paths in `__main__` if running from `src/`).

## Notes
CSV-based only; real booking PDFs and raw Excel sheets still need manual reconciliation.
