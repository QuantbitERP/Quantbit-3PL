"""Layout plan + per-field overrides for every TMS DocType (fields/types come from spec.json).

Layout DSL
  tab("Details")                       Tab Break
  sec(label, left, right=None, c3=None, **opts)   Section Break with 1-3 columns
Field overrides (O[doctype][field]) keys: dep, mdep, rdep, fetch, fie (fetch_if_empty), default, desc,
  ro, hidden, ilv, std, idx, bold, prev, aos (allow_on_submit), opts, label, nocopy
"""

def tab(name):
    return dict(t="T", name=name)


def sec(label, left, right=None, c3=None, **kw):
    cols = [left] + ([right] if right else []) + ([c3] if c3 else [])
    return dict(t="S", label=label, cols=cols, **kw)


L = {}   # layouts
O = {}   # overrides
C = {}   # doctype config

# --------------------------------------------------------------------------------------------
# M-001 Transport Settings (Single)
# --------------------------------------------------------------------------------------------
C["Transport Settings"] = dict(single=1, perm="admin")
L["Transport Settings"] = [
    tab("Defaults"),
    sec(None, ["default_service_type", "default_transport_mode"], ["default_transport_facility"]),
    sec("Units", ["default_distance_uom", "default_weight_uom", "default_volume_uom"],
        ["default_fuel_uom", "default_temperature_uom"]),
    sec("Item Groups", ["charge_item_group"], ["expense_item_group"]),
    sec("Policy", ["credit_check_on_request", "bill_on"], ["billing_quantity_on_shortage"]),
    tab("Rules"),
    sec("Requests", ["require_transport_request_approval", "allow_job_without_transport_request",
                      "duplicate_check_window_hours"],
        ["auto_resolve_customer_rate", "auto_resolve_transporter_rate", "rate_exception_requires_approval"]),
    sec("Trips", ["allow_multi_job_trip", "allow_multi_customer_trip", "allow_vehicle_overbooking",
                   "capacity_tolerance_percent", "require_commercial_lock_before_trip"],
        ["max_driving_minutes_per_day", "min_rest_minutes_between_trips", "document_expiry_reminder_days",
         "block_on_overdue_maintenance"]),
    sec("Delivery", ["pod_due_hours"], ["cancellation_charge_after"]),
    tab("Commercial"),
    sec("Charges", ["auto_create_charge_entries", "auto_calculate_detention", "auto_calculate_fuel_surcharge",
                    "auto_create_transporter_trip_order", "tender_response_hours"],
        ["auto_create_cost_allocation", "default_allocation_basis", "internal_fleet_cost_posting_enabled",
         "require_trip_settlement"]),
    sec("Tolerances", ["freight_bill_tolerance_percent", "freight_bill_tolerance_amount",
                       "accrue_uninvoiced_trips"], ["expense_tolerance_percent"]),
    tab("Tracking"),
    sec("Telematics", ["enable_telematics", "default_telematics_provider"],
        ["location_update_interval_minutes", "telematics_silence_alert_minutes"]),
    sec("Exceptions", ["late_arrival_tolerance_minutes", "route_deviation_tolerance_km",
                       "auto_create_route_deviation_exception"], ["temperature_excursion_tolerance"]),
]
O["Transport Settings"] = {
    "charge_item_group": dict(desc="Defaults to Logistics Charges"),
    "expense_item_group": dict(desc="Defaults to Transport Expenses"),
    "credit_check_on_request": dict(default="Warn"),
    "bill_on": dict(default="POD Verified"),
    "billing_quantity_on_shortage": dict(default="Delivered Quantity"),
    "default_allocation_basis": dict(default="Chargeable Weight"),
    "cancellation_charge_after": dict(default="Dispatched"),
    "duplicate_check_window_hours": dict(default="24"),
    "max_driving_minutes_per_day": dict(default="540"),
    "min_rest_minutes_between_trips": dict(default="480"),
    "document_expiry_reminder_days": dict(default="30"),
    "pod_due_hours": dict(default="48"),
    "tender_response_hours": dict(default="4"),
    "capacity_tolerance_percent": dict(default="0", depends="eval:doc.allow_vehicle_overbooking", dep="eval:doc.allow_vehicle_overbooking"),
    "default_telematics_provider": dict(dep="eval:doc.enable_telematics"),
    "location_update_interval_minutes": dict(dep="eval:doc.enable_telematics", default="5"),
    "telematics_silence_alert_minutes": dict(dep="eval:doc.enable_telematics", default="30"),
    "route_deviation_tolerance_km": dict(default="2"),
    "auto_create_route_deviation_exception": dict(default="1"),
    "late_arrival_tolerance_minutes": dict(default="30"),
    "temperature_excursion_tolerance": dict(default="2"),
    "freight_bill_tolerance_percent": dict(default="2"),
    "expense_tolerance_percent": dict(default="10"),
    "auto_create_charge_entries": dict(default="1"),
    "auto_resolve_customer_rate": dict(default="1"),
    "auto_resolve_transporter_rate": dict(default="1"),
    "auto_create_transporter_trip_order": dict(default="1"),
    "auto_calculate_detention": dict(default="1"),
    "auto_create_cost_allocation": dict(default="1"),
    "rate_exception_requires_approval": dict(default="1"),
}
for _k, _v in O["Transport Settings"].items():
    _v.pop("depends", None)

# --------------------------------------------------------------------------------------------
# M-003 Transport Route + Stop
# --------------------------------------------------------------------------------------------
C["Transport Route"] = dict(kind="master", code="route_code", title="route_name", write="planner",
                            list=["route_code", "route_name", "origin", "destination", "active"],
                            std=["active", "company"], prev=["route_name", "origin", "destination", "distance"],
                            search=["route_name", "origin", "destination"])
L["Transport Route"] = [
    tab("Details"),
    sec(None, ["route_code", "route_name", "company"], ["active"]),
    sec("Lane", ["origin", "origin_zone"], ["destination", "destination_zone"]),
    sec("Planning", ["distance", "transit_hours", "transport_mode"],
        ["distance_uom", "default_service_profile", "default_segment"]),
    sec("Rules", ["cross_border", "customs_clearance_required", "toll_route"],
        ["hazardous_allowed", "temperature_controlled_allowed"]),
    sec("Management", ["route_manager"], ["legacy_route_code"], collapsible=1,
        cdep="eval:doc.route_manager || doc.legacy_route_code"),
    tab("Stops"),
    sec("Stops", ["stops"]),
    sec("Notes", ["notes"]),
]
O["Transport Route"] = {
    "route_code": dict(bold=1),
    "route_name": dict(idx=1),
    "origin": dict(idx=1), "destination": dict(idx=1),
    "active": dict(default="1"),
    "hazardous_allowed": dict(default="0"),
}
C["Transport Route Stop"] = dict(kind="child",
                                 grid=[("sequence", 1), ("location", 3), ("stop_type", 2),
                                       ("distance_from_previous", 2), ("transit_hours_from_previous", 2)])
L["Transport Route Stop"] = [
    sec(None, ["sequence", "location", "stop_type"], ["distance_from_previous", "transit_hours_from_previous",
                                                      "cumulative_distance"]),
    sec("Customs", ["clearance_type", "clearing_agent"], ["mandatory_stop", "planned_stop_minutes"], collapsible=1,
        cdep="eval:doc.clearance_type || doc.clearing_agent"),
    sec(None, ["stop_id"]),
]
O["Transport Route Stop"] = {
    "stop_id": dict(hidden=1, ro=1),
    "clearing_agent": dict(dep="eval:doc.clearance_type"),
    "stop_type": dict(default="Via"),
}

# --------------------------------------------------------------------------------------------
# M-005 Transport Vehicle Type
# --------------------------------------------------------------------------------------------
C["Transport Vehicle Type"] = dict(kind="master", code="vehicle_type_code", title="vehicle_type_name", write="fleet",
                                   list=["vehicle_type_code", "vehicle_type_name", "vehicle_category", "maximum_weight", "active"],
                                   std=["active", "vehicle_category", "body_type"],
                                   prev=["vehicle_type_name", "vehicle_category", "maximum_weight", "maximum_volume"],
                                   search=["vehicle_type_name", "vehicle_category"])
