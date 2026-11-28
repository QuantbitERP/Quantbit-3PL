"""Generate the detailed custom-field and test-case sections of the TMS README from the real data."""
import importlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from plan_cf import CF
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.abspath(os.path.join(HERE, "..", ".."))
README = os.path.join(APP, "quantbit_3pl", "transport_management_system(tms)", "README.md")
spec = json.load(open(os.path.join(HERE, "spec.json")))["doctypes"]
cf = importlib.import_module("quantbit_3pl.ils_tms.custom_fields_data").CUSTOM_FIELDS
BREAK = ("Section Break", "Column Break", "Tab Break")

def fmt(df, purpose):
	t = df["fieldtype"] + (f" → {df['options']}" if df.get("options") and df["fieldtype"] in ("Link", "Table", "Table MultiSelect", "Dynamic Link") else "")
	if df["fieldtype"] == "Select":
		t += " [" + ", ".join(o for o in df["options"].split("\n") if o) + "]"
	req = "Yes" if df.get("reqd") else (f"When `{df['mandatory_depends_on'].replace('eval:', '')}`" if df.get("mandatory_depends_on") else "")
	extra = []
	for key, label in (("default", "default"), ("fetch_from", "fetched from"), ("depends_on", "shown when"), ("description", "note")):
		if df.get(key):
			extra.append(f"{label}: `{str(df[key]).replace('eval:', '')}`" if key != "description" else f"{label}: {df[key]}")
	if df.get("read_only"): extra.append("read-only")
	if df.get("unique"): extra.append("unique")
	if df.get("hidden"): extra.append("hidden")
	return f"| `{df['fieldname']}` | {t} | {req} | {purpose} | {'; '.join(extra)} |"

out = ["<!-- CF:START -->", "### Custom fields in detail (202 + extras, prefix `tms_`, module = TMS)", "",
	   "Created by patch `create_custom_fields` (never overwrites an existing field), exported to fixtures and `custom/<doctype>.json`. "
	   "Layout for each target is one new **Transport** tab (large forms) or collapsible **Transport** section (small forms) appended after the host's last field; "
	   "inside it, labeled sections with two columns. No `in_list_view` / standard-filter flags were added to host list views (the spec asks for none).", ""]
for tgt, c in CF.items():
	by = {f["fieldname"]: f for f in cf[tgt]}
	purposes = {f["fieldname"]: f["purpose"] for f in spec[c["src"]]["fields"]}
	out += [f"#### {tgt}  ({'Transport tab' if c['mode'] == 'tab' else 'Transport section'}, from spec card {spec[c['src']]['id']})", ""]
	for sec in c["layout"]:
		out += [f"**Section: {sec['label']}**", "", "| Field | Type | Required | Purpose | Behaviour |", "|---|---|---|---|---|"]
		for col in sec["cols"]:
			for fn in col:
				out.append(fmt(by[fn], purposes.get(fn, "")))
		out.append("")
extra_fields = [(t, f) for t, rows in cf.items() for f in rows if t not in CF and f["fieldtype"] not in BREAK]
wf = [(t, f) for t, f in [(t, f) for t, rows in cf.items() for f in rows if f["fieldname"] == "tms_workflow_state"]]
out += ["#### Extra customizations outside the spec's field tables", "", "| Target | Field | Type | Why |", "|---|---|---|---|"]
for t, f in extra_fields:
	why = ("State field of a workflow that is driven by a TMS custom field" if f["fieldname"] == "tms_workflow_state" else
		   "Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching)")
	out.append(f"| {t} | `{f['fieldname']}` | {f['fieldtype']}{' → ' + f['options'] if f.get('options') else ''} | {why} |")
for t in ("Purchase Invoice", "Asset Repair"):
	out.append(f"| {t} | `tms_workflow_state` | Link → Workflow State | State field for the {'Freight Bill' if t == 'Purchase Invoice' else 'Vehicle Repair'} Approval workflow |")
