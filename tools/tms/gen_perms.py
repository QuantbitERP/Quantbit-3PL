"""docs/permissions.md from the built DocType JSON files."""
import json, os, glob
APP = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MOD = os.path.join(APP, "quantbit_3pl", "transport_management_system(tms)", "doctype")
rows, roles = {}, set()
for p in sorted(glob.glob(MOD + "/*/*.json")):
	d = json.load(open(p))
	if d.get("istable"):
		continue
	rows[d["name"]] = d["permissions"]
	roles |= {x["role"] for x in d["permissions"]}
order = sorted(roles - {"System Manager"}) + ["System Manager"]
def cell(perms, role):
	for x in perms:
		if x["role"] == role:
			flags = "R" + ("W" if x.get("write") else "") + ("C" if x.get("create") else "") + ("D" if x.get("delete") else "") + ("S" if x.get("submit") else "") + ("X" if x.get("cancel") else "")
			return flags
	return ""
out = ["# TMS permission matrix", "", "Generated from the DocType files in `transport_management_system(tms)/doctype`.",
	   "R read · W write · C create · D delete · S submit · X cancel/amend. Child tables inherit their parent. Blank = no access.", "",
	   "| DocType | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
for name, perms in rows.items():
	out.append(f"| {name} | " + " | ".join(cell(perms, r) for r in order) + " |")
out += ["", "## Portal roles (own records only)", "",
	"- **Driver Portal User**: Transport Trip where `driver.tms_portal_user` is the user; Proof of Delivery they own or on their trips (`permission_query_conditions` + `has_permission` in `ils_tms/permissions.py`).",
	"- **Transporter Portal User**: Purchase Orders that are trip orders (`tms_trip` set) and freight-bill Purchase Invoices of Suppliers that list the user under Portal Users.",
	"- Users who also hold any staff TMS role, or System Manager, are not restricted by these conditions.", "",
	"## Master ownership", "",
	"Transport Planner: Route, Service Profile · Fleet Manager: Vehicle Type, Maintenance Rule, Telematics Provider, Vehicle Insurance Policy/Claim · Transport Pricing Manager: Rate Contract, Detention Rule, Fuel Surcharge Rule, Driver Allowance Rule (with Finance Manager) · TMS Administrator and System Manager: all, including Transport Settings. Every other TMS role has read access.",
	"", "## Workflow approvers", "",
	"Transport Request: Operations Manager (approval), Credit Controller (credit hold release) · Rate Exception: Pricing Manager · Freight bill (Purchase Invoice): Finance Manager · Asset Repair: Fleet Manager · Trip Settlement: Finance Manager · Charge Entry: Billing Manager.", ""]
os.makedirs(os.path.join(APP, "docs"), exist_ok=True)
open(os.path.join(APP, "docs", "permissions.md"), "w").write("\n".join(out))
print("ok", len(rows))