L["Transport Vehicle Type"] = [
    sec(None, ["vehicle_type_code", "vehicle_type_name"], ["active"]),
    sec("Classification", ["vehicle_category", "body_type"],
        ["temperature_controlled", "container_transport", "hazardous_allowed", "crane_equipped"]),
    sec("Capacity", ["maximum_weight", "weight_uom", "maximum_volume", "volume_uom"],
        ["maximum_packages", "maximum_pallets", "max_containers_teu", "number_of_axles"]),
    sec("Dimensions", ["length", "width", "height"], ["dimension_uom"], collapsible=1,
        cdep="eval:doc.length || doc.width || doc.height"),
    sec("Costing", ["standard_cost_per_km"]),
    sec("Notes", ["notes"]),
]
O["Transport Vehicle Type"] = {
    "vehicle_type_code": dict(bold=1), "active": dict(default="1"),
    "vehicle_category": dict(default="Truck"),
    "weight_uom": dict(fetch_setting="default_weight_uom"),
    "volume_uom": dict(fetch_setting="default_volume_uom"),
    "dimension_uom": dict(),
    "maximum_weight": dict(desc="Legal payload; hard limit at dispatch"),
}

# --------------------------------------------------------------------------------------------
# M-006 Transport Service Profile
# --------------------------------------------------------------------------------------------
C["Transport Service Profile"] = dict(kind="master", code="service_profile_code", title="service_profile_name", write="planner",
                                      list=["service_profile_code", "service_profile_name", "logistics_service_type", "service_mode", "active"],
                                      std=["active", "service_mode", "logistics_service_type"],
                                      prev=["service_profile_name", "service_mode", "movement_type", "default_route"],
                                      search=["service_profile_name", "service_mode"])
L["Transport Service Profile"] = [
    tab("Details"),
    sec(None, ["service_profile_code", "service_profile_name"], ["active"]),
    sec("Service", ["logistics_service_type", "service_mode"], ["transport_mode", "movement_type"]),
    sec("Defaults", ["default_route", "default_vehicle_type", "default_segment"],
        ["default_rate_basis", "dimension_calculation_profile", "temperature_class"]),
    sec("Options", ["dedicated_vehicle", "consolidated_transport", "container_transport", "round_trip"],
        ["hazardous_allowed", "pod_required", "dock_appointment_required", "trip_settlement_required"]),
    tab("Controls"),
    sec("Gates and Templates", ["default_document_gate", "default_milestone_template"],
        ["pre_trip_checklist_template"]),
    sec("Notes", ["notes"]),
]
O["Transport Service Profile"] = {
    "service_profile_code": dict(bold=1), "active": dict(default="1"),
    "transport_mode": dict(fetch="logistics_service_type.transport_mode"),
    "service_mode": dict(default="FTL"),
    "pod_required": dict(default="1"),
    "pre_trip_checklist_template": dict(),
}

# --------------------------------------------------------------------------------------------
# M-008 Transport Rate Contract + Rate Line + Allowed Vehicle Type
# --------------------------------------------------------------------------------------------
C["Transport Rate Contract"] = dict(kind="transaction", prefix="TRC-.YYYY.-.#####", submittable=1, title="contract_name",
                                    write="pricing", list=["contract_name", "rate_direction", "party", "valid_to", "status"],
                                    std=["status", "rate_direction", "company", "party_type"],
                                    prev=["contract_name", "party", "valid_from", "valid_to"],
                                    search=["contract_name", "party", "contract"], status="status")
L["Transport Rate Contract"] = [
    tab("Details"),
    sec(None, ["naming_series", "contract_name", "contract"], ["currency", "priority"]),
    sec("Scope", ["service_profile", "route", "rate_type"], ["segment", "transport_mode", "origin_zone", "destination_zone"]),
    sec("Validity", ["valid_from"], ["valid_to"]),
    sec("Commercial", ["billing_party", "minimum_invoice_amount"], ["payment_terms_template"]),
    tab("Rates"),
    sec("Rate Lines", ["rate_lines"]),
    sec("Notes", ["notes"]),
    tab("Status"),
    sec("Status", ["status", "rate_direction"], ["company", "party_type", "party"]),
    sec(None, ["amended_from"]),
]
O["Transport Rate Contract"] = {
    "naming_series": dict(opts="TRC-.YYYY.-.#####"),
    "contract": dict(idx=1),
    "rate_direction": dict(ro=1),
    "company": dict(fetch="contract.custom_ils_company", fie=1),
    "party_type": dict(ro=1),
    "party": dict(fetch="contract.party_name", fie=1, opts="party_type"),
    "billing_party": dict(dep="eval:doc.rate_direction=='Sell'"),
    "minimum_invoice_amount": dict(dep="eval:doc.rate_direction=='Sell'"),
    "payment_terms_template": dict(dep="eval:doc.rate_direction=='Buy'"),
    "valid_from": dict(fetch="contract.start_date", fie=1),
    "valid_to": dict(fetch="contract.end_date", fie=1),
    "currency": dict(fetch="company.default_currency"),
    "priority": dict(default="10", desc="Lower wins"),
    "status": dict(default="Draft", ro=1),
    "rate_lines": dict(),
}
C["Transport Rate Line"] = dict(kind="child",
                                grid=[("origin", 2), ("origin_zone", 2), ("vehicle_type", 2), ("charge_item", 2), ("rate", 1), ("active", 1)])
L["Transport Rate Line"] = [
    sec(None, ["charge_item", "rate_basis", "rate", "uom"], ["vehicle_type", "container_type", "temperature_class", "active"]),
    sec("Lane", ["origin", "destination"], ["origin_zone", "destination_zone"]),
    sec("Pricing", ["rate_type", "charge_period", "minimum_amount", "maximum_amount"],
        ["lump_sum", "round_trip_rate", "empty_return_rate"]),
    sec("Slabs", ["weight_from", "weight_to", "volume_from", "volume_to"],
        ["distance_from", "distance_to", "quantity_from", "quantity_to"], collapsible=1,
        cdep="eval:doc.weight_from || doc.weight_to || doc.volume_from || doc.volume_to || doc.distance_from || doc.distance_to || doc.quantity_from || doc.quantity_to"),
    sec("Surcharges", ["detention_rule"], ["fuel_surcharge_rule"], collapsible=1,
        cdep="eval:doc.detention_rule || doc.fuel_surcharge_rule"),
    sec("Buy Terms", ["carrier_free_minutes", "loading_free_minutes", "unloading_free_minutes"],
        ["driver_allowance_included", "tolls_included", "fuel_included", "tax_included"],
        collapsible=1, dep="eval:parent.rate_direction=='Buy'",
        cdep="eval:doc.carrier_free_minutes || doc.loading_free_minutes || doc.unloading_free_minutes || doc.driver_allowance_included || doc.tolls_included || doc.fuel_included || doc.tax_included"),
    sec(None, ["rate_line_id"]),
]
O["Transport Rate Line"] = {
    "rate_line_id": dict(hidden=1, ro=1),
    "active": dict(default="1"),
    "charge_item": dict(),
    "rate": dict(),
    "carrier_free_minutes": dict(dep="eval:parent.rate_direction=='Buy'"),
    "loading_free_minutes": dict(dep="eval:parent.rate_direction=='Buy'"),
    "unloading_free_minutes": dict(dep="eval:parent.rate_direction=='Buy'"),
    "driver_allowance_included": dict(dep="eval:parent.rate_direction=='Buy'"),
    "tolls_included": dict(dep="eval:parent.rate_direction=='Buy'"),
    "fuel_included": dict(dep="eval:parent.rate_direction=='Buy'"),
    "tax_included": dict(dep="eval:parent.rate_direction=='Buy'"),
}
C["Transport Allowed Vehicle Type"] = dict(kind="child", grid=[("vehicle_type", 10)])
L["Transport Allowed Vehicle Type"] = [sec(None, ["vehicle_type"])]
O["Transport Allowed Vehicle Type"] = {}

# Compliance document / compartment children (used through Table custom fields)
C["Transport Compliance Document"] = dict(kind="child",
                                          grid=[("document_type", 3), ("document_number", 2), ("expiry_date", 2), ("status", 2), ("attachment", 1)])