out += ["", "#### Other customizations of standard/core objects", "",
	"- **Property Setters:** none. TMS changes no standard property.",
	"- **Client scripts on host doctypes** (`hooks.py` `doctype_js`): Vehicle (type, transporter, telematics provider, default driver, asset, document-type and compartment filters), Driver (default vehicle, document types), "
	"Issue (exception type/location filters, intro for Transport Exception), Item (rebill item limited to Logistics Charges), Purchase Order (vehicle and trip filters), Purchase Invoice (freight-bill intro).",
	"- **Server hooks on host doctypes** (`doc_events`): Vehicle/Driver validate (compliance row status, DG certificate rule, S56), Purchase Order validate/update (dimensions, S55, tender acceptance), "
	"Purchase Invoice validate/submit/cancel (freight-bill match), Sales Invoice submit/cancel (billing status), Issue insert/update (A21), Logistics Checklist update (A22), "
	"Logistics Charge Entry validate/update (A25), Integration Request insert (A12, alongside core's own validate hook).",
	"- **Workflows on host doctypes:** Purchase Invoice (Freight Bill Approval), Asset Repair (Vehicle Repair Approval), Logistics Charge Entry (Logistics Charge Entry Approval).",
	"- **Permissions on host doctypes:** `permission_query_conditions` and `has_permission` for Purchase Order and Purchase Invoice (Transporter Portal User), none on other host doctypes.",
	"- **Item Group:** \"Transport Expenses\" (same parent as \"Logistics Charges\"). **Issue Type:** \"Transport Exception\". **Issue Priority:** \"Critical\". "
	"**Logistics Event Types (22), Logistics Document Types (7), Logistics Reference Types (CUST_REF, CUST_PO)** as seed rows.", "<!-- CF:END -->"]
cf_md = "\n".join(out)

# ---------------- tests ----------------
cases = {}
for mod in ("order_intake", "planning", "execution", "delivery", "financial", "master_data", "integration"):
	importlib.import_module(f"quantbit_3pl.ils_tms.exceptions.{mod}")
from quantbit_3pl.ils_tms.exceptions import CASES
import inspect
def summary(cid):
	fn = CASES[cid]["fn"]; m, name = fn.rsplit(".", 1)
	doc = inspect.getdoc(getattr(importlib.import_module(m), name)) or ""
	return doc.split("—", 1)[-1].strip().rstrip(".") if "—" in doc else doc
TESTED = {"S05": "test_s05_dangerous_goods_on_route_that_forbids_it", "S11": "test_s11_weight_over_payload_is_a_hard_stop", "S13": "test_s13_expired_vehicle_document_blocks_dispatch",
		  "S14": "test_s14_expired_driver_licence_blocks_dispatch", "S16": "test_s16_failed_critical_pre_trip_item_blocks_dispatch",
		  "S17": "test_s17_different_dg_segregation_groups_cannot_share_a_vehicle", "S21": "test_s21_permit_expiring_before_planned_delivery_blocks_dispatch",
		  "S34": "test_s34_seal_mismatch_stops_verification"}
A_TESTS = {"A03": "test_a03_request_submit_creates_logistics_job_with_service_link_and_references", "A06": "test_a06_job_submit_creates_revenue_charge_entry_with_tms_source",
		   "A15": "test_a15_cost_allocation_submit_creates_cost_line_per_job", "A20": "test_a20_settlement_submit_rebills_billable_expense_as_revenue_line"}
