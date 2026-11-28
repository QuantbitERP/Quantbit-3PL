import frappe

from quantbit_3pl.ils_tms.constants import WORKFLOW_NAMES

# Every transition on a shared doctype is scoped on tms_ fields (or "All" for the non-transport path)
# so documents that have nothing to do with transport keep behaving as before.
SETTINGS_APPROVAL = 'frappe.db.get_value("Transport Settings", None, "require_transport_request_approval")'

WORKFLOWS = [
	dict(
		name="Transport Request Approval", doctype="Transport Request", field="workflow_state",
		states=[
			("Draft", 0, "Transport Request User"), ("Pending Approval", 0, "Transport Operations Manager"),
			("Credit Hold", 1, "Credit Controller"), ("Approved", 1, "Transport Operations Manager"),
		],
		transitions=[
			("Draft", "Submit", "Approved", "Transport Planner", f"not {SETTINGS_APPROVAL}"),
			("Draft", "Submit", "Approved", "Transport Request User", f"not {SETTINGS_APPROVAL}"),
			("Draft", "Send for Approval", "Pending Approval", "Transport Request User", SETTINGS_APPROVAL),
			("Draft", "Send for Approval", "Pending Approval", "Transport Planner", SETTINGS_APPROVAL),
			("Pending Approval", "Approve", "Approved", "Transport Operations Manager", None),
			("Pending Approval", "Reject", "Draft", "Transport Operations Manager", None),
			("Credit Hold", "Release Hold", "Approved", "Credit Controller", None),
		],
	),
	dict(
		name="Transport Rate Exception Approval", doctype="Transport Rate Exception", field="workflow_state",
		states=[("Draft", 0, "Transport Pricing User"), ("Pending Approval", 0, "Transport Pricing Manager"),
				("Approved", 0, "Transport Pricing Manager"), ("Rejected", 0, "Transport Pricing Manager")],
		transitions=[
			("Draft", "Send for Approval", "Pending Approval", "Transport Pricing User", None),
			("Draft", "Send for Approval", "Pending Approval", "Transport Planner", None),
			("Pending Approval", "Approve", "Approved", "Transport Pricing Manager", None),
			("Pending Approval", "Reject", "Rejected", "Transport Pricing Manager", None),
			("Rejected", "Reopen", "Draft", "Transport Pricing Manager", None),
		],
	),
	dict(
		name="Freight Bill Approval", doctype="Purchase Invoice", field="tms_workflow_state",
		states=[("Draft", 0, "All"), ("Variance Review", 0, "Transport Finance Manager"),
				("Approved", 1, "All"), ("Disputed", 0, "Transport Finance Manager")],
		transitions=[
			("Draft", "Submit", "Approved", "All", "not doc.tms_is_freight_bill"),
			("Draft", "Submit", "Approved", "Transport Payables User", 'doc.tms_is_freight_bill and doc.tms_match_status in ("Matched", "Within Tolerance")'),
			("Draft", "Submit", "Approved", "Transport Finance Manager", "doc.tms_is_freight_bill"),
			("Draft", "Send for Review", "Variance Review", "Transport Payables User", 'doc.tms_is_freight_bill and doc.tms_match_status == "Variance - Approval Required"'),
			("Variance Review", "Approve", "Approved", "Transport Finance Manager", None),
			("Variance Review", "Dispute", "Disputed", "Transport Finance Manager", None),
			("Disputed", "Reopen", "Draft", "Transport Finance Manager", None),
		],
	),
	dict(
		name="Vehicle Repair Approval", doctype="Asset Repair", field="tms_workflow_state",
		states=[("Draft", 0, "All"), ("Approved", 1, "All"), ("Completed", 1, "All")],
		completed_update=("repair_status", "Completed"),
		transitions=[
			("Draft", "Approve", "Approved", "All", "not doc.tms_vehicle"),
			("Draft", "Approve", "Approved", "Fleet Manager", "doc.tms_vehicle"),
			("Approved", "Complete", "Completed", "All", "not doc.tms_vehicle"),
			("Approved", "Complete", "Completed", "Fleet Manager", "doc.tms_vehicle"),
			("Approved", "Complete", "Completed", "Fleet User", "doc.tms_vehicle"),
		],
	),
	dict(
		name="Trip Settlement Approval", doctype="Trip Settlement", field="settlement_status",
		states=[("Draft", 0, "Transport Finance Manager"), ("Ready", 0, "Transport Finance Manager"), ("Settled", 1, "Transport Finance Manager")],
		transitions=[
			("Draft", "Mark Ready", "Ready", "Transport Finance Manager", None),
			("Draft", "Mark Ready", "Ready", "Transport Payables User", None),
			("Ready", "Settle", "Settled", "Transport Finance Manager", None),
			("Ready", "Reopen", "Draft", "Transport Finance Manager", None),
		],
	),
	dict(
		name="Logistics Charge Entry Approval", doctype="Logistics Charge Entry", field="tms_workflow_state",
		only_if_core_lacks=True,
		states=[("Draft", 0, "All"), ("Pending Approval", 0, "All"), ("Approved", 0, "All")],
		transitions=[
			("Draft", "Send for Approval", "Pending Approval", "Transport Billing User", 'doc.source_module == "TMS"'),
			("Draft", "Send for Approval", "Pending Approval", "Transport Billing Manager", 'doc.source_module == "TMS"'),
			("Pending Approval", "Approve", "Approved", "Transport Billing Manager", 'doc.source_module == "TMS"'),
			("Pending Approval", "Reject", "Draft", "Transport Billing Manager", 'doc.source_module == "TMS"'),
			("Approved", "Reopen", "Draft", "Transport Billing Manager", 'doc.source_module == "TMS"'),
		],
	),
]

STYLES = {"Approved": "Success", "Completed": "Success", "Settled": "Success", "Rejected": "Danger", "Disputed": "Danger",
		  "Credit Hold": "Warning", "Pending Approval": "Warning", "Variance Review": "Warning", "Ready": "Info"}


def execute():
	assert [w["name"] for w in WORKFLOWS] == WORKFLOW_NAMES
	for wf in WORKFLOWS:
		if wf["doctype"] == "Logistics Charge Entry" and frappe.db.exists(
			"Workflow", {"document_type": "Logistics Charge Entry", "name": ["!=", wf["name"]]}
		):
			continue  # core shipped its own workflow
		if frappe.db.exists("Workflow", wf["name"]):
			continue  # never overwrite an administrator's edits
		for state, _docstatus, _role in wf["states"]:
			if not frappe.db.exists("Workflow State", state):
				frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": STYLES.get(state, "")}).insert(
					ignore_permissions=True)
		for _from, action, _to, _role, _cond in wf["transitions"]:
			if not frappe.db.exists("Workflow Action Master", action):
				frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(ignore_permissions=True)
		frappe.get_doc({
			"doctype": "Workflow", "workflow_name": wf["name"], "document_type": wf["doctype"], "is_active": 1,
			"workflow_state_field": wf["field"], "send_email_alert": 0,
			"states": [
				{"state": s, "doc_status": str(d), "allow_edit": r,
				 **({"update_field": wf["completed_update"][0], "update_value": wf["completed_update"][1]}
					if wf.get("completed_update") and s == "Completed" else {})}
				for s, d, r in wf["states"]
			],
			"transitions": [
				{"state": f, "action": a, "next_state": t, "allowed": r, "allow_self_approval": 1, "condition": c}
				for f, a, t, r, c in wf["transitions"]
			],
		}).insert(ignore_permissions=True)