L["Transport Compliance Document"] = [
    sec(None, ["document_type", "document_number", "issuing_authority"], ["issue_date", "expiry_date", "attachment"]),
    sec("Status", ["status", "verified_by"], ["verified_at"]),
    sec(None, ["line_id"]),
]
O["Transport Compliance Document"] = {
    "line_id": dict(hidden=1, ro=1),
    "expiry_date": dict(mdep="eval:doc.document_type && doc.__expiry_required"),
    "attachment": dict(mdep="eval:doc.document_type && doc.__attachment_required"),
    "status": dict(ro=1),
}
C["Vehicle Compartment"] = dict(kind="child",
                                grid=[("compartment_number", 2), ("compartment_type", 2), ("capacity_volume", 2), ("temperature_class", 2),
                                      ("minimum_temperature", 1), ("maximum_temperature", 1)])
L["Vehicle Compartment"] = [
    sec(None, ["compartment_number", "compartment_type", "capacity_volume"], ["temperature_class", "minimum_temperature", "maximum_temperature"]),
    sec(None, ["compartment_id"]),
]
O["Vehicle Compartment"] = {"compartment_id": dict(hidden=1, ro=1), "compartment_type": dict(default="Dry")}

# --------------------------------------------------------------------------------------------
# M-014 Maintenance Rule
# --------------------------------------------------------------------------------------------
C["Maintenance Rule"] = dict(kind="master", code="rule_code", title="rule_name", write="fleet",
                             list=["rule_code", "rule_name", "maintenance_type", "vehicle_type", "active"],
                             std=["active", "maintenance_type", "applies_to_ownership"],
                             prev=["rule_name", "maintenance_type", "odometer_interval", "day_interval"],
                             search=["rule_name", "maintenance_type"])
L["Maintenance Rule"] = [
    sec(None, ["rule_code", "rule_name"], ["active"]),
    sec("Applies To", ["vehicle_type", "maintenance_type"], ["applies_to_ownership", "service_item"]),
    sec("Intervals", ["odometer_interval", "day_interval", "engine_hour_interval"],
        ["warning_before_distance", "warning_before_days"]),
    sec("Rules", ["blocking_when_overdue"], ["create_asset_maintenance"]),
    sec("Workshop", ["preferred_supplier", "estimated_cost"], ["currency"], collapsible=1,
        cdep="eval:doc.preferred_supplier || doc.estimated_cost"),
    sec("Notes", ["notes"]),
]
O["Maintenance Rule"] = {"rule_code": dict(bold=1), "active": dict(default="1"),
                         "applies_to_ownership": dict(default="Own and Leased"),
                         "maintenance_type": dict(default="Preventive"),
                         "create_asset_maintenance": dict(dep="eval:doc.applies_to_ownership!='Subcontracted'")}

# --------------------------------------------------------------------------------------------
# M-015 Driver Allowance Rule
# --------------------------------------------------------------------------------------------
C["Driver Allowance Rule"] = dict(kind="master", code="rule_code", title="rule_name", write="pricing_finance",
                                  list=["rule_code", "rule_name", "allowance_type", "amount", "active"],
                                  std=["active", "allowance_type", "driver_type", "company"],
                                  prev=["rule_name", "allowance_type", "amount", "currency"],
                                  search=["rule_name", "allowance_type"])
L["Driver Allowance Rule"] = [
    tab("Details"),
    sec(None, ["rule_code", "rule_name", "company"], ["active"]),
    sec("Allowance", ["allowance_type", "rate_basis", "expense_item"], ["amount", "currency", "salary_component"]),
    sec("Validity", ["effective_from"], ["effective_to"]),
    tab("Scope"),
    sec("Lane", ["route", "segment", "service_profile"], ["origin_zone", "destination_zone", "vehicle_type"]),
    sec("Applicability", ["driver_type", "trip_type", "overnight_required"], ["minimum_hours", "minimum_distance"]),
]
O["Driver Allowance Rule"] = {"rule_code": dict(bold=1), "active": dict(default="1"),
                              "allowance_type": dict(default="Daily Allowance"),
                              "currency": dict(fetch="company.default_currency", fie=1),
                              "effective_from": dict(default="Today"),
                              "salary_component": dict(dep="eval:doc.driver_type=='Employee' || !doc.driver_type",
                                                       desc="HRMS component for employee drivers (HRMS not installed)",
                                                       hrms="Salary Component")}

# --------------------------------------------------------------------------------------------
# M-016 Telematics Provider
# --------------------------------------------------------------------------------------------
C["Telematics Provider"] = dict(kind="master", code="provider_code", title="provider_name", write="fleet",
                                list=["provider_code", "provider_name", "integration_endpoint", "active"],
                                std=["active"], prev=["provider_name", "integration_endpoint", "polling_interval_minutes"],
                                search=["provider_name"])
L["Telematics Provider"] = [
    sec(None, ["provider_code", "provider_name"], ["active"]),
    sec("Connection", ["integration_endpoint", "polling_interval_minutes"], ["vehicle_identifier_field", "driver_identifier_field"]),
    sec("Capabilities", ["location_update_supported", "odometer_supported", "fuel_supported"],
        ["temperature_supported", "geofence_supported"]),
    sec("Notes", ["notes"]),
]
O["Telematics Provider"] = {"provider_code": dict(bold=1), "active": dict(default="1"),
                            "vehicle_identifier_field": dict(default="Telematics Vehicle ID"),
                            "location_update_supported": dict(default="1"),
                            "polling_interval_minutes": dict(default="5")}

# --------------------------------------------------------------------------------------------
# M-018 Detention Rule
# --------------------------------------------------------------------------------------------
C["Detention Rule"] = dict(kind="master", code="rule_code", title="rule_name", write="pricing",
                           list=["rule_code", "rule_name", "rule_type", "free_minutes", "active"],
                           std=["active", "rule_type", "stop_type"],
                           prev=["rule_name", "rule_type", "free_minutes", "rate_per_period"],
                           search=["rule_name", "customer", "transporter"])
L["Detention Rule"] = [
    tab("Details"),
    sec(None, ["rule_code", "rule_name", "rule_type"], ["active"]),
    sec("Party", ["customer"], ["transporter"]),
    sec("Clock", ["clock_start", "free_minutes", "calculation_period_minutes"],
        ["clock_end", "rounding_method", "exclude_if_vehicle_late"]),
    sec("Charge", ["charge_item", "rate_per_period", "minimum_amount"], ["currency", "maximum_amount"]),
    sec("Validity", ["effective_from"], ["effective_to"]),
    tab("Scope"),
    sec("Where", ["segment", "route", "location"], ["vehicle_type", "stop_type"]),
    sec("Control", ["approval_required"], ["evidence_required"]),
    sec("Basis", ["rate_basis"], ["charge_period"], collapsible=1, cdep="eval:doc.rate_basis || doc.charge_period"),
]
O["Detention Rule"] = {"rule_code": dict(bold=1), "active": dict(default="1"),
                       "rule_type": dict(default="Customer (Sell)"),
                       "customer": dict(dep="eval:doc.rule_type=='Customer (Sell)'", mdep="eval:doc.rule_type=='Customer (Sell)'"),
                       "transporter": dict(dep="eval:doc.rule_type=='Transporter (Buy)'", mdep="eval:doc.rule_type=='Transporter (Buy)'"),
                       "clock_start": dict(default="Later of Arrival and Appointment"),
                       "clock_end": dict(default="Departure"),
                       "exclude_if_vehicle_late": dict(dep="eval:doc.rule_type=='Customer (Sell)'"),
                       "free_minutes": dict(default="120"),
                       "calculation_period_minutes": dict(default="60"),
                       "rounding_method": dict(default="Up"),
                       "stop_type": dict(default="Any"),
                       "currency": dict(fetch="customer.default_currency"),
                       "effective_from": dict(default="Today")}