A_ALL = [("A01", "Request validate: defaults, totals, chargeable weight, duplicate check"), ("A02", "Request submit: credit limit Block/Warn/Off"), ("A03", "Request submit: Logistics Job + service link + references"),
 ("A04", "Request submit: milestone template and ORDER_RECEIVED event"), ("A05", "Request submit: sell-rate resolution, log, Rate Exception draft"), ("A06", "Job submit: Charge Entry with freight and fuel lines"),
 ("A07", "Trip validate: capacity, overlap, compatibility, hours, consolidation"), ("A08", "Trip planned: pre-trip checklist; subcontracted trip order PO"), ("A09", "Trip before_submit: dispatch gate and override"),
 ("A10", "Trip submit: vehicle/driver On Trip, jobs Dispatched, DEPARTED events"), ("A11", "Stop arrival/departure: events, waiting minutes, detention lines, job times"), ("A12", "Inbound telematics: position, geofence arrival, deviation, temperature"),
 ("A13", "POD submit: job pod_status, billing release, Issues, POD_VERIFIED"), ("A14", "Trip completed: availability, odometer, post-trip checklist, drafts"), ("A15", "Cost Allocation submit: cost lines / own-fleet JE"),
 ("A16", "Month-end accrual with Cost Accrual"), ("A17", "Freight bill validate/submit: match, tolerance, accrual reversal"), ("A18", "Sales Invoice submit: job/request billing_status"),
 ("A19", "Invoice cancel: lines and statuses revert"), ("A20", "Settlement submit: allowance, billable expense re-bill, trip Settled"), ("A21", "Issue insert/update: event, open_exceptions, billing hold"),
 ("A22", "Pre-trip checklist critical fail: block, Asset Repair, In Maintenance"), ("A23", "Insurance policy submit: sync to Vehicle"), ("A24", "Daily jobs: expiry, maintenance due, POD overdue, tenders, free time"),
 ("A25", "Charge Entry Pending Approval blocks billing"), ("A26", "Dock Appointment status: event, stop time, no-show charge")]
t = ["<!-- TEST:START -->", "## 10. Test cases", "",
	 "Run: `bench --site ils.erpdata.in run-tests --app quantbit_3pl --module quantbit_3pl.ils_tms.tests.test_exceptions` and `...test_hooks` (needs `allow_tests` in site config). "
	 "All tests build their data in `setUp` via `ils_tms/tests/world.py` and roll back, so no data is left behind.", "",
	 "### 10.1 Implemented and passing (12)", "", "| Test | Setup | Action | Expected |", "|---|---|---|---|",
	 "| `test_s05_dangerous_goods_on_route_that_forbids_it` (S05) | Route with `hazardous_allowed=0`; DG class record; unsaved Request with that class | `order_intake.s05_dangerous_goods` | `ValidationError` (hard stop) |",
	 "| `test_s11_weight_over_payload_is_a_hard_stop` (S11) | Vehicle type max payload 1000 | Trip with 1500 allocated, then 900 | 1500 raises; 900 passes |",
	 "| `test_s13_expired_vehicle_document_blocks_dispatch` (S13) | Vehicle whose registration expired 5 days ago | `planning.s13_vehicle_documents` | `ValidationError` |",
	 "| `test_s14_expired_driver_licence_blocks_dispatch` (S14) | Driver with licence expired 3 days ago | `planning.s14_driver_documents` | `ValidationError` |",
	 "| `test_s16_failed_critical_pre_trip_item_blocks_dispatch` (S16) | Trip with a pre-trip checklist flagged dispatch-blocked (lookup mocked) | `planning.s16_pre_trip_inspection` | `ValidationError` |",
	 "| `test_s17_different_dg_segregation_groups_cannot_share_a_vehicle` (S17) | Two DG classes with groups SA and SB on the trip's jobs | `planning.s17_compatibility` | `ValidationError` |",
	 "| `test_s21_permit_expiring_before_planned_delivery_blocks_dispatch` (S21) | Request permit valid until 1 h before trip planned end | `planning.s21_transit_permit` | `ValidationError` |",
	 "| `test_s34_seal_mismatch_stops_verification` (S34) | Job seal S1, POD seal S2 | `execution.s34_seal` then POD `before_submit` | seal check True; verification raises |",
	 "| `test_a03_request_submit_creates_logistics_job_with_service_link_and_references` (A03) | Submitted Sell contract with a lane rate; Request with customer reference CR1 and PO1 | Request submitted through the workflow | Logistics Job exists; service link row = request; references {CR1, PO1}; a Transport Job exists; status Confirmed or Rate Pending |",
	 "| `test_a06_job_submit_creates_revenue_charge_entry_with_tms_source` (A06) | As above | Submit the Transport Job | Charge Entry with `source_module=TMS`, same Logistics Job, first line = freight item, Revenue, rate 1200 |",
	 "| `test_a15_cost_allocation_submit_creates_cost_line_per_job` (A15) | Subcontracted trip with one approved expense of 1000 | Cost Allocation (basis Equal) inserted then submitted | `total_trip_cost` 1000; Cost line of 1000 on the job; status Posted |",
	 "| `test_a20_settlement_submit_rebills_billable_expense_as_revenue_line` (A20) | Billable expense item with a rebill charge item, expense linked to the job | Trip Settlement `on_submit` | Revenue line for the rebill item exists; trip `settlement_status` = Settled |", "",
	 "### 10.2 Exception catalogue S01–S60: scenarios considered", "",
	 "Status: **Tested** = automated test above; **Coded** = implemented, no automated test yet (planned test = the scenario described).", "",
	 "| Case | Severity | Pattern | Scenario / expected result | Status |", "|---|---|---|---|---|"]
