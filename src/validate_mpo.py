import csv
import os


def load_rates(path):
    rates = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["Item_Code"].strip()
            raw_price = row["Approved_Unit_Price"].strip()
            if code and raw_price:
                rates[code] = float(raw_price)
    return rates


def validate_bookings(mpo_path, rates_path, clean_path, exceptions_path):
    rates = load_rates(rates_path)
    seen_keys = set()
    clean_rows = []
    exceptions = []

    with open(mpo_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            issues = []
            job_id = row["Job_ID"].strip()
            po_num = row["PO_Number"].strip()
            item_code = row["Item_Code"].strip()
            supplier = row["Supplier"].strip()

            if not job_id or not po_num or not item_code or not supplier:
                issues.append("Missing required field")

            key = (po_num, item_code)
            if po_num and item_code:
                if key in seen_keys:
                    issues.append("Duplicate PO + Item")
                seen_keys.add(key)

            try:
                qty = float(row["Order_Qty"].replace(",", "").strip())
                price = float(row["Unit_Price"].replace(",", "").strip())
                total = float(row["Total_Amount"].replace(",", "").strip())
            except (ValueError, AttributeError):
                issues.append("Non-numeric qty/price/total")
                qty = price = total = 0.0

            if qty <= 0:
                issues.append("Order_Qty must be > 0")

            if item_code in rates:
                approved = rates[item_code]
                if approved > 0 and abs(price - approved) / approved > 0.02:
                    issues.append(f"Price variance vs {approved}")
            else:
                issues.append("Item_Code missing from master_rates")

            if abs((qty * price) - total) > 0.01:
                issues.append("Total_Amount mismatch")

            if issues:
                row["Issues"] = " | ".join(issues)
                exceptions.append(row)
            else:
                clean_rows.append(row)

    os.makedirs(os.path.dirname(clean_path), exist_ok=True)
    base_fields = [
        "Job_ID",
        "PO_Number",
        "Item_Code",
        "Supplier",
        "Order_Qty",
        "Unit_Price",
        "Total_Amount",
    ]

    with open(clean_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=base_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(clean_rows)

    with open(exceptions_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=base_fields + ["Issues"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(exceptions)

    print(f"Clean: {len(clean_rows)} | Flagged: {len(exceptions)}")


if __name__ == "__main__":
    validate_bookings(
        "data/sample_mpo.csv",
        "data/master_rates.csv",
        "outputs/clean_mpo.csv",
        "outputs/exceptions_report.csv",
    )