# --------------------------------------------------------------------------------------------
# M-019 Fuel Surcharge Rule
# --------------------------------------------------------------------------------------------
C["Fuel Surcharge Rule"] = dict(kind="master", code="rule_code", title="rule_name", write="pricing",
                                list=["rule_code", "rule_name", "calculation_method", "fuel_type", "active"],
                                std=["active", "fuel_type", "calculation_method"],
                                prev=["rule_name", "fuel_type", "calculation_method", "base_fuel_price"],
                                search=["rule_name", "customer", "transporter"])
L["Fuel Surcharge Rule"] = [
    tab("Details"),
    sec(None, ["rule_code", "rule_name"], ["active"]),
    sec("Fuel Index", ["fuel_type", "fuel_index_item", "fuel_index_price_list"], ["base_fuel_price", "currency", "index_source"]),
    sec("Method", ["calculation_method", "price_step", "fixed_percentage"],
        ["percentage_per_price_change", "minimum_percentage", "maximum_percentage"]),
    sec("Charge", ["charge_item"], ["rate_basis"]),
    sec("Validity", ["effective_from"], ["effective_to"]),
    tab("Scope"),
    sec("Party", ["customer", "segment"], ["transporter", "route", "service_profile"]),
    sec("Notes", ["notes"]),
]
O["Fuel Surcharge Rule"] = {"rule_code": dict(bold=1), "active": dict(default="1"),
                            "fuel_type": dict(default="Diesel"),
                            "calculation_method": dict(default="Percentage per Price Step"),
                            "price_step": dict(dep="eval:doc.calculation_method=='Percentage per Price Step'"),
                            "percentage_per_price_change": dict(dep="eval:doc.calculation_method=='Percentage per Price Step'"),
                            "fixed_percentage": dict(dep="eval:doc.calculation_method=='Fixed Percentage'"),
                            "effective_from": dict(default="Today")}

# --------------------------------------------------------------------------------------------
# T-003 Transport Request + Item + Stop
# --------------------------------------------------------------------------------------------
C["Transport Request"] = dict(kind="transaction", prefix="TREQ-.YYYY.-.#####", submittable=1, write="request",
                              date="request_date", list=["customer", "route", "request_date", "operational_status", "priority"],
                              std=["operational_status", "company", "request_stage", "billing_status", "priority"],
                              prev=["customer", "route", "request_date", "operational_status"],
                              search=["customer", "external_reference", "customer_reference", "route"],
                              status="operational_status", title="customer")
L["Transport Request"] = [
    tab("Details"),
    sec(None, ["naming_series", "request_date", "customer", "service_profile"], ["request_stage", "company", "logistics_job", "route"]),
    sec("References", ["customer_reference", "customer_purchase_order", "external_reference"],
        ["requesting_module", "source_doctype", "source_document", "source_line_key"], collapsible=0),
    sec("Schedule", ["requested_pickup_from", "requested_delivery_from", "priority"],
        ["requested_pickup_to", "requested_delivery_to"]),
    sec("Vehicle", ["required_vehicle_type", "number_of_vehicles"], ["transporter_preference"]),
    sec("Accounting", ["segment", "branch"], ["billing_party", "transport_mode"], collapsible=1, cdep="eval:doc.segment || doc.billing_party"),
    tab("Cargo"),
    sec("Classification", ["cargo_class", "commodity_group", "temperature_class"],
        ["dangerous_goods_classification", "un_number", "high_value_cargo", "declared_value"]),
    sec("Container", ["container_type", "number_of_containers"], ["container_number"], collapsible=1,
        cdep="eval:doc.container_type || doc.container_number"),
    sec("Items", ["items"]),
    sec("Totals", ["total_packages", "total_gross_weight", "total_volume"], ["total_pallets", "chargeable_weight"]),
    tab("Stops"),
    sec("Stops", ["stops"]),
    sec("Delivery Terms", ["appointment_required", "pod_required"], ["transit_permit_number", "transit_permit_valid_to"]),
    sec("Instructions", ["special_instructions"]),
    tab("Status"),
    sec("Status", ["operational_status", "billing_status"], ["transport_jobs_created", "cancellation_reason"]),
    sec(None, ["amended_from"]),
]
O["Transport Request"] = {
    "naming_series": dict(opts="TREQ-.YYYY.-.#####"),
    "request_stage": dict(default="Order", idx=1),
    "request_date": dict(default="Today"),
    "logistics_job": dict(mdep="eval:doc.request_stage=='Order' && doc.docstatus==1", desc="Auto-created on submit when blank", nocopy=1),
    "requesting_module": dict(default="Manual"),
    "company": dict(fetch="logistics_job.company", fie=1, rdep="eval:doc.logistics_job"),
    "branch": dict(fetch="logistics_job.branch", fie=1, rdep="eval:doc.logistics_job"),
    "customer": dict(fetch="logistics_job.customer", fie=1, rdep="eval:doc.logistics_job", idx=1, bold=1),
    "billing_party": dict(fetch="customer.tms_billing_party", fie=1, ro=0, rdep="eval:0"),
    "segment": dict(fetch="logistics_job.segment", fie=1, rdep="eval:doc.logistics_job"),
    "service_profile": dict(fetch="customer.tms_default_service_profile", fie=1),
    "transport_mode": dict(fetch="service_profile.transport_mode", fie=1),
    "route": dict(fetch="customer.tms_default_route", fie=1, idx=1),
    "customer_reference": dict(mdep="eval:doc.__customer_reference_required", dep=None),
    "customer_purchase_order": dict(mdep="eval:doc.__purchase_order_required"),
    "external_reference": dict(idx=1, desc="Customer's order number; unique per customer"),
    "un_number": dict(mdep="eval:doc.dangerous_goods_classification", dep="eval:doc.dangerous_goods_classification"),
    "transit_permit_number": dict(mdep="eval:doc.__permit_required", dep="eval:doc.__permit_required || doc.transit_permit_number"),
    "transit_permit_valid_to": dict(mdep="eval:doc.transit_permit_number", dep="eval:doc.transit_permit_number"),
    "priority": dict(default="Normal"),
    "number_of_vehicles": dict(default="1"),
    "pod_required": dict(fetch="customer.tms_pod_required", fie=1, ro=0, rdep="eval:0"),
    "appointment_required": dict(),
    "operational_status": dict(default="Draft", ro=1, std=1),
    "billing_status": dict(default="Not Billed", ro=1),
    "cancellation_reason": dict(mdep="eval:doc.operational_status=='Cancelled'", dep="eval:doc.operational_status=='Cancelled' || doc.cancellation_reason", ro=0, rdep="eval:doc.docstatus==1 && doc.operational_status!='Cancelled'", aos=1),
    "stops": dict(),
    "items": dict(),
    "source_document": dict(opts="source_doctype", dep="eval:doc.source_doctype"),
}
C["Transport Request Item"] = dict(kind="child",
                                   grid=[("item_description", 3), ("package_uom", 2), ("number_of_packages", 1), ("gross_weight", 2), ("volume", 2)])
L["Transport Request Item"] = [
    sec(None, ["item", "item_description", "package_uom", "number_of_packages"], ["quantity", "uom", "pallet_quantity"]),
    sec("Weight and Volume", ["gross_weight", "net_weight"], ["volume"]),
    sec("Handling", ["dangerous_goods_classification", "customer_line_reference"], ["pickup_stop_id", "delivery_stop_id"], collapsible=1,
        cdep="eval:doc.dangerous_goods_classification || doc.pickup_stop_id || doc.delivery_stop_id"),
    sec(None, ["request_line_id"]),
]
O["Transport Request Item"] = {"request_line_id": dict(hidden=1, ro=1),
                               "item_description": dict(fetch="item.item_name", fie=1)}
C["Transport Request Stop"] = dict(kind="child",
                                   grid=[("sequence", 1), ("stop_type", 2), ("location", 3), ("requested_from", 2), ("requested_to", 2)])