for i in range(1, 61):
	cid = f"S{i:02d}"; c = CASES[cid]
	t.append(f"| {cid} | {c['severity']} | {c['pattern']} | {summary(cid)} | {'**Tested**' if cid in TESTED else 'Coded'} |")
t += ["", "### 10.3 Automatic updates A01–A26: scenarios considered", "", "| ID | Scenario | Status |", "|---|---|---|"]
for aid, text in A_ALL:
	t.append(f"| {aid} | {text} | {'**Tested**' if aid in A_TESTS else 'Coded'} |")
t += ["", "### 10.4 Additional checks performed (not automated)", "",
	  "- Every DocType loads with `frappe.get_meta`; field counts equal the JSON files (33 of 33).",
	  "- Desk `getdoctype` returns the expected tabs/sections for Transport Settings, Route, Rate Contract, Request, Job, Trip, POD, Trip Settlement, Vehicle and Issue.",
	  "- Generator validation: each spec field placed once, ≤ 4 one-word tabs, child grids sum to 10 and ≤ 6 columns, no unlabeled non-first sections, custom-field coverage per target equals the spec table.",
	  "- Fixtures exported twice with an empty diff; uninstall cleanup run in a rolled-back transaction (counts before/after/rollback verified).",
	  "- Import check of every `ils_tms` module; all 60 cases register in `exceptions.CASES`.", "",
	  "### 10.5 Test cases still to write (priority order)", "",
	  "1. Fresh-site install/uninstall (blocked by the open install error). 2. Request: S01 duplicate, S02 credit Block/Warn, S03, S04, S58 mixed units, S59 container check digit (pure functions, quick).",
	  "3. Trip life cycle end to end: dispatch gate with override log (A09/A10), stop events and detention (A11/S32), POD verify with geofence override (A13/S37/S40), completion (A14).",
	  "4. Money: freight-bill tolerance and duplicate bill (A17/S43/S44), invoice cancel revert (A19/S52), month-end accrual (A16/S46), cost split rounding (S48), own-fleet JE (A15).",
	  "5. Permissions: portal-role `permission_query_conditions` for drivers and transporters; role matrix against `docs/permissions.md`.",
	  "6. Workflows: Request approval and Credit Hold release; scoped transitions on Purchase Invoice and Asset Repair leave non-transport documents unaffected.",
	  "7. Migration flags: with `frappe.flags.ils_migration` set, no hook fires.", "<!-- TEST:END -->"]
test_md = "\n".join(t)

s = open(README).read()
s = re.sub(r"<!-- CF:START -->.*?<!-- CF:END -->\n?", "", s, flags=re.S)
s = re.sub(r"<!-- TEST:START -->.*?<!-- TEST:END -->\n?", "", s, flags=re.S)
b = s.index("### Reused core / ERPNext objects")
a = s.find("### Custom fields (202 fields")
a = a if a != -1 else b
s = s[:a] + cf_md + "\n\n" + s[b:]
s = s.rstrip() + "\n\n" + test_md + "\n"
open(README, "w").write(s)
print("readme updated", len(s))
