"""Synthetic dataset contract, stock reconciliation and isolation checks."""
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, StringIO
from zipfile import ZipFile
import csv
import json
from django.test import SimpleTestCase
from .ds101_gateway_data import generate_demo, generate_for_attempt, SCHEMAS, VERSION

def unpack(bundle):
    with ZipFile(BytesIO(bundle.learner_archive)) as z:
        manifest = json.loads(z.read("manifest.json"))
        assert set(z.namelist()) == {"manifest.json"} | {f"data/raw/{k}.csv" for k in SCHEMAS}
        rows = {}
        for name, fields in SCHEMAS.items():
            p = f"data/raw/{name}.csv"
            content = z.read(p)
            reader = csv.DictReader(StringIO(content.decode()))
            assert tuple(reader.fieldnames) == fields
            rows[name] = list(reader)
            assert manifest["files"][p]["sha256"] == sha256(content).hexdigest()
            assert manifest["files"][p]["rows"] == len(rows[name])
        return manifest, rows

def cents(text):
    return int(Decimal(text)*100)

class MnandiDatasetTests(SimpleTestCase):
    def test_reproducible_isolated_archives(self):
        opts = dict(secret=b"a"*32, participant_id="participant-42", attempt_id="attempt-1")
        a = generate_for_attempt(**opts)
        b = generate_for_attempt(**opts)
        self.assertEqual(a.learner_archive, b.learner_archive)
        self.assertEqual(a.reviewer_evidence, b.reviewer_evidence)
        self.assertEqual(a.archive_sha256, sha256(a.learner_archive).hexdigest())
        for change in (dict(participant_id="participant-43"), dict(attempt_id="attempt-2"),
                       dict(secret=b"b"*32)):
            other = generate_for_attempt(**(opts | change))
            self.assertNotEqual(other.archive_sha256, a.archive_sha256)
        self.assertNotEqual(generate_demo(1).archive_sha256, a.archive_sha256)
        manifest, _ = unpack(a)
        self.assertEqual(manifest["version"], VERSION)
        self.assertNotIn("seed", manifest)
        self.assertNotIn("defects", manifest)
        self.assertNotIn("monthly_cents", manifest)
        self.assertNotIn("participant-42", json.dumps(manifest))
        self.assertNotIn("attempt-1", json.dumps(manifest))
        self.assertNotIn("learner_archive", repr(a))
        self.assertEqual(json.loads(a.reviewer_evidence)["archive_sha256"], a.archive_sha256)
        for bad in (dict(secret=b"x"), dict(participant_id=""), dict(attempt_id=" "*5)):
            with self.assertRaises(ValueError):
                generate_for_attempt(**(opts | bad))
        for seed in (-1, 2**256, True, "1"):
            with self.assertRaises(ValueError):
                generate_demo(seed)

    def test_multi_variant_reconciliation(self):
        for seed in (0, 1, 42, 781, 2**255):
            with self.subTest(seed=seed):
                bundle = generate_demo(seed)
                manifest, data = unpack(bundle)
                review = json.loads(bundle.reviewer_evidence)
                self.assertTrue(manifest["synthetic"])
                self.assertEqual(Counter(x["kind"] for x in review["defects"]),
                    Counter(["missing", "category", "invalid_timestamp", "missing_cost",
                             "exact_duplicate", "conflicting_duplicate"]))
                # Restore deliberate defects for independent clean control checks.
                # This uses private audit data; it is NOT a learner cleaning strategy.
                for defect in review["defects"]:
                    name, pk = defect["table"], SCHEMAS[defect["table"]][0]
                    matches = [x for x in data[name] if x[pk] == defect["id"]]
                    if defect["kind"] in ("exact_duplicate", "conflicting_duplicate"):
                        self.assertEqual(len(matches), 2)
                        removed = matches[0]
                        if defect["kind"] == "exact_duplicate":
                            self.assertEqual(matches[0], matches[1])
                        else:
                            self.assertNotEqual(matches[0], matches[1])
                            removed = next(x for x in matches if x[defect["field"]] == str(defect["observed"]))
                        data[name].remove(removed)
                    else:
                        self.assertEqual(len(matches), 1)
                        self.assertEqual(matches[0][defect["field"]], str(defect["observed"]))
                        matches[0][defect["field"]] = str(defect["original"])
                idx = {}
                for name, values in data.items():
                    self.assertEqual(len(values), review["clean_counts"][name])
                    pk = SCHEMAS[name][0]
                    idx[name] = {v[pk]: v for v in values}
                    self.assertEqual(len(idx[name]), len(values))
                    self.assertGreater(len(values), 0)
                self.assertEqual(len(data["customers"]), 96)
                self.assertEqual(len(data["products"]), 12)
                self.assertEqual(len(data["suppliers"]), 6)
                self.assertEqual(len(data["promotions"]), 24)
                batch = {v["batch_id"]:v for v in data["stock_receipts"]}
                self.assertEqual(len(batch), len(data["stock_receipts"]))
                movement = defaultdict(Counter)
                month = defaultdict(Counter)
                complete_attempts = Counter()
                completed_lines = Counter()
                for order in data["orders"]:
                    self.assertIn(order["customer_id"], idx["customers"])
                    day = datetime.fromisoformat(order["order_timestamp"]).date()
                    self.assertIn(order["status"], ("completed", "cancelled", "unfulfilled"))
                    m = month[day.strftime("%Y-%m")]
                    m[order["status"]] += 1
                    m["fees"] += cents(order["delivery_fee"])
                    if order["status"] != "completed":
                        self.assertEqual(cents(order["delivery_fee"]), 0)
                for receipt in batch.values():
                    self.assertIn(receipt["supplier_id"], idx["suppliers"])
                    self.assertIn(receipt["product_id"], idx["products"])
                    arrived = datetime.fromisoformat(receipt["received_at"]).date()
                    self.assertLessEqual(datetime.fromisoformat(receipt["ordered_at"]),
                                         datetime.fromisoformat(receipt["promised_at"]))
                    self.assertLessEqual(datetime.fromisoformat(receipt["promised_at"]),
                                         datetime.fromisoformat(receipt["received_at"]))
                    self.assertLess(arrived, date.fromisoformat(receipt["expiry_date"]))
                    movement[receipt["batch_id"]][arrived] += int(receipt["quantity"])
                for line in data["order_items"]:
                    order = idx["orders"][line["order_id"]]
                    self.assertIn(line["product_id"], idx["products"])
                    q = int(line["quantity"])
                    self.assertGreater(q,0)
                    self.assertGreaterEqual(q*cents(line["actual_unit_price"]), cents(line["discount_amount"]))
                    if order["status"] != "completed":
                        self.assertEqual(line["batch_id"], "")
                        self.assertEqual(line["unit_cost_at_sale"], "")
                        continue
                    completed_lines[order["order_id"]] += 1
                    receipt = batch[line["batch_id"]]
                    day = datetime.fromisoformat(order["order_timestamp"]).date()
                    self.assertEqual(receipt["product_id"], line["product_id"])
                    self.assertLessEqual(datetime.fromisoformat(receipt["received_at"]).date(), day)
                    self.assertLess(day, date.fromisoformat(receipt["expiry_date"]))
                    self.assertEqual(line["unit_cost_at_sale"], receipt["unit_cost"])
                    movement[line["batch_id"]][day] -= q
                    m = month[day.strftime("%Y-%m")]
                    m["revenue"] += q*cents(line["actual_unit_price"])-cents(line["discount_amount"])
                    m["cogs"] += q*cents(line["unit_cost_at_sale"])
                for waste in data["wastage"]:
                    receipt = batch[waste["batch_id"]]
                    day = datetime.fromisoformat(waste["waste_timestamp"]).date()
                    self.assertEqual(receipt["product_id"], waste["product_id"])
                    self.assertEqual(day, date.fromisoformat(receipt["expiry_date"]))
                    self.assertEqual(waste["unit_cost"], receipt["unit_cost"])
                    q = int(waste["quantity"])
                    self.assertGreater(q, 0)
                    movement[waste["batch_id"]][day] -= q
                    month[day.strftime("%Y-%m")]["waste"] += q*cents(waste["unit_cost"])
                for delivery in data["deliveries"]:
                    order = idx["orders"][delivery["order_id"]]
                    self.assertEqual(order["status"], "completed")
                    datetime.fromisoformat(delivery["promised_at"])
                    self.assertIn(delivery["status"], ("failed", "completed"))
                    if delivery["status"] == "completed":
                        complete_attempts[delivery["order_id"]] += 1
                        datetime.fromisoformat(delivery["completed_at"])
                    else:
                        self.assertEqual(delivery["completed_at"], "")
                    month[order["order_timestamp"][:7]]["delivery_cost"] += cents(delivery["delivery_cost"])
                for order in data["orders"]:
                    self.assertEqual(complete_attempts[order["order_id"]], int(order["status"]=="completed"))
                    if order["status"] == "completed":
                        self.assertGreater(completed_lines[order["order_id"]], 0)
                # Check every issued snapshot against an independent daily ledger.
                snapshots = defaultdict(dict)
                for snap in data["inventory"]:
                    bid = snap["batch_id"]
                    self.assertEqual(snap["product_id"], batch[bid]["product_id"])
                    self.assertEqual(snap["expiry_date"], batch[bid]["expiry_date"])
                    day = date.fromisoformat(snap["snapshot_date"])
                    self.assertNotIn(day, snapshots[bid])
                    snapshots[bid][day] = int(snap["available_quantity"])
                from datetime import timedelta
                for bid, receipt in batch.items():
                    day = datetime.fromisoformat(receipt["received_at"]).date()
                    end = date.fromisoformat(manifest["reporting_end"])
                    balance = 0
                    while day <= end:
                        prev = balance
                        balance += movement[bid][day]
                        self.assertGreaterEqual(balance, 0)
                        if balance or prev or day == datetime.fromisoformat(receipt["received_at"]).date():
                            self.assertEqual(snapshots[bid].get(day), balance)
                        if day in snapshots[bid]:
                            self.assertEqual(snapshots[bid][day], balance)
                        day += timedelta(days=1)
                for promo in data["promotions"]:
                    self.assertIn(promo["product_id"], idx["products"])
                    self.assertLess(datetime.fromisoformat(promo["starts_at"]), datetime.fromisoformat(promo["ends_at"]))
                for name, totals in month.items():
                    totals["contribution"] = totals["revenue"]+totals["fees"]-totals["cogs"]-totals["delivery_cost"]-totals["waste"]
                    self.assertEqual(dict(totals), review["monthly_cents"][name])
                self.assertEqual(len(month), 6)
                self.assertGreater(sum(x["unfulfilled"] for x in month.values()), 0)
                self.assertGreater(sum(x["waste"] for x in month.values()), 0)
                self.assertTrue(any(x["status"] == "failed" for x in data["deliveries"]))