L["Transport Request Stop"] = [
    sec(None, ["sequence", "stop_type", "location"], ["requested_from", "requested_to", "reference_number"]),
    sec("Handling", ["loading_required", "unloading_required"], ["appointment_required"]),
    sec("Contact", ["address", "contact_person"], ["contact_phone"], collapsible=1, cdep="eval:doc.address || doc.contact_person"),
    sec(None, ["stop_id"]),
]
O["Transport Request Stop"] = {"stop_id": dict(hidden=1, ro=1),
                               "address": dict(fetch="location.address", fie=1),
                               "contact_person": dict(fetch="location.tms_contact", fie=1),
                               "contact_phone": dict(fetch="contact_person.phone", fie=1),
                               "appointment_required": dict(fetch="location.tms_appointment_required", fie=1),
                               "stop_type": dict(default="Pickup")}

# --------------------------------------------------------------------------------------------
# T-004 Transport Job
# --------------------------------------------------------------------------------------------
C["Transport Job"] = dict(kind="transaction", prefix="TJOB-.YYYY.-.#####", submittable=1, write="planner",
                          date="job_date", list=["customer", "route", "job_date", "operational_status", "billing_status"],
                          std=["operational_status", "billing_status", "company", "job_purpose", "pod_status"],
                          prev=["customer", "route", "operational_status", "planned_delivery"],
                          search=["customer", "transport_request", "logistics_job", "container_number"],
                          status="operational_status", title="customer")
L["Transport Job"] = [
    tab("Details"),
    sec(None, ["naming_series", "job_date", "transport_request", "job_purpose"], ["logistics_job", "parent_transport_job"]),
    sec("Parties", ["customer", "billing_party", "service_profile"], ["company", "branch", "segment", "transport_mode"]),
    sec("Movement", ["route", "origin", "planned_pickup", "vehicle_type"],
        ["destination", "planned_delivery", "number_of_vehicles", "transporter"]),
    sec("Cargo", ["cargo_weight", "cargo_volume", "number_of_packages"], ["chargeable_weight", "dangerous_goods_classification", "temperature_class"]),
    sec("Container", ["container_type", "container_number"], ["seal_number"], collapsible=1,
        cdep="eval:doc.container_type || doc.container_number || doc.seal_number"),
    sec("Delivery", ["pod_required"]),
    sec("Notes", ["notes"]),
    tab("Commercial"),
    sec("Sell", ["customer_rate_contract", "customer_rate_line_id", "sell_currency"],
        ["estimated_sell_amount", "charge_entry"]),
    sec("Buy", ["transporter_rate_contract", "transporter_rate_line_id", "buy_currency"], ["estimated_buy_amount"]),
    sec("Margin", ["estimated_margin"], ["estimated_margin_percentage"]),
    sec("Rate Lock", ["commercial_lock"], ["commercial_locked_by", "commercial_locked_at"]),
    tab("Status"),
    sec("Status", ["operational_status", "trip_allocation_status", "pod_status", "document_gate_status"],
        ["billing_status", "cost_status", "open_exceptions", "actual_pickup", "actual_delivery"]),
    sec("Cancellation", ["cancellation_reason"], ["cancellation_charge_applied"], collapsible=1,
        cdep="eval:doc.cancellation_reason"),
    sec(None, ["amended_from"]),
]
O["Transport Job"] = {
    "naming_series": dict(opts="TJOB-.YYYY.-.#####"),
    "transport_request": dict(idx=1, bold=1),
    "logistics_job": dict(fetch="transport_request.logistics_job", fie=1, ro=1),
    "job_purpose": dict(default="Normal"),
    "parent_transport_job": dict(mdep="eval:doc.job_purpose && doc.job_purpose!='Normal'", dep="eval:doc.job_purpose && doc.job_purpose!='Normal'"),
    "job_date": dict(default="Today"),
    "company": dict(fetch="logistics_job.company", fie=1, ro=1),
    "branch": dict(fetch="logistics_job.branch", fie=1, ro=1),
    "customer": dict(fetch="logistics_job.customer", fie=1, ro=1, idx=1),
    "billing_party": dict(fetch="transport_request.billing_party", fie=1, ro=1),
    "segment": dict(fetch="logistics_job.segment", fie=1, ro=1),
    "service_profile": dict(fetch="transport_request.service_profile", fie=1),
    "transport_mode": dict(fetch="logistics_job.transport_mode", fie=1, ro=1),
    "route": dict(fetch="transport_request.route", fie=1),
    "vehicle_type": dict(fetch="transport_request.required_vehicle_type", fie=1),
    "number_of_vehicles": dict(fetch="transport_request.number_of_vehicles", fie=1),
    "container_type": dict(fetch="transport_request.container_type", fie=1),
    "container_number": dict(fetch="transport_request.container_number", fie=1),
    "dangerous_goods_classification": dict(fetch="transport_request.dangerous_goods_classification", fie=1, ro=1),
    "temperature_class": dict(fetch="transport_request.temperature_class", fie=1, ro=1),
    "pod_required": dict(fetch="transport_request.pod_required", fie=1, ro=1),
    "chargeable_weight": dict(),
    "seal_number": dict(aos=1), "transporter": dict(aos=1), "notes": dict(aos=1),
    "commercial_lock": dict(aos=1),
    "operational_status": dict(default="Open", ro=1),
    "trip_allocation_status": dict(default="Unallocated"),
    "pod_status": dict(default="Not Required"),
    "document_gate_status": dict(default="Not Checked"),
    "billing_status": dict(default="Not Billable"),
    "cost_status": dict(default="Not Accrued"),
    "cancellation_reason": dict(mdep="eval:doc.operational_status=='Cancelled'", ro=0, rdep="eval:doc.docstatus==1 && doc.operational_status!='Cancelled'", aos=1),
    "customer_rate_contract": dict(), "customer_rate_line_id": dict(),
    "sell_currency": dict(fetch="company.default_currency", fie=1),
    "buy_currency": dict(fetch="company.default_currency", fie=1),
}

# --------------------------------------------------------------------------------------------
# T-005 Transport Trip + Allocation + Stop + Expense
# --------------------------------------------------------------------------------------------
C["Transport Trip"] = dict(kind="transaction", prefix="TTRP-.YYYY.-.#####", submittable=1, write="dispatcher",
                           date="trip_date", list=["trip_date", "vehicle", "driver", "route", "trip_status"],
                           std=["trip_status", "trip_type", "company", "settlement_status"],
                           prev=["vehicle", "driver", "trip_status", "planned_start"],
                           search=["vehicle", "driver", "route", "transporter"], status="trip_status", title="vehicle")
L["Transport Trip"] = [
    tab("Details"),
    sec(None, ["naming_series", "trip_date", "trip_type", "transporter"], ["company", "branch", "facility", "segment"]),
    sec("Vehicle", ["vehicle", "vehicle_type", "trailer"], ["driver", "assistant_driver"]),
    sec("Plan", ["route", "origin", "planned_start", "planned_distance"],
        ["destination", "distance_uom", "planned_end"]),
    sec("Tracking", ["telematics_tracking_enabled"], ["original_trip", "interrupted_reason"], collapsible=1,
        cdep="eval:doc.telematics_tracking_enabled || doc.original_trip"),
    sec("Jobs", ["allocations"]),
    tab("Stops"),
    sec("Stops", ["stops"]),
    tab("Costs"),
    sec("Odometer and Fuel", ["odometer_start", "odometer_end", "fuel_start_quantity", "fuel_end_quantity"],
        ["fuel_uom", "actual_start", "actual_end"]),
    sec("Expenses", ["expenses"]),
    tab("Status"),
    sec("Status", ["trip_status", "document_gate_status", "vehicle_document_status", "driver_document_status"],
        ["pod_completeness_status", "cost_allocation_status", "settlement_status", "capacity_utilisation_percent"]),
    sec("Load", ["allocated_weight", "allocated_volume", "actual_distance"], ["fuel_purchased", "fuel_consumed", "last_position_at"]),
    sec("References", ["pre_trip_checklist", "post_trip_checklist", "transporter_trip_order"],
        ["trip_settlement", "recovery_trip"]),
    sec(None, ["amended_from"]),
]
O["Transport Trip"] = {
    "naming_series": dict(opts="TTRP-.YYYY.-.#####"),
    "trip_date": dict(default="Today"),
    "company": dict(idx=1),
    "trip_type": dict(default="Own Fleet", idx=1),
    "transporter": dict(mdep="eval:doc.trip_type!='Own Fleet'", dep="eval:doc.trip_type!='Own Fleet'"),
    "vehicle": dict(bold=1, idx=1),
    "vehicle_type": dict(fetch="vehicle.tms_vehicle_type", fie=1, ro=1),
    "trailer": dict(),
    "driver": dict(fetch="vehicle.tms_default_driver", fie=1, idx=1),
    "planned_start": dict(), "planned_end": dict(),
    "actual_start": dict(aos=1), "actual_end": dict(aos=1),
    "distance_uom": dict(fetch_setting="default_distance_uom"),
    "fuel_uom": dict(fetch_setting="default_fuel_uom"),
    "telematics_tracking_enabled": dict(),
    "interrupted_reason": dict(mdep="eval:doc.trip_status=='Interrupted'", dep="eval:doc.trip_status=='Interrupted' || doc.interrupted_reason", ro=0, rdep="eval:0", aos=1),
    "original_trip": dict(),
    "trip_status": dict(default="Draft"),
    "pod_completeness_status": dict(default="Pending"),
    "cost_allocation_status": dict(default="Pending"),
    "settlement_status": dict(default="Not Required"),
    "vehicle_document_status": dict(), "driver_document_status": dict(),
    "document_gate_status": dict(default="Not Checked"),
    "allocations": dict(aos=1), "stops": dict(aos=1), "expenses": dict(aos=1),
}
C["Transport Trip Allocation"] = dict(kind="child",
                                      grid=[("transport_job", 2), ("customer", 2), ("allocated_weight", 2), ("allocated_volume", 1), ("allocation_percentage", 1), ("allocation_status", 2)])
