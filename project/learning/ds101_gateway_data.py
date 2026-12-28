"""Versioned Mnandi Foods synthetic data engine (server-side only).

No routes, database writes, learner code execution, or assessment activation.
Persist the exact issued archive and separate private review evidence when a
future authorised assessment service creates an attempt. Never expose the seed.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from hmac import new as hmac_new
from io import BytesIO, StringIO
import csv
import json
from random import Random
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

VERSION = "mnandi-v2.0.1"
START = date(2026, 1, 1)
END = date(2026, 6, 30)
SCHEMAS = {
    "customers": ("customer_id", "region"),
    "products": ("product_id", "category", "list_price", "standard_unit_cost", "shelf_life_days"),
    "orders": ("order_id", "customer_id", "order_timestamp", "status", "delivery_fee"),
    "order_items": ("order_item_id", "order_id", "product_id", "quantity", "actual_unit_price", "unit_cost_at_sale", "discount_amount", "batch_id"),
    "inventory": ("snapshot_id", "product_id", "batch_id", "snapshot_date", "available_quantity", "expiry_date"),
    "suppliers": ("supplier_id", "supplier_name"),
    "stock_receipts": ("receipt_id", "supplier_id", "product_id", "batch_id", "quantity", "unit_cost", "ordered_at", "promised_at", "received_at", "expiry_date"),
    "deliveries": ("delivery_id", "order_id", "distance_km", "delivery_cost", "promised_at", "completed_at", "status"),
    "wastage": ("waste_id", "product_id", "batch_id", "waste_timestamp", "quantity", "unit_cost", "reason"),
    "promotions": ("promotion_id", "product_id", "starts_at", "ends_at", "discount_rate"),
}
PRODUCTS = (
    ("Fresh produce", 2200, 5), ("Fresh produce", 1600, 4), ("Fresh produce", 2800, 6),
    ("Dairy", 2500, 5), ("Dairy", 1900, 6), ("Dairy", 3200, 7),
    ("Pantry", 3000, 42), ("Pantry", 4500, 56), ("Pantry", 2100, 35),
    ("Beverages", 1400, 35), ("Beverages", 2400, 42), ("Beverages", 3500, 56),
)
REGIONS = ("North", "South", "East", "West")

def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"

def stamp(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute)).isoformat()

def json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2) + "\n").encode("utf-8")

def csv_bytes(name, rows):
    out = StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=SCHEMAS[name], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")

def archive(files):
    """Fixed ZIP metadata; deterministic archive within the supported runtime."""
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            z.writestr(info, files[name], compress_type=ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()

@dataclass(frozen=True, repr=False)
class DatasetBundle:
    # Private evidence is deliberately separate and excluded from the ZIP.
    learner_archive: bytes
    archive_sha256: str
    reviewer_evidence: bytes

def generate_for_attempt(*, secret, participant_id, attempt_id):
    """Use a dedicated stable 32+ byte secret and authorised opaque IDs.

    Call only from the future protected service after verifying eligibility
    and attempt ownership. No client-selectable seeds or public API.
    """
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("A dedicated dataset secret of at least 32 bytes is required")
    for value in (participant_id, attempt_id):
        if not isinstance(value, str) or not value.strip() or len(value) > 128:
            raise ValueError("Nonempty opaque identifiers of at most 128 characters required")
    scope = json_bytes([VERSION, participant_id, attempt_id])
    digest = hmac_new(secret, scope, sha256).digest()
    return _generate(int.from_bytes(digest, "big"))

def generate_demo(seed):
    """Explicit deterministic practice/test fixture; never use for official attempts."""
    if type(seed) is not int or not 0 <= seed < 2**256:
        raise ValueError("Seed must be an unsigned 256-bit integer")
    return _generate(seed)

def _generate(seed):
    r = Random(seed)
    rows = {name: [] for name in SCHEMAS}
    def add(name, **record):
        if set(record) != set(SCHEMAS[name]):
            raise ValueError(f"Schema mismatch: {name}")
        rows[name].append(record)
        return record
    def key(prefix, name):
        return f"{prefix}{len(rows[name])+1:06d}"

    for i in range(96):
        add("customers", customer_id=f"C{i+1:03d}", region=REGIONS[i % 4])
    for i in range(6):
        add("suppliers", supplier_id=f"S{i+1:02d}", supplier_name=f"Synthetic supplier {i+1}")
    products = {}
    for i, (category, base, shelf) in enumerate(PRODUCTS):
        pid = f"P{i+1:02d}"
        cost = base + r.randint(-120, 120)
        price = cost * r.randint(155, 180) // 100
        products[pid] = (cost, price, shelf)
        add("products", product_id=pid, category=category, list_price=money(price),
            standard_unit_cost=money(cost), shelf_life_days=shelf)
    pids = list(products)
    promos = {}
    for month in range(1, 7):
        for pid in r.sample(pids, 4):
            discount = r.randint(5, 12) + (month - 1) * 2
            start = date(2026, month, 8)
            end = start + timedelta(days=9)
            promos[(month, pid)] = (start, end, discount)
            add("promotions", promotion_id=key("M", "promotions"), product_id=pid,
                starts_at=stamp(start, 0), ends_at=stamp(end, 23, 59),
                discount_rate=f"{discount / 100:.2f}")

    # Weekly replenishment; all receipt events generated first, then applied
    # at their actual arrival time. Stock is initially zero.
    arriving = defaultdict(list)
    batches = defaultdict(list)
    for offset in range(0, (END-START).days+1, 7):
        promised = START + timedelta(days=offset)
        m = promised.month - 1
        for index, pid in enumerate(pids):
            cost, _, shelf = products[pid]
            delay = 0 if offset == 0 else r.choices([0, 1, 2], weights=[85-7*m, 10+4*m, 5+3*m])[0]
            received = promised + timedelta(days=delay)
            if received > END:
                continue
            quantity = (r.randint(18, 26) + 3*m if index % 3 != 2
                        else r.randint(8, 13) + m)
            # Supplier costs rise, differently by product, throughout the period.
            unit_cost = cost * (100 + m*(3 + index%3) + r.randint(0, 4)) // 100
            batch = f"B{len(rows['stock_receipts'])+1:06d}"
            expiry = received + timedelta(days=shelf)
            add("stock_receipts", receipt_id=key("R", "stock_receipts"),
                supplier_id=f"S{index%6+1:02d}", product_id=pid, batch_id=batch,
                quantity=quantity, unit_cost=money(unit_cost),
                ordered_at=stamp(promised-timedelta(days=3), 8),
                promised_at=stamp(promised, 7), received_at=stamp(received, 7),
                expiry_date=expiry.isoformat())
            arriving[received].append(dict(pid=pid, batch=batch, qty=quantity,
                                           cost=unit_cost, expiry=expiry))

    monthly = {f"2026-{m:02d}": dict(revenue=0, cogs=0, fees=0, delivery_cost=0,
                                    waste=0, completed=0, unfulfilled=0,
                                    cancelled=0) for m in range(1, 7)}
    for offset in range((END-START).days+1):
        day = START + timedelta(days=offset)
        m = day.month - 1
        stats = monthly[day.strftime("%Y-%m")]
        touched = {}
        for b in arriving[day]:
            batches[b["pid"]].append(b)
            touched[b["batch"]] = b
        # Expire at start of expiry day, before sale. No sale of expired goods.
        for pid in pids:
            for b in batches[pid]:
                if b["qty"] and b["expiry"] <= day:
                    q = b["qty"]
                    add("wastage", waste_id=key("W", "wastage"), product_id=pid,
                        batch_id=b["batch"], waste_timestamp=stamp(day, 8),
                        quantity=q, unit_cost=money(b["cost"]), reason="expired")
                    stats["waste"] += q*b["cost"]
                    b["qty"] = 0
                    touched[b["batch"]] = b
        # More attempted orders each month; fulfilled demand remains censored
        # by inventory. Requested quantities on unfulfilled orders are not sales.
        for j in range(6 + 2*m):
            oid = key("O", "orders")
            cid = r.choice(rows["customers"])["customer_id"]
            requests = [(pid, r.randint(1, 3)) for pid in r.sample(pids, r.randint(1, 3))]
            enough = all(sum(b["qty"] for b in batches[pid] if b["expiry"] > day) >= q
                         for pid, q in requests)
            status = "cancelled" if r.randrange(20) == 0 else "completed" if enough else "unfulfilled"
            fee = r.choice([1500, 2000, 2500]) if status == "completed" else 0
            add("orders", order_id=oid, customer_id=cid,
                order_timestamp=stamp(day, 9, j), status=status, delivery_fee=money(fee))
            stats[status] += 1
            stats["fees"] += fee
            for pid, quantity in requests:
                _, price, _ = products[pid]
                promo = promos.get((day.month, pid))
                discount = promo[2] if promo and promo[0] <= day <= promo[1] else 0
                def item(q, cost, batch):
                    reduction = q*price*discount//100
                    add("order_items", order_item_id=key("L", "order_items"), order_id=oid,
                        product_id=pid, quantity=q, actual_unit_price=money(price),
                        unit_cost_at_sale=money(cost) if cost is not None else "",
                        discount_amount=money(reduction), batch_id=batch)
                    if status == "completed":
                        stats["revenue"] += q*price-reduction
                        stats["cogs"] += q*cost
                if status != "completed":
                    item(quantity, None, "")
                    continue
                remaining = quantity
                for b in sorted(batches[pid], key=lambda x: (x["expiry"], x["batch"])):
                    if b["expiry"] <= day or not b["qty"]:
                        continue
                    take = min(remaining, b["qty"])
                    item(take, b["cost"], b["batch"])
                    b["qty"] -= take
                    touched[b["batch"]] = b
                    remaining -= take
                    if not remaining:
                        break
                if remaining:
                    raise RuntimeError("Stock allocation mismatch")
            if status == "completed":
                distance = r.randint(2, 12) + m
                # Distinct failed attempts are legitimate costs, not duplicates.
                failed_first = r.randrange(100) < 4 + 3*m
                for a in range(2 if failed_first else 1):
                    failed = failed_first and a == 0
                    cost = 600 + 95*distance + m*220 + r.randint(0, 350)
                    add("deliveries", delivery_id=key("D", "deliveries"), order_id=oid,
                        distance_km=distance, delivery_cost=money(cost),
                        promised_at=stamp(day, 14),
                        completed_at=stamp(day, 15 if failed_first else 13) if not failed else "",
                        status="failed" if failed else "completed")
                    stats["delivery_cost"] += cost

        # Daily closing snapshot for open stock and newly exhausted batches.
        for pid in pids:
            for b in batches[pid]:
                if b["qty"]:
                    touched[b["batch"]] = b
            batches[pid] = [b for b in batches[pid] if b["qty"]]
        for batch, b in sorted(touched.items()):
            add("inventory", snapshot_id=key("I", "inventory"), product_id=b["pid"],
                batch_id=batch, snapshot_date=day.isoformat(), available_quantity=b["qty"],
                expiry_date=b["expiry"].isoformat())

    # Preserve clean reviewer controls before bounded, intentionally injected
    # data quality defects. Never give these controls to the participant.
    clean_counts = {k: len(v) for k, v in rows.items()}
    clean_hashes = {k: sha256(csv_bytes(k, v)).hexdigest() for k, v in rows.items()}
    defects = []
    def change(table, record, field, value, kind):
        defects.append(dict(table=table, id=record[SCHEMAS[table][0]], kind=kind,
                            field=field, original=record[field], observed=value))
        record[field] = value
    change("customers", r.choice(rows["customers"]), "region", "", "missing")
    record = r.choice(rows["products"])
    change("products", record, "category", record["category"].lower()+" ", "category")
    record = r.choice(rows["deliveries"])
    change("deliveries", record, "promised_at", "2026-02-30T14:00:00", "invalid_timestamp")
    candidates = [x for x in rows["deliveries"] if x["status"] == "completed"]
    record = r.choice(candidates)
    change("deliveries", record, "delivery_cost", "", "missing_cost")
    record = r.choice(rows["order_items"])
    rows["order_items"].append(record.copy())
    defects.append(dict(table="order_items", id=record["order_item_id"], kind="exact_duplicate"))
    record = r.choice(rows["inventory"])
    conflicting = dict(record, available_quantity=record["available_quantity"]+2)
    rows["inventory"].append(conflicting)
    defects.append(dict(table="inventory", id=record["snapshot_id"], kind="conflicting_duplicate",
                        field="available_quantity", original=record["available_quantity"],
                        observed=conflicting["available_quantity"]))
    for values in rows.values():
        r.shuffle(values)

    files = {f"data/raw/{k}.csv": csv_bytes(k,v) for k,v in rows.items()}
    metadata = dict(version=VERSION, synthetic=True, reporting_start=START.isoformat(),
                    reporting_end=END.isoformat(), currency="ZAR",
                    files={name: dict(sha256=sha256(data).hexdigest(), rows=len(rows[name.split("/")[-1][:-4]]))
                           for name, data in files.items()},
                    conventions=[
                        "Prices are per-unit before the separate line-level discount; do not subtract it twice.",
                        "Only completed orders produce revenue and COGS; cancelled and unfulfilled lines record requests, not sales.",
                        "Completed lines carry batch_id; one request may split across several batch lines. No batch is sold on or after expiry.",
                        "Inventory snapshots are closing quantities; they are not additive across dates. Receipts start from zero opening stock.",
                        "Expiry removes unsold units; do not also count these units as COGS.",
                        "Delivery fees are per order; attempt costs are per delivery row, including failures.",
                        "No refunds, salvage, tax or overhead records are supplied. Report operating contribution, not audited net profit.",
                        "Unfulfilled requests are observed lost-order evidence, not complete latent demand.",
                        "Raw data intentionally contains missing, inconsistent and repeated observations. Preserve raw files and document decisions.",
                    ])
    files["manifest.json"] = json_bytes(metadata)
    payload = archive(files)
    for stats in monthly.values():
        stats["contribution"] = stats["revenue"] + stats["fees"] - stats["cogs"] - stats["delivery_cost"] - stats["waste"]
    private = json_bytes(dict(version=VERSION, archive_sha256=sha256(payload).hexdigest(),
                              clean_counts=clean_counts, clean_hashes=clean_hashes,
                              defects=defects, monthly_cents=monthly,
                              note="Clean synthetic controls, not a mandatory exact answer where raw values are unknown."))
    return DatasetBundle(payload, sha256(payload).hexdigest(), private)
