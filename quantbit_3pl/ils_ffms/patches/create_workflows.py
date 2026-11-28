"""Idempotent patch to create FFMS Roles, Workflow States, Actions, and Workflows."""
import frappe
from quantbit_3pl.ils_ffms.constants import ROLES

STYLES = {
    "Approved": "Success",
    "Accepted": "Success",
    "Confirmed": "Success",
    "Cleared": "Success",
    "Completed": "Success",
    "Issued": "Success",
    "Invoiced": "Success",
    "Billed": "Success",
    "Converted": "Success",
    "Rejected": "Danger",
    "Cancelled": "Danger",
    "Void": "Danger",
    "Held": "Danger",
    "Disputed": "Danger",
    "Expired": "Warning",
    "Lapsed": "Warning",
    "Under Query": "Warning",
    "Quoted": "Info",
    "Sent": "Info",
    "Shipment Created": "Info",
    "Loaded": "Info",
    "In Transit": "Info",
    "Arrived": "Info",
    "Delivered": "Info",
    "Amended": "Info",
    "Surrendered": "Primary",
    "Calculated": "Info",
    "Waived": "Inverse",
}

WORKFLOWS = [
    dict(
        name="FFMS Rate Inquiry",
        doctype="Freight Rate Inquiry",
        field="status",
        states=[
            ("Open", 0, "FFMS Pricing User"),
            ("Quoted", 0, "FFMS Pricing User"),
            ("Converted", 0, "FFMS Pricing Manager"),
            ("Lapsed", 0, "FFMS Pricing Manager"),
        ],
        transitions=[
            ("Open", "Quote", "Quoted", "FFMS Pricing User"),
            ("Open", "Mark Lapsed", "Lapsed", "FFMS Pricing Manager"),
            ("Quoted", "Convert to Booking", "Converted", "FFMS Pricing User"),
            ("Quoted", "Mark Lapsed", "Lapsed", "FFMS Pricing Manager"),
        ],
    ),
    dict(
        name="FFMS Quotation Approval",
        doctype="Freight Quotation",
        field="status",
        states=[
            ("Draft", 0, "FFMS Pricing User"),
            ("Sent", 0, "FFMS Pricing Manager"),
            ("Accepted", 0, "FFMS Pricing Manager"),
            ("Rejected", 0, "FFMS Pricing Manager"),
            ("Expired", 0, "FFMS Pricing Manager"),
        ],
        transitions=[
            ("Draft", "Send Quote", "Sent", "FFMS Pricing User"),
            ("Draft", "Send Quote", "Sent", "FFMS Pricing Manager"),
            ("Sent", "Accept", "Accepted", "FFMS Pricing Manager"),
            ("Sent", "Reject", "Rejected", "FFMS Pricing Manager"),
            ("Sent", "Expire", "Expired", "FFMS Pricing Manager"),
            ("Rejected", "Reopen", "Draft", "FFMS Pricing User"),
        ],
    ),
    dict(
        name="FFMS Booking Approval",
        doctype="Freight Booking",
        field="status",
        states=[
            ("Draft", 0, "FFMS Operations User"),
            ("Confirmed", 1, "FFMS Operations Manager"),
            ("Shipment Created", 1, "FFMS Operations Manager"),
            ("Cancelled", 2, "FFMS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Confirm Booking", "Confirmed", "FFMS Operations User"),
            ("Draft", "Confirm Booking", "Confirmed", "FFMS Operations Manager"),
            ("Confirmed", "Create Shipment", "Shipment Created", "FFMS Operations User"),
            ("Confirmed", "Cancel", "Cancelled", "FFMS Operations Manager"),
        ],
    ),
    dict(
        name="FFMS Shipment Lifecycle",
        doctype="Freight Shipment",
        field="status",
        states=[
            ("Draft", 0, "FFMS Operations User"),
            ("Confirmed", 0, "FFMS Operations User"),
            ("Loaded", 0, "FFMS Operations User"),
            ("In Transit", 0, "FFMS Operations User"),
            ("Arrived", 0, "FFMS Operations User"),
            ("Delivered", 0, "FFMS Operations User"),
            ("Completed", 0, "FFMS Operations Manager"),
            ("Cancelled", 0, "FFMS Operations Manager"),
        ],
        transitions=[
            ("Draft", "Confirm", "Confirmed", "FFMS Operations User"),
            ("Confirmed", "Mark Loaded", "Loaded", "FFMS Operations User"),
            ("Loaded", "Depart", "In Transit", "FFMS Operations User"),
            ("In Transit", "Arrive", "Arrived", "FFMS Operations User"),
            ("Arrived", "Deliver", "Delivered", "FFMS Operations User"),
            ("Delivered", "Complete", "Completed", "FFMS Operations Manager"),
            ("Draft", "Cancel", "Cancelled", "FFMS Operations Manager"),
            ("Confirmed", "Cancel", "Cancelled", "FFMS Operations Manager"),
        ],
    ),
    dict(
        name="FFMS HBL/HAWB Issue",
        doctype="House Bill of Lading AWB",
        field="status",
        states=[
            ("Draft", 0, "FFMS Documentation User"),
            ("Issued", 0, "FFMS Documentation User"),
            ("Amended", 0, "FFMS Documentation Manager"),
            ("Surrendered", 0, "FFMS Documentation Manager"),
            ("Void", 0, "FFMS Documentation Manager"),
        ],
        transitions=[
            ("Draft", "Issue Document", "Issued", "FFMS Documentation User"),
            ("Issued", "Amend", "Amended", "FFMS Documentation Manager"),
            ("Issued", "Surrender", "Surrendered", "FFMS Documentation Manager"),
            ("Amended", "Surrender", "Surrendered", "FFMS Documentation Manager"),
            ("Issued", "Void", "Void", "FFMS Documentation Manager"),
        ],
    ),
    dict(
        name="FFMS Customs Clearance",
        doctype="Freight Customs Declaration",
        field="status",
        states=[
            ("Draft", 0, "FFMS Customs Broker"),
            ("Filed", 0, "FFMS Customs Broker"),
            ("Under Query", 0, "FFMS Customs Broker"),
            ("Cleared", 0, "FFMS Operations Manager"),
            ("Held", 0, "FFMS Operations Manager"),
        ],
        transitions=[
            ("Draft", "File Declaration", "Filed", "FFMS Customs Broker"),
            ("Filed", "Clear Customs", "Cleared", "FFMS Customs Broker"),
            ("Filed", "Raise Query", "Under Query", "FFMS Customs Broker"),
            ("Filed", "Hold", "Held", "FFMS Operations Manager"),
            ("Under Query", "Clear Customs", "Cleared", "FFMS Operations Manager"),
            ("Held", "Clear Customs", "Cleared", "FFMS Operations Manager"),
        ],
    ),
    dict(
        name="FFMS D&D Settlement",
        doctype="Freight Demurrage Detention Calculation",
        field="status",
        states=[
            ("Draft", 0, "FFMS Operations User"),
            ("Calculated", 0, "FFMS Billing User"),
            ("Disputed", 0, "FFMS Operations Manager"),
            ("Billed", 0, "FFMS Billing User"),
            ("Waived", 0, "FFMS Finance Manager"),
        ],
        transitions=[
            ("Draft", "Calculate D&D", "Calculated", "FFMS Operations User"),
            ("Calculated", "Bill D&D", "Billed", "FFMS Billing User"),
            ("Calculated", "Dispute", "Disputed", "FFMS Operations Manager"),
            ("Disputed", "Bill D&D", "Billed", "FFMS Finance Manager"),
            ("Disputed", "Waive", "Waived", "FFMS Finance Manager"),
        ],
    ),
    dict(
        name="FFMS P&L Sign-off",
        doctype="Freight Profit and Loss Statement",
        field="status",
        states=[
            ("Draft", 0, "FFMS Billing User"),
            ("Confirmed", 0, "FFMS Finance Manager"),
            ("Invoiced", 0, "FFMS Finance Manager"),
        ],
        transitions=[
            ("Draft", "Confirm P&L", "Confirmed", "FFMS Finance Manager"),
            ("Confirmed", "Mark Invoiced", "Invoiced", "FFMS Finance Manager"),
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