L["Transport Trip Allocation"] = [
    sec(None, ["transport_job", "logistics_job", "customer", "container_number"], ["allocation_status", "number_of_packages", "allocated_weight", "allocated_volume"]),
    sec("Stops", ["pickup_stop_id"], ["delivery_stop_id"], collapsible=1, cdep="eval:doc.pickup_stop_id || doc.delivery_stop_id"),
    sec("Result", ["allocation_percentage", "transferred_to_trip"], ["proof_of_delivery"]),
    sec(None, ["allocation_id"]),
]
O["Transport Trip Allocation"] = {
    "allocation_id": dict(hidden=1, ro=1),
    "logistics_job": dict(fetch="transport_job.logistics_job", ro=1),
    "customer": dict(fetch="transport_job.customer", ro=1),
    "container_number": dict(fetch="transport_job.container_number", ro=1),
    "allocation_status": dict(default="Planned"),
}
C["Transport Trip Stop"] = dict(kind="child",
                                grid=[("sequence", 1), ("stop_type", 2), ("location", 2), ("planned_arrival", 2), ("actual_arrival", 2), ("stop_status", 1)])
L["Transport Trip Stop"] = [
    sec(None, ["sequence", "stop_type", "location", "transport_job"], ["stop_status", "exception_type", "failure_reason"]),
    sec("Timing", ["planned_arrival", "actual_arrival", "service_start"], ["planned_departure", "actual_departure", "service_end"]),
    sec("Appointment", ["appointment", "appointment_time"], ["arrival_source"], collapsible=1, cdep="eval:doc.appointment"),
    sec("Waiting", ["free_minutes", "waiting_minutes"], ["billable_waiting_minutes", "carrier_payable_minutes"], collapsible=1,
        cdep="eval:doc.waiting_minutes"),
    sec("Position", ["latitude", "longitude", "deviation_distance"], ["route_deviation", "issue"], collapsible=1,
        cdep="eval:doc.latitude || doc.route_deviation"),
    sec("Evidence", ["arrival_evidence"], ["departure_evidence"], collapsible=1, cdep="eval:doc.arrival_evidence || doc.departure_evidence"),
    sec("Contact", ["address", "contact_person"], collapsible=1, cdep="eval:doc.address"),
    sec(None, ["trip_stop_id"]),
]
O["Transport Trip Stop"] = {
    "trip_stop_id": dict(hidden=1, ro=1), "stop_type": dict(default="Pickup"),
    "stop_status": dict(default="Planned"),
    "address": dict(fetch="location.address", fie=1), "contact_person": dict(fetch="location.tms_contact", fie=1),
    "appointment_time": dict(fetch="appointment.scheduled_arrival", ro=1),
    "free_minutes": dict(ro=1, fetch="location.tms_customer_free_minutes", fie=1),
    "exception_type": dict(mdep="eval:['Failed','Skipped','On Hold'].includes(doc.stop_status)", dep="eval:['Failed','Skipped','On Hold'].includes(doc.stop_status) || doc.exception_type"),
    "failure_reason": dict(dep="eval:['Failed','Skipped','On Hold'].includes(doc.stop_status) || doc.failure_reason"),
    "transport_job": dict(),
    "_all_aos": True,
}
C["Transport Trip Expense"] = dict(kind="child",
                                   grid=[("expense_item", 3), ("expense_date", 2), ("paid_by", 2), ("amount", 2), ("line_approval", 1)])
L["Transport Trip Expense"] = [
    sec(None, ["expense_item", "expense_date", "paid_by", "description"], ["currency", "amount", "quantity", "uom"]),
    sec("Billing", ["billable_to_customer", "transport_job"], ["receipt"]),
    sec("Party", ["party_type", "party"], ["exchange_rate"], collapsible=1, cdep="eval:doc.party || doc.party_type"),
    sec("Approval", ["line_approval", "approved_by", "company_currency_amount"], ["charge_entry", "expense_claim", "purchase_invoice"], collapsible=1, cdep="eval:doc.line_approval && doc.line_approval!='Pending'"),
    sec(None, ["trip_expense_id"]),
]
O["Transport Trip Expense"] = {
    "trip_expense_id": dict(hidden=1, ro=1), "expense_date": dict(default="Today"),
    "paid_by": dict(default="Driver Cash"), "line_approval": dict(default="Pending"),
    "receipt": dict(mdep="eval:doc.__receipt_required"),
    "billable_to_customer": dict(fetch="expense_item.tms_billable_to_customer", fie=1, ro=1),
    "transport_job": dict(mdep="eval:doc.billable_to_customer", dep="eval:doc.billable_to_customer || doc.transport_job"),
    "currency": dict(fetch="parent.currency"), "party": dict(opts="party_type"),
    "expense_claim": dict(hrms="Expense Claim"),
}

# --------------------------------------------------------------------------------------------
# T-006 Dock Appointment
# --------------------------------------------------------------------------------------------
C["Dock Appointment"] = dict(kind="transaction", prefix="DOCK-.YYYY.-.#####", write="dispatch_ops",
                             date="scheduled_arrival", list=["facility", "appointment_type", "scheduled_arrival", "vehicle", "appointment_status"],
                             std=["appointment_status", "appointment_type", "facility", "company"],
                             prev=["facility", "appointment_type", "scheduled_arrival", "appointment_status"],
                             search=["facility", "vehicle", "container_number", "gate_pass_reference"], status="appointment_status", title="facility")
L["Dock Appointment"] = [
    tab("Details"),
    sec(None, ["naming_series", "appointment_type", "facility", "dock_door"], ["company", "appointment_status", "gate_pass_reference"]),
    sec("Schedule", ["scheduled_arrival"], ["scheduled_departure"]),
    sec("Transport", ["transport_job", "trip", "trip_stop_id"], ["vehicle", "vehicle_registration_number", "driver", "driver_mobile_number"]),
    sec("Cargo", ["cargo_type"], ["container_number"]),
    sec("Source", ["dock_reference_doctype"], ["dock_reference"], collapsible=1, cdep="eval:doc.dock_reference_doctype"),
    sec("Notes", ["notes"]),
    tab("Actuals"),
    sec("Arrival", ["actual_arrival", "actual_dock_in"], ["actual_dock_out", "actual_departure"]),
    sec("Status", ["late_minutes"]),
]
O["Dock Appointment"] = {
    "naming_series": dict(opts="DOCK-.YYYY.-.#####"),
    "company": dict(idx=1),
    "facility": dict(idx=1, bold=1),
    "appointment_type": dict(default="Inbound"),
    "appointment_status": dict(default="Requested"),
    "vehicle_registration_number": dict(dep="eval:!doc.vehicle", desc="Market vehicles not in master"),
    "driver_mobile_number": dict(fetch="driver.cell_number", fie=1),
    "actual_arrival": dict(), "late_minutes": dict(),
    "dock_reference": dict(opts="dock_reference_doctype"),
}

