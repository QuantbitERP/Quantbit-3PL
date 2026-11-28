# TMS layout plan

## DocTypes

| DocType | Tab | Section | Col 1 | Col 2 |
|---|---|---|---|---|
| Transport Settings | Defaults | (identity) | default_service_type, default_transport_mode | default_transport_facility |
| Transport Settings | Defaults | Units | default_distance_uom, default_weight_uom, default_volume_uom | default_fuel_uom, default_temperature_uom |
| Transport Settings | Defaults | Item Groups | charge_item_group | expense_item_group |
| Transport Settings | Defaults | Policy | credit_check_on_request, bill_on | billing_quantity_on_shortage |
| Transport Settings | Rules | Requests | require_transport_request_approval, allow_job_without_transport_request, duplicate_check_window_hours | auto_resolve_customer_rate, auto_resolve_transporter_rate, rate_exception_requires_approval |
| Transport Settings | Rules | Trips | allow_multi_job_trip, allow_multi_customer_trip, allow_vehicle_overbooking, capacity_tolerance_percent, require_commercial_lock_before_trip | max_driving_minutes_per_day, min_rest_minutes_between_trips, document_expiry_reminder_days, block_on_overdue_maintenance |
| Transport Settings | Rules | Delivery | pod_due_hours | cancellation_charge_after |
| Transport Settings | Commercial | Charges | auto_create_charge_entries, auto_calculate_detention, auto_calculate_fuel_surcharge, auto_create_transporter_trip_order, tender_response_hours | auto_create_cost_allocation, default_allocation_basis, internal_fleet_cost_posting_enabled, require_trip_settlement |
| Transport Settings | Commercial | Tolerances | freight_bill_tolerance_percent, freight_bill_tolerance_amount, accrue_uninvoiced_trips | expense_tolerance_percent |
| Transport Settings | Tracking | Telematics | enable_telematics, default_telematics_provider | location_update_interval_minutes, telematics_silence_alert_minutes |
| Transport Settings | Tracking | Exceptions | late_arrival_tolerance_minutes, route_deviation_tolerance_km, auto_create_route_deviation_exception | temperature_excursion_tolerance |
| Transport Route | Details | (identity) | route_code, route_name, company | active |
| Transport Route | Details | Lane | origin, origin_zone | destination, destination_zone |
| Transport Route | Details | Planning | distance, transit_hours, transport_mode | distance_uom, default_service_profile, default_segment |
| Transport Route | Details | Rules | cross_border, customs_clearance_required, toll_route | hazardous_allowed, temperature_controlled_allowed |
| Transport Route | Details | Management ▾ | route_manager | legacy_route_code |
| Transport Route | Stops | Stops | stops |  |
| Transport Route | Stops | Notes | notes |  |
| Transport Route Stop | - | (identity) | sequence, location, stop_type | distance_from_previous, transit_hours_from_previous, cumulative_distance |
| Transport Route Stop | - | Customs ▾ | clearance_type, clearing_agent | mandatory_stop, planned_stop_minutes |
| Transport Route Stop | - | (identity) | stop_id |  |
| Transport Vehicle Type | - | (identity) | vehicle_type_code, vehicle_type_name | active |
| Transport Vehicle Type | - | Classification | vehicle_category, body_type | temperature_controlled, container_transport, hazardous_allowed, crane_equipped |
| Transport Vehicle Type | - | Capacity | maximum_weight, weight_uom, maximum_volume, volume_uom | maximum_packages, maximum_pallets, max_containers_teu, number_of_axles |
| Transport Vehicle Type | - | Dimensions ▾ | length, width, height | dimension_uom |
| Transport Vehicle Type | - | Costing | standard_cost_per_km |  |
| Transport Vehicle Type | - | Notes | notes |  |
| Transport Service Profile | Details | (identity) | service_profile_code, service_profile_name | active |
| Transport Service Profile | Details | Service | logistics_service_type, service_mode | transport_mode, movement_type |
| Transport Service Profile | Details | Defaults | default_route, default_vehicle_type, default_segment | default_rate_basis, dimension_calculation_profile, temperature_class |
| Transport Service Profile | Details | Options | dedicated_vehicle, consolidated_transport, container_transport, round_trip | hazardous_allowed, pod_required, dock_appointment_required, trip_settlement_required |
| Transport Service Profile | Controls | Gates and Templates | default_document_gate, default_milestone_template | pre_trip_checklist_template |
| Transport Service Profile | Controls | Notes | notes |  |
| Transport Rate Contract | Details | (identity) | naming_series, contract_name, contract | currency, priority |
| Transport Rate Contract | Details | Scope | service_profile, route, rate_type | segment, transport_mode, origin_zone, destination_zone |
| Transport Rate Contract | Details | Validity | valid_from | valid_to |
| Transport Rate Contract | Details | Commercial | billing_party, minimum_invoice_amount | payment_terms_template |
| Transport Rate Contract | Rates | Rate Lines | rate_lines |  |
| Transport Rate Contract | Rates | Notes | notes |  |
| Transport Rate Contract | Status | Status | status, rate_direction | company, party_type, party |
| Transport Rate Contract | Status | (identity) | amended_from |  |
| Transport Rate Line | - | (identity) | charge_item, rate_basis, rate, uom | vehicle_type, container_type, temperature_class, active |
| Transport Rate Line | - | Lane | origin, destination | origin_zone, destination_zone |
| Transport Rate Line | - | Pricing | rate_type, charge_period, minimum_amount, maximum_amount | lump_sum, round_trip_rate, empty_return_rate |
| Transport Rate Line | - | Slabs ▾ | weight_from, weight_to, volume_from, volume_to | distance_from, distance_to, quantity_from, quantity_to |
| Transport Rate Line | - | Surcharges ▾ | detention_rule | fuel_surcharge_rule |
| Transport Rate Line | - | Buy Terms ▾ | carrier_free_minutes, loading_free_minutes, unloading_free_minutes | driver_allowance_included, tolls_included, fuel_included, tax_included |
| Transport Rate Line | - | (identity) | rate_line_id |  |
| Transport Allowed Vehicle Type | - | (identity) | vehicle_type |  |
| Transport Compliance Document | - | (identity) | document_type, document_number, issuing_authority | issue_date, expiry_date, attachment |
| Transport Compliance Document | - | Status | status, verified_by | verified_at |
| Transport Compliance Document | - | (identity) | line_id |  |
| Vehicle Compartment | - | (identity) | compartment_number, compartment_type, capacity_volume | temperature_class, minimum_temperature, maximum_temperature |
| Vehicle Compartment | - | (identity) | compartment_id |  |
| Maintenance Rule | - | (identity) | rule_code, rule_name | active |
| Maintenance Rule | - | Applies To | vehicle_type, maintenance_type | applies_to_ownership, service_item |
| Maintenance Rule | - | Intervals | odometer_interval, day_interval, engine_hour_interval | warning_before_distance, warning_before_days |
| Maintenance Rule | - | Rules | blocking_when_overdue | create_asset_maintenance |
| Maintenance Rule | - | Workshop ▾ | preferred_supplier, estimated_cost | currency |
| Maintenance Rule | - | Notes | notes |  |
| Driver Allowance Rule | Details | (identity) | rule_code, rule_name, company | active |
| Driver Allowance Rule | Details | Allowance | allowance_type, rate_basis, expense_item | amount, currency, salary_component |
| Driver Allowance Rule | Details | Validity | effective_from | effective_to |
| Driver Allowance Rule | Scope | Lane | route, segment, service_profile | origin_zone, destination_zone, vehicle_type |
| Driver Allowance Rule | Scope | Applicability | driver_type, trip_type, overnight_required | minimum_hours, minimum_distance |
| Telematics Provider | - | (identity) | provider_code, provider_name | active |
| Telematics Provider | - | Connection | integration_endpoint, polling_interval_minutes | vehicle_identifier_field, driver_identifier_field |
| Telematics Provider | - | Capabilities | location_update_supported, odometer_supported, fuel_supported | temperature_supported, geofence_supported |
| Telematics Provider | - | Notes | notes |  |
| Detention Rule | Details | (identity) | rule_code, rule_name, rule_type | active |
| Detention Rule | Details | Party | customer | transporter |
| Detention Rule | Details | Clock | clock_start, free_minutes, calculation_period_minutes | clock_end, rounding_method, exclude_if_vehicle_late |
| Detention Rule | Details | Charge | charge_item, rate_per_period, minimum_amount | currency, maximum_amount |
| Detention Rule | Details | Validity | effective_from | effective_to |
| Detention Rule | Scope | Where | segment, route, location | vehicle_type, stop_type |
| Detention Rule | Scope | Control | approval_required | evidence_required |
| Detention Rule | Scope | Basis ▾ | rate_basis | charge_period |
| Fuel Surcharge Rule | Details | (identity) | rule_code, rule_name | active |
| Fuel Surcharge Rule | Details | Fuel Index | fuel_type, fuel_index_item, fuel_index_price_list | base_fuel_price, currency, index_source |
| Fuel Surcharge Rule | Details | Method | calculation_method, price_step, fixed_percentage | percentage_per_price_change, minimum_percentage, maximum_percentage |
| Fuel Surcharge Rule | Details | Charge | charge_item | rate_basis |
| Fuel Surcharge Rule | Details | Validity | effective_from | effective_to |
| Fuel Surcharge Rule | Scope | Party | customer, segment | transporter, route, service_profile |
| Fuel Surcharge Rule | Scope | Notes | notes |  |
| Transport Request | Details | (identity) | naming_series, request_date, customer, service_profile | request_stage, company, logistics_job, route |
| Transport Request | Details | References | customer_reference, customer_purchase_order, external_reference | requesting_module, source_doctype, source_document, source_line_key |
| Transport Request | Details | Schedule | requested_pickup_from, requested_delivery_from, priority | requested_pickup_to, requested_delivery_to |
| Transport Request | Details | Vehicle | required_vehicle_type, number_of_vehicles | transporter_preference |
| Transport Request | Details | Accounting ▾ | segment, branch | billing_party, transport_mode |
| Transport Request | Cargo | Classification | cargo_class, commodity_group, temperature_class | dangerous_goods_classification, un_number, high_value_cargo, declared_value |
| Transport Request | Cargo | Container ▾ | container_type, number_of_containers | container_number |
| Transport Request | Cargo | Items | items |  |
| Transport Request | Cargo | Totals | total_packages, total_gross_weight, total_volume | total_pallets, chargeable_weight |
| Transport Request | Stops | Stops | stops |  |
| Transport Request | Stops | Delivery Terms | appointment_required, pod_required | transit_permit_number, transit_permit_valid_to |
| Transport Request | Stops | Instructions | special_instructions |  |
| Transport Request | Status | Status | operational_status, billing_status | transport_jobs_created, cancellation_reason |
| Transport Request | Status | (identity) | amended_from |  |
| Transport Request Item | - | (identity) | item, item_description, package_uom, number_of_packages | quantity, uom, pallet_quantity |
| Transport Request Item | - | Weight and Volume | gross_weight, net_weight | volume |
| Transport Request Item | - | Handling ▾ | dangerous_goods_classification, customer_line_reference | pickup_stop_id, delivery_stop_id |
| Transport Request Item | - | (identity) | request_line_id |  |
| Transport Request Stop | - | (identity) | sequence, stop_type, location | requested_from, requested_to, reference_number |
| Transport Request Stop | - | Handling | loading_required, unloading_required | appointment_required |
| Transport Request Stop | - | Contact ▾ | address, contact_person | contact_phone |
| Transport Request Stop | - | (identity) | stop_id |  |
| Transport Job | Details | (identity) | naming_series, job_date, transport_request, job_purpose | logistics_job, parent_transport_job |
| Transport Job | Details | Parties | customer, billing_party, service_profile | company, branch, segment, transport_mode |
| Transport Job | Details | Movement | route, origin, planned_pickup, vehicle_type | destination, planned_delivery, number_of_vehicles, transporter |
| Transport Job | Details | Cargo | cargo_weight, cargo_volume, number_of_packages | chargeable_weight, dangerous_goods_classification, temperature_class |
| Transport Job | Details | Container ▾ | container_type, container_number | seal_number |
| Transport Job | Details | Delivery | pod_required |  |
| Transport Job | Details | Notes | notes |  |
| Transport Job | Commercial | Sell | customer_rate_contract, customer_rate_line_id, sell_currency | estimated_sell_amount, charge_entry |
| Transport Job | Commercial | Buy | transporter_rate_contract, transporter_rate_line_id, buy_currency | estimated_buy_amount |
| Transport Job | Commercial | Margin | estimated_margin | estimated_margin_percentage |
| Transport Job | Commercial | Rate Lock | commercial_lock | commercial_locked_by, commercial_locked_at |
| Transport Job | Status | Status | operational_status, trip_allocation_status, pod_status, document_gate_status | billing_status, cost_status, open_exceptions, actual_pickup, actual_delivery |
| Transport Job | Status | Cancellation ▾ | cancellation_reason | cancellation_charge_applied |
| Transport Job | Status | (identity) | amended_from |  |
| Transport Trip | Details | (identity) | naming_series, trip_date, trip_type, transporter | company, branch, facility, segment |
| Transport Trip | Details | Vehicle | vehicle, vehicle_type, trailer | driver, assistant_driver |
| Transport Trip | Details | Plan | route, origin, planned_start, planned_distance | destination, distance_uom, planned_end |
| Transport Trip | Details | Tracking ▾ | telematics_tracking_enabled | original_trip, interrupted_reason |
| Transport Trip | Details | Jobs | allocations |  |
| Transport Trip | Stops | Stops | stops |  |
| Transport Trip | Costs | Odometer and Fuel | odometer_start, odometer_end, fuel_start_quantity, fuel_end_quantity | fuel_uom, actual_start, actual_end |
| Transport Trip | Costs | Expenses | expenses |  |
| Transport Trip | Status | Status | trip_status, document_gate_status, vehicle_document_status, driver_document_status | pod_completeness_status, cost_allocation_status, settlement_status, capacity_utilisation_percent |
| Transport Trip | Status | Load | allocated_weight, allocated_volume, actual_distance | fuel_purchased, fuel_consumed, last_position_at |
| Transport Trip | Status | References | pre_trip_checklist, post_trip_checklist, transporter_trip_order | trip_settlement, recovery_trip |
| Transport Trip | Status | (identity) | amended_from |  |
| Transport Trip Allocation | - | (identity) | transport_job, logistics_job, customer, container_number | allocation_status, number_of_packages, allocated_weight, allocated_volume |
| Transport Trip Allocation | - | Stops ▾ | pickup_stop_id | delivery_stop_id |
| Transport Trip Allocation | - | Result | allocation_percentage, transferred_to_trip | proof_of_delivery |
| Transport Trip Allocation | - | (identity) | allocation_id |  |
| Transport Trip Stop | - | (identity) | sequence, stop_type, location, transport_job | stop_status, exception_type, failure_reason |
| Transport Trip Stop | - | Timing | planned_arrival, actual_arrival, service_start | planned_departure, actual_departure, service_end |
| Transport Trip Stop | - | Appointment ▾ | appointment, appointment_time | arrival_source |
| Transport Trip Stop | - | Waiting ▾ | free_minutes, waiting_minutes | billable_waiting_minutes, carrier_payable_minutes |
| Transport Trip Stop | - | Position ▾ | latitude, longitude, deviation_distance | route_deviation, issue |
| Transport Trip Stop | - | Evidence ▾ | arrival_evidence | departure_evidence |
| Transport Trip Stop | - | Contact ▾ | address, contact_person |  |
| Transport Trip Stop | - | (identity) | trip_stop_id |  |
| Transport Trip Expense | - | (identity) | expense_item, expense_date, paid_by, description | currency, amount, quantity, uom |
| Transport Trip Expense | - | Billing | billable_to_customer, transport_job | receipt |
| Transport Trip Expense | - | Party ▾ | party_type, party | exchange_rate |
| Transport Trip Expense | - | Approval ▾ | line_approval, approved_by, company_currency_amount | charge_entry, expense_claim, purchase_invoice |
| Transport Trip Expense | - | (identity) | trip_expense_id |  |
| Dock Appointment | Details | (identity) | naming_series, appointment_type, facility, dock_door | company, appointment_status, gate_pass_reference |
| Dock Appointment | Details | Schedule | scheduled_arrival | scheduled_departure |
| Dock Appointment | Details | Transport | transport_job, trip, trip_stop_id | vehicle, vehicle_registration_number, driver, driver_mobile_number |
| Dock Appointment | Details | Cargo | cargo_type | container_number |
| Dock Appointment | Details | Source ▾ | dock_reference_doctype | dock_reference |
| Dock Appointment | Details | Notes | notes |  |
| Dock Appointment | Actuals | Arrival | actual_arrival, actual_dock_in | actual_dock_out, actual_departure |
| Dock Appointment | Actuals | Status | late_minutes |  |
| Proof of Delivery | Details | (identity) | naming_series, transport_job, trip, delivery_location | delivery_datetime, delivery_status, captured_by, trip_stop_id |
| Proof of Delivery | Details | Recipient | received_by_name, received_by_designation | received_by_contact, recipient_id_reference |
| Proof of Delivery | Details | Evidence | signature, signed_document | seal_number_at_delivery, seal_intact, temperature_at_delivery |
| Proof of Delivery | Details | Location ▾ | latitude, longitude | device_captured_at |
| Proof of Delivery | Items | Items | items |  |
| Proof of Delivery | Items | Remarks | remarks |  |
| Proof of Delivery | Status | Status | pod_status, verified_by, verified_at | geofence_match, logistics_job |
| Proof of Delivery | Status | Dispute ▾ | dispute_reason |  |
| Proof of Delivery | Status | (identity) | amended_from |  |
| POD Item | - | (identity) | transport_request_item_id, item, item_description, uom | expected_quantity, delivered_quantity, short_quantity, delivery_condition |
| POD Item | - | Exceptions ▾ | damaged_quantity, rejected_quantity | exception_type |
| POD Item | - | (identity) | pod_line_id |  |
| Vehicle Insurance Policy | Details | (identity) | policy_number, vehicle, insurance_company | policy_type, coverage_scope |
| Vehicle Insurance Policy | Details | Validity | valid_from | valid_to |
| Vehicle Insurance Policy | Details | Cover | insured_amount, liability_limit | currency, deductible_amount |
| Vehicle Insurance Policy | Details | Premium ▾ | premium_amount, purchase_invoice | agency_repair, policy_document |
| Vehicle Insurance Policy | Details | Notes | notes |  |
| Vehicle Insurance Policy | Status | Status | status | renewal_policy |
| Vehicle Insurance Policy | Status | (identity) | amended_from |  |
| Vehicle Insurance Claim | Details | (identity) | claim_number, insurance_policy, vehicle | status, incident_datetime, incident_location |
| Vehicle Insurance Claim | Details | Incident | trip, transport_job | issue, police_report_number |
| Vehicle Insurance Claim | Details | Description | incident_description |  |
| Vehicle Insurance Claim | Claim | Amounts | estimated_claim_amount, approved_claim_amount, settled_amount | currency, deductible_amount |
| Vehicle Insurance Claim | Claim | Settlement | reported_to_insurer_at, settlement_date | asset_repair, payment_entry |
| Vehicle Insurance Claim | Claim | Documents | claim_document | evidence |
| Vehicle Insurance Claim | Claim | Notes | notes |  |
| Transport Cost Allocation | Details | (identity) | naming_series, trip, allocation_date | allocation_basis, currency, source_cost_center |
| Transport Cost Allocation | Details | Allocation | details |  |
| Transport Cost Allocation | Details | Notes | notes |  |
| Transport Cost Allocation | Status | Totals | total_trip_cost, total_allocated_cost, unallocated_cost | status, company, journal_entry |
| Transport Cost Allocation | Status | (identity) | amended_from |  |
| Transport Cost Allocation Detail | - | (identity) | transport_job, logistics_job, customer | basis_quantity, allocation_percentage, allocated_amount |
| Transport Cost Allocation Detail | - | Accounting ▾ | segment, cost_center | charge_entry |
| Transport Cost Allocation Detail | - | (identity) | allocation_line_id |  |
| Transport Rate Exception | Details | (identity) | naming_series, direction, charge_item | transport_request, transport_job |
| Transport Rate Exception | Details | Party | customer, route | transporter, vehicle_type |
| Transport Rate Exception | Details | Rate | requested_rate, approved_rate, currency | expected_rate_contract, expected_rate_line_id, expected_rate |
| Transport Rate Exception | Details | Validity | valid_for | valid_until |
| Transport Rate Exception | Details | Reason | exception_reason |  |
| Transport Rate Exception | Status | References | rate_resolution_log |  |
| Container Movement | Details | (identity) | naming_series, container_number, container_type, empty_laden | movement_type, status, container_status, movement_datetime |
| Container Movement | Details | Route | from_location | to_location |
| Container Movement | Details | Links | logistics_job, transport_job, trip | vehicle, driver, source_doctype, source_document |
| Container Movement | Shipping | Booking | container_owner, carrier, booking_number | vessel_name, voyage_number, seal_number |
| Container Movement | Shipping | Cargo ▾ | gross_weight, dangerous_goods_classification | temperature, temperature_uom |
| Container Movement | Shipping | Free Time | free_time_until | return_by_date |
| Container Movement | Shipping | Notes | notes |  |
| Trip Settlement | Details | (identity) | naming_series, trip, settlement_date | currency, driver_advance, employee_advance |
| Trip Settlement | Details | Notes | notes |  |
| Trip Settlement | Costs | Expenses | driver_expenses, driver_allowance, fuel_cost, toll_cost | detention_cost, transporter_payable, total_trip_cost, unapproved_expenses |
| Trip Settlement | Costs | Revenue | detention_revenue | customer_revenue, driver_balance |
| Trip Settlement | Checks | Checks | pod_completeness_status, document_gate_status, checklist_status | expense_approval_status, detention_status, cost_allocation_status, transporter_bill_status |
| Trip Settlement | Checks | Exceptions | open_exceptions |  |
| Trip Settlement | Status | Status | settlement_status, company, trip_type, transporter | vehicle, driver, actual_distance, fuel_consumed |
| Trip Settlement | Status | References | expense_claim, journal_entry | cost_allocation, purchase_order |
| Trip Settlement | Status | (identity) | amended_from |  |

