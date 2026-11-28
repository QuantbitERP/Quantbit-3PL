"""Idempotent patch to create CFS Roles, Workflow States, Actions, and Workflows."""
import frappe
from quantbit_3pl.ils_cfs.constants import ROLES

STYLES = {
    "Approved": "Success",
    "Gate In Complete": "Success",
    "Gate Out Complete": "Success",
    "Completed": "Success",
    "Out of Charge": "Success",
    "Issued": "Success",
    "Delivered": "Success",
    "Resolved": "Success",
    "Billed": "Success",
    "Sealed": "Success",
    "Rejected": "Danger",
    "Cancelled": "Danger",
    "Held": "Danger",
    "Disputed": "Danger",
    "Expired": "Warning",
    "Under Query": "Warning",
    "Pending Approval": "Warning",
    "Sent": "Info",
    "Acknowledged": "Info",
    "Arrived": "Info",
    "Reported": "Info",
    "Scheduled": "Info",
    "In Progress": "Info",
    "Stuffed": "Info",
    "Assessed": "Info",
    "Dispatched": "Info",
    "Calculated": "Info",
    "Used": "Primary",
    "Superseded": "Inverse",
}

WORKFLOWS = [
    dict(
        name="CFS Container Advice Flow",
        doctype="CFS Container Advice",
        field="status",
        states=[
            ("Draft", 0, "CFS Planner"),
            ("Sent", 0, "CFS Planner"),
            ("Acknowledged", 0, "CFS Gate Supervisor"),
            ("Arrived", 0, "CFS Gate Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Send Advice", "Sent", "CFS Planner"),
            ("Sent", "Acknowledge", "Acknowledged", "CFS Gate Supervisor"),
            ("Acknowledged", "Mark Arrived", "Arrived", "CFS Gate Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
            ("Sent", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Gate-In Flow",
        doctype="CFS Gate In",
        field="status",
        states=[
            ("Draft", 0, "CFS Gate Supervisor"),
            ("Gate In Complete", 0, "CFS Gate Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Complete Gate In", "Gate In Complete", "CFS Gate Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Damage Resolution",
        doctype="CFS Container Damage Report",
        field="status",
        states=[
            ("Draft", 0, "CFS Gate Supervisor"),
            ("Reported", 0, "CFS Gate Supervisor"),
            ("Acknowledged", 0, "CFS Operations Manager"),
            ("Disputed", 0, "CFS Operations Manager"),
            ("Resolved", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Report Damage", "Reported", "CFS Gate Supervisor"),
            ("Reported", "Acknowledge", "Acknowledged", "CFS Operations Manager"),
            ("Reported", "Dispute", "Disputed", "CFS Operations Manager"),
            ("Acknowledged", "Resolve", "Resolved", "CFS Operations Manager"),
            ("Disputed", "Resolve", "Resolved", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Destuffing Flow",
        doctype="CFS Destuffing Order",
        field="status",
        states=[
            ("Draft", 0, "CFS Yard Supervisor"),
            ("Scheduled", 0, "CFS Yard Supervisor"),
            ("In Progress", 0, "CFS Yard Supervisor"),
            ("Completed", 0, "CFS Yard Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Schedule", "Scheduled", "CFS Yard Supervisor"),
            ("Scheduled", "Start Destuffing", "In Progress", "CFS Yard Supervisor"),
            ("In Progress", "Complete Destuffing", "Completed", "CFS Yard Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Stuffing Flow",
        doctype="CFS Stuffing Order",
        field="status",
        states=[
            ("Draft", 0, "CFS Yard Supervisor"),
            ("Scheduled", 0, "CFS Yard Supervisor"),
            ("In Progress", 0, "CFS Yard Supervisor"),
            ("Stuffed", 0, "CFS Yard Supervisor"),
            ("Sealed", 0, "CFS Yard Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Schedule", "Scheduled", "CFS Yard Supervisor"),
            ("Scheduled", "Start Stuffing", "In Progress", "CFS Yard Supervisor"),
            ("In Progress", "Mark Stuffed", "Stuffed", "CFS Yard Supervisor"),
            ("Stuffed", "Seal Container", "Sealed", "CFS Yard Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Customs Entry Flow",
        doctype="CFS Customs Entry",
        field="status",
        states=[
            ("Draft", 0, "CFS Customs Broker"),
            ("Filed", 0, "CFS Customs Broker"),
            ("Under Query", 0, "CFS Customs Broker"),
            ("Assessed", 0, "CFS Customs Broker"),
            ("Out of Charge", 0, "CFS Operations Manager"),
            ("Held", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "File Entry", "Filed", "CFS Customs Broker"),
            ("Filed", "Assess", "Assessed", "CFS Customs Broker"),
            ("Filed", "Raise Query", "Under Query", "CFS Customs Broker"),
            ("Under Query", "Assess", "Assessed", "CFS Customs Broker"),
            ("Assessed", "Grant Out of Charge", "Out of Charge", "CFS Customs Broker"),
            ("Assessed", "Hold", "Held", "CFS Operations Manager"),
            ("Held", "Grant Out of Charge", "Out of Charge", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Release Order Flow",
        doctype="CFS Container Release Order",
        field="status",
        states=[
            ("Draft", 0, "CFS Documentation User"),
            ("Issued", 0, "CFS Documentation Manager"),
            ("Used", 0, "CFS Gate Supervisor"),
            ("Expired", 0, "CFS Operations Manager"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Issue Release Order", "Issued", "CFS Documentation Manager"),
            ("Issued", "Mark Used", "Used", "CFS Gate Supervisor"),
            ("Issued", "Expire", "Expired", "CFS Operations Manager"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
            ("Issued", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS DO Amendment Approval",
        doctype="CFS DO Amendment",
        field="status",
        states=[
            ("Draft", 0, "CFS Documentation User"),
            ("Pending Approval", 0, "CFS Operations Manager"),
            ("Approved", 0, "CFS Operations Manager"),
            ("Rejected", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Send for Approval", "Pending Approval", "CFS Documentation User"),
            ("Pending Approval", "Approve", "Approved", "CFS Operations Manager"),
            ("Pending Approval", "Reject", "Rejected", "CFS Operations Manager"),
            ("Rejected", "Reopen", "Draft", "CFS Documentation User"),
        ],
    ),
    dict(
        name="CFS Cargo Delivery Flow",
        doctype="CFS Cargo Delivery",
        field="status",
        states=[
            ("Draft", 0, "CFS Documentation User"),
            ("Dispatched", 0, "CFS Gate Supervisor"),
            ("Delivered", 0, "CFS Gate Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Dispatch", "Dispatched", "CFS Gate Supervisor"),
            ("Dispatched", "Mark Delivered", "Delivered", "CFS Gate Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Gate-Out Flow",
        doctype="CFS Gate Out",
        field="status",
        states=[
            ("Draft", 0, "CFS Gate Supervisor"),
            ("Gate Out Complete", 0, "CFS Gate Supervisor"),
            ("Cancelled", 0, "CFS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Complete Gate Out", "Gate Out Complete", "CFS Gate Supervisor"),
            ("Draft", "Cancel", "Cancelled", "CFS Operations Manager"),
        ],
    ),
    dict(
        name="CFS Storage Accrual Approval",
        doctype="CFS Storage Accrual",
        field="status",
        states=[
            ("Draft", 0, "CFS Billing User"),
            ("Calculated", 0, "CFS Billing User"),
            ("Approved", 0, "CFS Billing Manager"),
            ("Billed", 0, "CFS Billing Manager"),
            ("Superseded", 0, "CFS Billing Manager"),
        ],
        transitions=[
            ("Draft", "Calculate", "Calculated", "CFS Billing User"),
            ("Calculated", "Approve", "Approved", "CFS Billing Manager"),
            ("Approved", "Mark Billed", "Billed", "CFS Billing Manager"),
            ("Calculated", "Supersede", "Superseded", "CFS Billing Manager"),
        ],
    ),
]


def execute():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)

    for wf in WORKFLOWS:
        if frappe.db.exists("Workflow", wf["name"]):
            continue
        if frappe.db.exists("Workflow", {"document_type": wf["doctype"], "is_active": 1}):
            continue

        for state, _ds, _role in wf["states"]:
            if not frappe.db.exists("Workflow State", state):
                frappe.get_doc({
                    "doctype": "Workflow State",
                    "workflow_state_name": state,
                    "style": STYLES.get(state, ""),
                }).insert(ignore_permissions=True)

        for _from, action, _to, _role in wf["transitions"]:
            if not frappe.db.exists("Workflow Action Master", action):
                frappe.get_doc({
                    "doctype": "Workflow Action Master",
                    "workflow_action_name": action,
                }).insert(ignore_permissions=True)

        frappe.get_doc({
            "doctype": "Workflow",
            "workflow_name": wf["name"],
            "document_type": wf["doctype"],
            "is_active": 1,
            "workflow_state_field": wf["field"],
            "send_email_alert": 0,
            "states": [
                {"state": s, "doc_status": str(d), "allow_edit": r}
                for s, d, r in wf["states"]
            ],
            "transitions": [
                {"state": f, "action": a, "next_state": t, "allowed": r, "allow_self_approval": 1}
                for f, a, t, r in wf["transitions"]
            ],
        }).insert(ignore_permissions=True)