# --------------------------------------------------------------------------------------------
# T-007 Proof of Delivery + POD Item
# --------------------------------------------------------------------------------------------
C["Proof of Delivery"] = dict(kind="transaction", prefix="POD-.YYYY.-.#####", submittable=1, write="ops",
                              date="delivery_datetime", list=["transport_job", "delivery_datetime", "received_by_name", "delivery_status", "pod_status"],
                              std=["pod_status", "delivery_status", "captured_by"],
                              prev=["transport_job", "delivery_datetime", "delivery_status", "pod_status"],
                              search=["transport_job", "logistics_job", "received_by_name"], status="pod_status", title="transport_job")
L["Proof of Delivery"] = [
    tab("Details"),
    sec(None, ["naming_series", "transport_job", "trip", "delivery_location"], ["delivery_datetime", "delivery_status", "captured_by", "trip_stop_id"]),
    sec("Recipient", ["received_by_name", "received_by_designation"], ["received_by_contact", "recipient_id_reference"]),
    sec("Evidence", ["signature", "signed_document"], ["seal_number_at_delivery", "seal_intact", "temperature_at_delivery"]),
    sec("Location", ["latitude", "longitude"], ["device_captured_at"], collapsible=1, cdep="eval:doc.latitude || doc.longitude"),
    tab("Items"),
    sec("Items", ["items"]),
    sec("Remarks", ["remarks"]),
    tab("Status"),
    sec("Status", ["pod_status", "verified_by", "verified_at"], ["geofence_match", "logistics_job"]),
    sec("Dispute", ["dispute_reason"], collapsible=1, cdep="eval:doc.dispute_reason"),
    sec(None, ["amended_from"]),
]
O["Proof of Delivery"] = {
    "naming_series": dict(opts="POD-.YYYY.-.#####"),
    "transport_job": dict(idx=1, bold=1),
    "logistics_job": dict(fetch="transport_job.logistics_job", fie=1, ro=1),
    "trip": dict(),
    "delivery_datetime": dict(default="Now"),
    "received_by_name": dict(mdep="eval:!['Refused','Failed'].includes(doc.delivery_status)"),
    "delivery_status": dict(default="Delivered in Full"),
    "signature": dict(mdep="eval:doc.__signed_pod_required"),
    "temperature_at_delivery": dict(mdep="eval:doc.__temperature_log_required"),
    "captured_by": dict(default="Driver App"),
    "pod_status": dict(default="Pending Verification", ro=1),
    "dispute_reason": dict(mdep="eval:doc.pod_status=='Disputed'", dep="eval:doc.pod_status=='Disputed' || doc.dispute_reason", ro=0, aos=1, rdep="eval:doc.docstatus==1 && doc.pod_status!='Disputed'"),
    "delivery_location": dict(),
}
C["POD Item"] = dict(kind="child",
                     grid=[("item_description", 3), ("expected_quantity", 1), ("delivered_quantity", 2), ("short_quantity", 1), ("damaged_quantity", 1), ("delivery_condition", 2)])
L["POD Item"] = [
    sec(None, ["transport_request_item_id", "item", "item_description", "uom"], ["expected_quantity", "delivered_quantity", "short_quantity", "delivery_condition"]),
    sec("Exceptions", ["damaged_quantity", "rejected_quantity"], ["exception_type"], collapsible=1, cdep="eval:doc.damaged_quantity || doc.rejected_quantity || doc.short_quantity"),
    sec(None, ["pod_line_id"]),
]
O["POD Item"] = {
    "pod_line_id": dict(hidden=1, ro=1),
    "transport_request_item_id": dict(),
    "delivery_condition": dict(default="Good"),
    "exception_type": dict(mdep="eval:doc.short_quantity>0 || doc.damaged_quantity>0 || doc.rejected_quantity>0",
                           dep="eval:doc.short_quantity>0 || doc.damaged_quantity>0 || doc.rejected_quantity>0 || doc.exception_type"),
}

# --------------------------------------------------------------------------------------------
# T-012 Vehicle Insurance Policy / T-013 Claim
# --------------------------------------------------------------------------------------------
C["Vehicle Insurance Policy"] = dict(kind="master", code="policy_number", title="policy_number", submittable=1, write="fleet",
                                     list=["policy_number", "vehicle", "insurance_company", "valid_to", "status"],
                                     std=["status", "policy_type", "vehicle"],
                                     prev=["vehicle", "insurance_company", "valid_from", "valid_to"],
                                     search=["vehicle", "insurance_company"], status="status")
L["Vehicle Insurance Policy"] = [
    tab("Details"),
    sec(None, ["policy_number", "vehicle", "insurance_company"], ["policy_type", "coverage_scope"]),
    sec("Validity", ["valid_from"], ["valid_to"]),
    sec("Cover", ["insured_amount", "liability_limit"], ["currency", "deductible_amount"]),
    sec("Premium", ["premium_amount", "purchase_invoice"], ["agency_repair", "policy_document"], collapsible=1,
        cdep="eval:doc.premium_amount || doc.purchase_invoice"),
    sec("Notes", ["notes"]),
    tab("Status"),
    sec("Status", ["status"], ["renewal_policy"]),
    sec(None, ["amended_from"]),
]
O["Vehicle Insurance Policy"] = {"policy_number": dict(bold=1), "status": dict(default="Draft", ro=1),
                                 "policy_type": dict(default="Comprehensive"), "coverage_scope": dict(default="Vehicle"),
                                 "valid_from": dict(default="Today")}
C["Vehicle Insurance Claim"] = dict(kind="master", code="claim_number", title="claim_number", write="fleet",
                                    list=["claim_number", "vehicle", "incident_datetime", "estimated_claim_amount", "status"],
                                    std=["status", "vehicle"], prev=["vehicle", "incident_datetime", "estimated_claim_amount", "status"],
                                    search=["vehicle", "insurance_policy"], status="status")
L["Vehicle Insurance Claim"] = [
    tab("Details"),
    sec(None, ["claim_number", "insurance_policy", "vehicle"], ["status", "incident_datetime", "incident_location"]),
    sec("Incident", ["trip", "transport_job"], ["issue", "police_report_number"]),
    sec("Description", ["incident_description"]),
    tab("Claim"),
    sec("Amounts", ["estimated_claim_amount", "approved_claim_amount", "settled_amount"], ["currency", "deductible_amount"]),
    sec("Settlement", ["reported_to_insurer_at", "settlement_date"], ["asset_repair", "payment_entry"]),
    sec("Documents", ["claim_document"], ["evidence"]),
    sec("Notes", ["notes"]),
]
O["Vehicle Insurance Claim"] = {"claim_number": dict(bold=1), "status": dict(default="Draft"),
                                "vehicle": dict(fetch="insurance_policy.vehicle", ro=1),
                                "incident_datetime": dict(default="Now")}

# --------------------------------------------------------------------------------------------
# T-014 Transport Cost Allocation + Detail
# --------------------------------------------------------------------------------------------
C["Transport Cost Allocation"] = dict(kind="transaction", prefix="TCA-.YYYY.-.#####", submittable=1, write="finance",
                                      date="allocation_date", list=["trip", "allocation_date", "allocation_basis", "total_trip_cost", "status"],
                                      std=["status", "allocation_basis", "company"], prev=["trip", "allocation_date", "total_trip_cost", "status"],
                                      search=["trip", "journal_entry"], status="status", title="trip")