## Custom-field groups

| Target | Mode | Section | Col 1 | Col 2 |
|---|---|---|---|---|
| Customer | tab | Billing | tms_billing_party, tms_default_billing_profile | tms_default_detention_rule, tms_default_fuel_surcharge_rule |
| Customer | tab | Defaults | tms_default_service_profile, tms_default_route, tms_preferred_vehicle_type, tms_preferred_transporter | tms_default_pickup_location, tms_default_delivery_location |
| Customer | tab | Proof of Delivery | tms_pod_required, tms_signed_pod_required, tms_pod_photo_required, tms_temperature_log_required | tms_customer_reference_required, tms_purchase_order_required, tms_pod_due_hours, tms_billing_quantity_on_shortage |
| Customer | tab | Trip Sharing | tms_allow_consolidated_trip | tms_allow_multi_customer_trip |
| Logistics Location Group | section | Transport | tms_is_route_zone, tms_country | tms_planning_manager, tms_default_facility |
| Item | section | Transport Expense | tms_expense_category, tms_payable_to, tms_rebill_item, tms_expense_claim_type | tms_receipt_required, tms_approval_required, tms_reimbursable, tms_billable_to_customer |
| Vehicle | tab | Classification | tms_vehicle_type, tms_ownership, tms_transporter, tms_asset | tms_active, tms_company, tms_branch, tms_default_driver |
| Vehicle | tab | Specification | tms_manufacturing_year, tms_engine_number, tms_number_of_axles, tms_fuel_tank_capacity | tms_maximum_weight, tms_maximum_volume, tms_crane_capacity |
| Vehicle | tab | Equipment | tms_temperature_controlled, tms_container_transport, tms_hazardous_allowed |  |
| Vehicle | tab | Telematics | tms_telematics_provider | tms_telematics_vehicle_id |
| Vehicle | tab | Compliance Documents | tms_documents |  |
| Vehicle | tab | Compartments | tms_compartments |  |
| Vehicle | tab | Status | tms_current_status, tms_current_location, tms_next_service_date | tms_last_position_at, tms_last_position_lat, tms_last_position_lng, tms_next_service_odometer |
| Driver | tab | Identity | tms_driver_type, tms_company, tms_branch | tms_email, tms_portal_user, tms_legacy_driver_code |
| Driver | tab | Licence and Certification | tms_licence_country, tms_hazardous_certified | tms_hazardous_certificate_expiry |
| Driver | tab | Shift | tms_shift_start_time, tms_default_vehicle | tms_shift_end_time |
| Driver | tab | Compliance Documents | tms_documents |  |
| Driver | tab | Status | tms_current_status |  |
| Logistics Document Type | section | Transport | tms_applicable_vehicle_type |  |
| Logistics Checklist Template | section | Transport | tms_vehicle_type, tms_inspection_type | tms_effective_from, tms_effective_to |
| Logistics Location | tab | Site Access | tms_contact, tms_working_days, tms_special_instructions | tms_access_time_from, tms_access_time_to |
| Logistics Location | tab | Appointments | tms_appointment_required, tms_advance_appointment_hours | tms_customer_free_minutes, tms_detention_rule |
| Logistics Location | tab | Vehicle Limits | tms_max_vehicle_length, tms_max_vehicle_height, tms_max_vehicle_weight | tms_allowed_vehicle_types |
| Logistics Location | tab | Facilities | tms_loading_facility_available, tms_unloading_facility_available | tms_geofence_radius_m |
| Data Import | section | Transport | tms_source_system | tms_import_type |
| Issue | tab | Exception | tms_exception_type, tms_occurred_at, tms_location | tms_billing_impact, tms_liable_party, tms_claim_amount |
| Issue | tab | Links | tms_logistics_job, tms_transport_job | tms_trip, tms_trip_stop_id, tms_proof_of_delivery |
| Issue | tab | Impact | tms_affected_quantity, tms_estimated_delay_minutes | tms_customer_notified, tms_customer_notified_at |
| Issue | tab | Customer Impact | tms_customer_impact |  |
| Issue | tab | References | tms_status_event |  |
| Logistics Checklist | section | Vehicle Inspection | tms_vehicle, tms_driver, tms_odometer_reading | tms_overall_result, tms_dispatch_blocked, tms_asset_repair |
| Asset Repair | section | Transport | tms_vehicle, tms_service_type, tms_priority, tms_odometer | tms_workshop, tms_planned_service_date, tms_maintenance_rule, tms_source_checklist, tms_vehicle_out_of_service, tms_insurance_claim |
| Purchase Order | section | Trip Order | tms_trip, tms_transport_rate_contract, tms_tender_status, tms_tender_deadline | tms_accepted_at, tms_transporter_reference, tms_vehicle, tms_driver, tms_rejection_reason |
| Purchase Invoice | section | Freight Bill | tms_is_freight_bill, tms_claimed_amount | tms_match_status, tms_variance_amount |
