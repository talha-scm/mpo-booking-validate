import csv
import os


def _clean_text(row, field):
    value = row.get(field)
    if value is None:
        return ""
    return str(value).strip()


def _parse_number(row, field):
    raw = _clean_text(row, field).replace(",", "")
    if not raw:
        raise ValueError(f"Empty {field}")
    return float(raw)


def load_rates(path):
    rates = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            code = _clean_text(row, "Item_Code")
            raw_price = _clean_text(row, "Approved_Unit_Price").replace(",", "")
            if code and raw_price:
                try:
                    rates[code] = float(raw_price)
                except ValueError:
                    continue
    return rates


def validate_bookings(mpo_path, rates_path, clean_path, exceptions_path):
    rates = load_rates(rates_path)
    seen_keys = set()
    clean_rows = []
    exceptions = []

    base_fields = [
        "Job_ID",
        "PO_Number",
        "Item_Code",
        "Supplier",
        "Order_Qty",
        "Unit_Price",
        "Total_Amount",
    ]

    with open(mpo_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            issues = []
            normalized = {field: _clean_text(row, field) for field in base_fields}

            job_id = normalized["Job_ID"]
            po_num = normalized["PO_Number"]
            item_code = normalized["Item_Code"]
            supplier = normalized["Supplier"]

            if not job_id or not po_num or not item_code or not supplier:
                issues.append("Missing required field")

            if po_num and item_code:
                key = (po_num, item_code)
                if key in seen_keys:
                    issues.append("Duplicate PO + Item")
                seen_keys.add(key)

            numeric_ok = True
            try:
                qty = _parse_number(row, "Order_Qty")
                price = _parse_number(row, "Unit_Price")
                total = _parse_number(row, "Total_Amount")
            except ValueError:
                issues.append("Non-numeric qty/price/total")
                qty = price = total = 0.0
                numeric_ok = False

            if numeric_ok:
                if qty <= 0:
                    issues.append("Order_Qty must be > 0")

                if abs((qty * price) - total) > 0.01:
                    issues.append("Total_Amount mismatch")

            if item_code in rates:
                approved = rates[item_code]
                if numeric_ok and approved > 0 and abs(price - approved) / approved > 0.02:
                    issues.append(f"Price variance vs {approved}")
            elif item_code:
                issues.append("Item_Code missing from master_rates")

            if issues:
                out_row = dict(normalized)
                out_row["Issues"] = " | ".join(issues)
                exceptions.append(out_row)
            else:
                clean_rows.append(normalized)

    for out_path in (clean_path, exceptions_path):
        out_dir = os.path.dirname(out_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

    with open(clean_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=base_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(clean_rows)

    with open(exceptions_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=base_fields + ["Issues"], extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(exceptions)

    print(f"Clean: {len(clean_rows)} | Flagged: {len(exceptions)}")


if __name__ == "__main__":
    validate_bookings(
        "mpo_booking_sample_data.csv",
        "master_data.csv",
        "outputs/clean_mpo.csv",
        "outputs/exceptions_report.csv",
    )