L["Transport Cost Allocation"] = [
    tab("Details"),
    sec(None, ["naming_series", "trip", "allocation_date"], ["allocation_basis", "currency", "source_cost_center"]),
    sec("Allocation", ["details"]),
    sec("Notes", ["notes"]),
    tab("Status"),
    sec("Totals", ["total_trip_cost", "total_allocated_cost", "unallocated_cost"], ["status", "company", "journal_entry"]),
    sec(None, ["amended_from"]),
]
O["Transport Cost Allocation"] = {
    "naming_series": dict(opts="TCA-.YYYY.-.#####"),
    "trip": dict(idx=1, bold=1),
    "company": dict(fetch="trip.company", ro=1),
    "allocation_date": dict(default="Today"),
    "allocation_basis": dict(default="Chargeable Weight"),
    "currency": dict(fetch="company.default_currency", fie=1),
    "source_cost_center": dict(mdep="eval:doc.__own_fleet", dep="eval:doc.__own_fleet || doc.source_cost_center"),
    "status": dict(default="Draft", ro=1),
}
C["Transport Cost Allocation Detail"] = dict(kind="child",
                                             grid=[("transport_job", 2), ("customer", 2), ("basis_quantity", 2), ("allocation_percentage", 2), ("allocated_amount", 2)])
L["Transport Cost Allocation Detail"] = [
    sec(None, ["transport_job", "logistics_job", "customer"], ["basis_quantity", "allocation_percentage", "allocated_amount"]),
    sec("Accounting", ["segment", "cost_center"], ["charge_entry"], collapsible=1, cdep="eval:doc.charge_entry"),
    sec(None, ["allocation_line_id"]),
]
O["Transport Cost Allocation Detail"] = {
    "allocation_line_id": dict(hidden=1, ro=1),
    "logistics_job": dict(fetch="transport_job.logistics_job", ro=1),
    "customer": dict(fetch="transport_job.customer", ro=1),
    "segment": dict(fetch="transport_job.segment", ro=1),
    "cost_center": dict(fetch="segment.cost_center", ro=1),
}

# --------------------------------------------------------------------------------------------
# T-018 Transport Rate Exception
# --------------------------------------------------------------------------------------------
C["Transport Rate Exception"] = dict(kind="transaction", prefix="TRE-.YYYY.-.#####", write="pricing_req", workflow_state=1,
                                     list=["direction", "charge_item", "requested_rate", "currency", "workflow_state"],
                                     std=["direction", "workflow_state", "valid_for"],
                                     prev=["direction", "charge_item", "requested_rate", "workflow_state"],
                                     search=["customer", "transporter", "charge_item"], title="charge_item")
L["Transport Rate Exception"] = [
    tab("Details"),
    sec(None, ["naming_series", "direction", "charge_item"], ["transport_request", "transport_job"]),
    sec("Party", ["customer", "route"], ["transporter", "vehicle_type"]),
    sec("Rate", ["requested_rate", "approved_rate", "currency"], ["expected_rate_contract", "expected_rate_line_id", "expected_rate"]),
    sec("Validity", ["valid_for"], ["valid_until"]),
    sec("Reason", ["exception_reason"]),
    tab("Status"),
    sec("References", ["rate_resolution_log"]),
]
O["Transport Rate Exception"] = {
    "naming_series": dict(opts="TRE-.YYYY.-.#####"),
    "direction": dict(default="Sell"),
    "customer": dict(mdep="eval:doc.direction=='Sell'", dep="eval:doc.direction=='Sell'"),
    "transporter": dict(mdep="eval:doc.direction=='Buy'", dep="eval:doc.direction=='Buy'"),
    "valid_for": dict(default="This Job Only"),
    "valid_until": dict(mdep="eval:doc.valid_for=='Until Date'", dep="eval:doc.valid_for=='Until Date'"),
    "currency": dict(fetch="company.default_currency"),
    "expected_rate": dict(ro=1),
}

# --------------------------------------------------------------------------------------------
# T-019 Container Movement
# --------------------------------------------------------------------------------------------
C["Container Movement"] = dict(kind="transaction", prefix="TCM-.YYYY.-.#####", write="dispatch_ops",
                               date="movement_datetime", list=["container_number", "movement_type", "from_location", "to_location", "status"],
                               std=["status", "movement_type", "empty_laden", "container_status"],
                               prev=["container_number", "movement_type", "container_status", "status"],
                               search=["container_number", "booking_number", "seal_number"], status="status", title="container_number")
L["Container Movement"] = [
    tab("Details"),
    sec(None, ["naming_series", "container_number", "container_type", "empty_laden"], ["movement_type", "status", "container_status", "movement_datetime"]),
    sec("Route", ["from_location"], ["to_location"]),
    sec("Links", ["logistics_job", "transport_job", "trip"], ["vehicle", "driver", "source_doctype", "source_document"]),
    tab("Shipping"),
    sec("Booking", ["container_owner", "carrier", "booking_number"], ["vessel_name", "voyage_number", "seal_number"]),
    sec("Cargo", ["gross_weight", "dangerous_goods_classification"], ["temperature", "temperature_uom"], collapsible=1,
        cdep="eval:doc.gross_weight || doc.temperature || doc.dangerous_goods_classification"),
    sec("Free Time", ["free_time_until"], ["return_by_date"]),
    sec("Notes", ["notes"]),
]
O["Container Movement"] = {
    "naming_series": dict(opts="TCM-.YYYY.-.#####"),
    "container_number": dict(bold=1, idx=1),
    "empty_laden": dict(default="Laden"),
    "status": dict(default="Planned"),
    "movement_type": dict(default="Import Delivery"),
    "source_document": dict(opts="source_doctype"),
    "temperature_uom": dict(fetch_setting="default_temperature_uom"),
    "movement_datetime": dict(),
}

# --------------------------------------------------------------------------------------------
# T-021 Trip Settlement
# --------------------------------------------------------------------------------------------
C["Trip Settlement"] = dict(kind="transaction", prefix="TSET-.YYYY.-.#####", submittable=1, write="finance",
                            date="settlement_date", list=["trip", "settlement_date", "vehicle", "driver", "settlement_status"],
                            std=["settlement_status", "trip_type", "company"], prev=["trip", "driver", "total_trip_cost", "settlement_status"],
                            search=["trip", "vehicle", "driver"], status="settlement_status", title="trip")
L["Trip Settlement"] = [
    tab("Details"),
    sec(None, ["naming_series", "trip", "settlement_date"], ["currency", "driver_advance", "employee_advance"]),
    sec("Notes", ["notes"]),
    tab("Costs"),
    sec("Expenses", ["driver_expenses", "driver_allowance", "fuel_cost", "toll_cost"], ["detention_cost", "transporter_payable", "total_trip_cost", "unapproved_expenses"]),
    sec("Revenue", ["detention_revenue"], ["customer_revenue", "driver_balance"]),
    tab("Checks"),
    sec("Checks", ["pod_completeness_status", "document_gate_status", "checklist_status"], ["expense_approval_status", "detention_status", "cost_allocation_status", "transporter_bill_status"]),
    sec("Exceptions", ["open_exceptions"]),
    tab("Status"),
    sec("Status", ["settlement_status", "company", "trip_type", "transporter"], ["vehicle", "driver", "actual_distance", "fuel_consumed"]),
    sec("References", ["expense_claim", "journal_entry"], ["cost_allocation", "purchase_order"]),
    sec(None, ["amended_from"]),
]
O["Trip Settlement"] = {
    "naming_series": dict(opts="TSET-.YYYY.-.#####"),
    "trip": dict(idx=1, bold=1),
    "settlement_date": dict(default="Today"),
    "company": dict(fetch="trip.company", ro=1), "trip_type": dict(fetch="trip.trip_type", ro=1),
    "transporter": dict(fetch="trip.transporter", ro=1),
    "vehicle": dict(fetch="trip.vehicle", ro=1), "driver": dict(fetch="trip.driver", ro=1),
    "currency": dict(fetch="company.default_currency", fie=1),
    "pod_completeness_status": dict(default="Pending"), "document_gate_status": dict(default="Passed"),
    "checklist_status": dict(default="Pending"), "expense_approval_status": dict(default="Pending"),
    "detention_status": dict(default="None"), "cost_allocation_status": dict(default="Pending"),
    "transporter_bill_status": dict(default="Not Applicable"), "settlement_status": dict(default="Draft"),
    "employee_advance": dict(hrms="Employee Advance", dep="eval:doc.employee_advance || doc.driver_advance"),
    "expense_claim": dict(hrms="Expense Claim"),
    "driver_advance": dict(),
}
