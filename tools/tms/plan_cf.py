"""Custom-field layout plan: one entry per target doctype.

mode "tab"     -> new "Transport" Tab Break appended at the end of the host form
mode "section" -> new collapsible "Transport" Section Break appended at the end of the host form
Fields come from spec.json custom_fields[target]; extras (item rows named in the spec text) are in EXTRA.
"""
from plan import sec

CF = {}      # target -> dict(src=<spec doctype name>, mode=, layout=[sec...], ov={field: {...}})

SCOPE_ISSUE = "eval:doc.issue_type=='Transport Exception'"

CF["Customer"] = dict(src="Customer Transport Profile → Customer", mode="tab", layout=[
    sec("Billing", ["tms_billing_party", "tms_default_billing_profile"], ["tms_default_detention_rule", "tms_default_fuel_surcharge_rule"]),
    sec("Defaults", ["tms_default_service_profile", "tms_default_route", "tms_preferred_vehicle_type", "tms_preferred_transporter"],
        ["tms_default_pickup_location", "tms_default_delivery_location"]),
    sec("Proof of Delivery", ["tms_pod_required", "tms_signed_pod_required", "tms_pod_photo_required", "tms_temperature_log_required"],
        ["tms_customer_reference_required", "tms_purchase_order_required", "tms_pod_due_hours", "tms_billing_quantity_on_shortage"]),
    sec("Trip Sharing", ["tms_allow_consolidated_trip"], ["tms_allow_multi_customer_trip"]),
], ov={})

CF["Logistics Location Group"] = dict(src="Route Cluster → Logistics Location Group", mode="section", layout=[
    sec("Transport", ["tms_is_route_zone", "tms_country"], ["tms_planning_manager", "tms_default_facility"]),
], ov={})

CF["Item"] = dict(src="Transport Expense Type → Item", mode="section", layout=[
    sec("Transport Expense", ["tms_expense_category", "tms_payable_to", "tms_rebill_item", "tms_expense_claim_type"],
        ["tms_receipt_required", "tms_approval_required", "tms_reimbursable", "tms_billable_to_customer"]),
], ov={
    "tms_expense_category": dict(mdep="eval:doc.item_group=='Transport Expenses'", default=""),
    "tms_payable_to": dict(mdep="eval:doc.item_group=='Transport Expenses'"),
    "tms_rebill_item": dict(mdep="eval:doc.tms_billable_to_customer", dep="eval:doc.tms_billable_to_customer"),
    "tms_expense_claim_type": dict(hrms="Expense Claim Type", desc="HRMS claim type (HRMS not installed)"),
})

CF["Vehicle"] = dict(src="Transport Vehicle → Vehicle", mode="tab", layout=[
    sec("Classification", ["tms_vehicle_type", "tms_ownership", "tms_transporter", "tms_asset"],
        ["tms_active", "tms_company", "tms_branch", "tms_default_driver"]),
    sec("Specification", ["tms_manufacturing_year", "tms_engine_number", "tms_number_of_axles", "tms_fuel_tank_capacity"],
        ["tms_maximum_weight", "tms_maximum_volume", "tms_crane_capacity"]),
    sec("Equipment", ["tms_temperature_controlled", "tms_container_transport", "tms_hazardous_allowed"]),
    sec("Telematics", ["tms_telematics_provider"], ["tms_telematics_vehicle_id"]),
    sec("Compliance Documents", ["tms_documents"]),
    sec("Compartments", ["tms_compartments"], collapsible=1, cdep="eval:doc.tms_compartments && doc.tms_compartments.length"),
    sec("Status", ["tms_current_status", "tms_current_location", "tms_next_service_date"],
        ["tms_last_position_at", "tms_last_position_lat", "tms_last_position_lng", "tms_next_service_odometer"]),
], ov={
    "tms_ownership": dict(default="Own"),
    "tms_active": dict(default="1"),
    "tms_transporter": dict(mdep="eval:['Subcontracted','Market Hire'].includes(doc.tms_ownership)", dep="eval:['Subcontracted','Market Hire'].includes(doc.tms_ownership)"),
    "tms_asset": dict(mdep="eval:['Own','Leased'].includes(doc.tms_ownership)", dep="eval:['Own','Leased'].includes(doc.tms_ownership)"),
    "tms_company": dict(mdep="eval:['Own','Leased'].includes(doc.tms_ownership)", dep="eval:['Own','Leased'].includes(doc.tms_ownership)", fetch="company"),
    "tms_maximum_weight": dict(fetch="tms_vehicle_type.maximum_weight", fie=1, ro=0),
    "tms_maximum_volume": dict(fetch="tms_vehicle_type.maximum_volume", fie=1, ro=0),
    "tms_current_status": dict(default="Available", std=1),
    "tms_vehicle_type": dict(std=1),
    "tms_telematics_vehicle_id": dict(search=1, unique=1),
    "tms_ownership_std": dict(),
})

CF["Driver"] = dict(src="Transport Driver → Driver", mode="tab", layout=[
    sec("Identity", ["tms_driver_type", "tms_company", "tms_branch"], ["tms_email", "tms_portal_user", "tms_legacy_driver_code"]),
    sec("Licence and Certification", ["tms_licence_country", "tms_hazardous_certified"], ["tms_hazardous_certificate_expiry"]),
    sec("Shift", ["tms_shift_start_time", "tms_default_vehicle"], ["tms_shift_end_time"]),
    sec("Compliance Documents", ["tms_documents"]),
    sec("Status", ["tms_current_status"]),
], ov={
    "tms_driver_type": dict(default="Employee"),
    "tms_hazardous_certificate_expiry": dict(mdep="eval:doc.tms_hazardous_certified", dep="eval:doc.tms_hazardous_certified"),
    "tms_current_status": dict(default="Available", std=1),
})

CF["Logistics Document Type"] = dict(src="Vehicle Document Type → Logistics Document Type", mode="section", layout=[
    sec("Transport", ["tms_applicable_vehicle_type"]),
], ov={})

CF["Logistics Checklist Template"] = dict(src="Vehicle Inspection Template → Logistics Checklist Template", mode="section", layout=[
    sec("Transport", ["tms_vehicle_type", "tms_inspection_type"], ["tms_effective_from", "tms_effective_to"]),
], ov={})

CF["Logistics Location"] = dict(src="Delivery Location Transport Profile → Logistics Location", mode="tab", layout=[
    sec("Site Access", ["tms_contact", "tms_working_days", "tms_special_instructions"], ["tms_access_time_from", "tms_access_time_to"]),
    sec("Appointments", ["tms_appointment_required", "tms_advance_appointment_hours"], ["tms_customer_free_minutes", "tms_detention_rule"]),
    sec("Vehicle Limits", ["tms_max_vehicle_length", "tms_max_vehicle_height", "tms_max_vehicle_weight"], ["tms_allowed_vehicle_types"]),
    sec("Facilities", ["tms_loading_facility_available", "tms_unloading_facility_available"], ["tms_geofence_radius_m"]),
], ov={
    "tms_appointment_required": dict(),
    "tms_advance_appointment_hours": dict(dep="eval:doc.tms_appointment_required"),
    "tms_geofence_radius_m": dict(default="200"),
})

CF["Data Import"] = dict(src="Transport Import Batch → Data Import", mode="section", layout=[
    sec("Transport", ["tms_source_system"], ["tms_import_type"]),
], ov={})

CF["Issue"] = dict(src="Delivery Exception → Issue", mode="tab", layout=[
    sec("Exception", ["tms_exception_type", "tms_occurred_at", "tms_location"], ["tms_billing_impact", "tms_liable_party", "tms_claim_amount"]),
    sec("Links", ["tms_logistics_job", "tms_transport_job"], ["tms_trip", "tms_trip_stop_id", "tms_proof_of_delivery"]),
    sec("Impact", ["tms_affected_quantity", "tms_estimated_delay_minutes"], ["tms_customer_notified", "tms_customer_notified_at"]),
    sec("Customer Impact", ["tms_customer_impact"]),
    sec("References", ["tms_status_event"]),
], ov={
    "tms_exception_type": dict(mdep=SCOPE_ISSUE, std=1),
    "tms_occurred_at": dict(mdep=SCOPE_ISSUE),
    "tms_billing_impact": dict(mdep=SCOPE_ISSUE, default="None"),
    "tms_customer_notified_at": dict(dep="eval:doc.tms_customer_notified"),
    "tms_transport_job": dict(search=1),
})

CF["Logistics Checklist"] = dict(src="Vehicle Inspection → Logistics Checklist", mode="section", layout=[
    sec("Vehicle Inspection", ["tms_vehicle", "tms_driver", "tms_odometer_reading"], ["tms_overall_result", "tms_dispatch_blocked", "tms_asset_repair"]),
], ov={
    "tms_vehicle": dict(mdep="eval:['Transport Trip','Vehicle'].includes(doc.reference_doctype)"),
})

CF["Asset Repair"] = dict(src="Vehicle Service Request → Asset Repair", mode="section", layout=[
    sec("Transport", ["tms_vehicle", "tms_service_type", "tms_priority", "tms_odometer"],
        ["tms_workshop", "tms_planned_service_date", "tms_maintenance_rule", "tms_source_checklist", "tms_vehicle_out_of_service", "tms_insurance_claim"]),
], ov={
    "tms_vehicle": dict(reqd0=1),
    "tms_service_type": dict(mdep="eval:doc.tms_vehicle", dep="eval:doc.tms_vehicle"),
    "tms_priority": dict(default="Medium", dep="eval:doc.tms_vehicle"),
    "tms_vehicle_out_of_service": dict(dep="eval:doc.tms_vehicle"),
})

CF["Purchase Order"] = dict(src="Transporter Trip Order → Purchase Order", mode="section", layout=[
    sec("Trip Order", ["tms_trip", "tms_transport_rate_contract", "tms_tender_status", "tms_tender_deadline"],
        ["tms_accepted_at", "tms_transporter_reference", "tms_vehicle", "tms_driver", "tms_rejection_reason"]),
], ov={
    "tms_tender_status": dict(mdep="eval:doc.tms_trip", dep="eval:doc.tms_trip", default="", std=1),
    "tms_trip": dict(reqd0=1, search=1),
    "tms_rejection_reason": dict(dep="eval:doc.tms_tender_status=='Rejected'"),
    "tms_accepted_at": dict(dep="eval:doc.tms_tender_status=='Accepted'"),
})

CF["Purchase Invoice"] = dict(src="Carrier Freight Bill → Purchase Invoice", mode="section", layout=[
    sec("Freight Bill", ["tms_is_freight_bill", "tms_claimed_amount"], ["tms_match_status", "tms_variance_amount"]),
], ov={
    "tms_claimed_amount": dict(dep="eval:doc.tms_is_freight_bill"),
    "tms_match_status": dict(dep="eval:doc.tms_is_freight_bill", std=1),
    "tms_variance_amount": dict(dep="eval:doc.tms_is_freight_bill"),
})

WF_FIELD = dict(fieldname="tms_workflow_state", fieldtype="Link", options="Workflow State", label="TMS Workflow State",
                hidden=1, allow_on_submit=1, no_copy=1, read_only=1)

# Item-row custom fields that the spec text names for PO / PI rows (not in the field tables)
EXTRA = {
    # state fields for the custom-field-driven workflows (owned by TMS so uninstall removes them)
    "Purchase Invoice": [dict(WF_FIELD)],
    "Asset Repair": [dict(WF_FIELD)],
    "Logistics Charge Entry": [dict(WF_FIELD)],
    "Purchase Order Item": [
        dict(fieldname="tms_transport_job", fieldtype="Link", options="Transport Job", label="Transport Job", insert_after="logistics_segment"),
        dict(fieldname="tms_rate_line_id", fieldtype="Data", label="Rate Line ID", read_only=1, insert_after="tms_transport_job"),
    ],
    "Purchase Invoice Item": [
        dict(fieldname="tms_trip", fieldtype="Link", options="Transport Trip", label="Trip", insert_after="logistics_segment"),
        dict(fieldname="tms_transport_job", fieldtype="Link", options="Transport Job", label="Transport Job", insert_after="tms_trip"),
        dict(fieldname="tms_expected_amount", fieldtype="Currency", label="Expected Amount", read_only=1, insert_after="tms_transport_job"),
        dict(fieldname="tms_variance_reason", fieldtype="Small Text", label="Variance Reason", insert_after="tms_expected_amount"),
        dict(fieldname="tms_cost_accrual", fieldtype="Link", options="Logistics Cost Accrual", label="Cost Accrual", read_only=1, insert_after="tms_variance_reason"),
        dict(fieldname="tms_matching_status", fieldtype="Data", label="Matching Status", read_only=1, insert_after="tms_cost_accrual"),
    ],
}

# Tables used by Vehicle/Driver: child doctypes (TMS-owned)
CF_TABLES = {"Transport Compliance Document", "Vehicle Compartment", "Transport Allowed Vehicle Type"}
