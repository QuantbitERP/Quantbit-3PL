# Transport Management System (TMS)

Module **Transport Management System(TMS)** of the `quantbit_3pl` app. Road transport on top of ERPNext and the
shared `logistics_core` module (same app). Source of truth for fields: `ILS_TMS_Transport_Management_System_DocTypes_v0.2.html`
(spec v0.2). This file records what has been built, how it is wired, what was verified, and what is still open.
Update it whenever TMS changes.

Last updated: 2026-11-27 · Site: `ils.erpdata.in` · Frappe 16.56 / ERPNext 16.55 · HRMS **not** installed.

---

## 1. Where things live

| What | Path |
|---|---|
| DocTypes (33) | `transport_management_system(tms)/doctype/<name>/` (`.json`, `.py`, `.js`) |
| Script Report | `transport_management_system(tms)/report/trip_profitability/` |
| Exported customizations (17 files) | `transport_management_system(tms)/custom/<doctype>.json` (module-filtered, `sync_on_migrate`) |
| Hook code, rules, tasks | `quantbit_3pl/ils_tms/` (plain package, because the module folder name has parentheses and cannot be imported with `import`) |
| Fixtures | `quantbit_3pl/fixtures/*.json` (declared in `hooks.py`) |
| Shared JS | `quantbit_3pl/public/js/tms.js`, `tms_vehicle.js`, `tms_driver.js`, `tms_issue.js`, `tms_item.js`, `tms_purchase_order.js`, `tms_purchase_invoice.js` |
| Generator (not shipped in the package) | `apps/quantbit_3pl/tools/tms/` (`parse_spec.py`, `plan.py`, `plan_cf.py`, `gen.py`, `gen_js.py`, `gen_perms.py`) |
| Layout plan, permission matrix | `apps/quantbit_3pl/docs/layout_plan.md`, `docs/permissions.md` |

`ils_tms/` layout: `base.py` (controller base) · `constants.py` · `settings.py` · `compat.py` · `common.py` · `gates.py` · `rates.py` ·
`charges.py` · `permissions.py` · `tasks.py` · `uninstall.py` · `custom_fields_data.py` (generated) · `events/` · `exceptions/` · `patches/` · `api/` · `tests/`.

### How the DocTypes were produced
DocType JSON is **generated**: `parse_spec.py` reads the spec tables into `spec.json`; `plan.py` holds the layout and per-field
overrides; `gen.py` validates (every spec field placed exactly once, max 4 one-word tabs, grids sum to 10 and max 6 columns,
no stray unlabeled sections) and writes the files. Re-run `python3 tools/tms/gen.py && python3 tools/tms/gen_js.py` after
changing the plan, then `bench migrate`. Existing controller `.py` files are never overwritten.

---

## 2. DocTypes built (21 + 12 child tables)

**Masters (10):** Transport Settings (Single) · Transport Route · Transport Vehicle Type · Transport Service Profile ·
Transport Rate Contract · Maintenance Rule · Driver Allowance Rule · Telematics Provider · Detention Rule · Fuel Surcharge Rule.

**Transactions (11):** Transport Request · Transport Job · Transport Trip · Dock Appointment · Proof of Delivery ·
Vehicle Insurance Policy · Vehicle Insurance Claim · Transport Cost Allocation · Transport Rate Exception · Container Movement · Trip Settlement.

**Child tables (12):** Transport Route Stop · Transport Rate Line · Transport Compliance Document · Vehicle Compartment ·
Transport Allowed Vehicle Type · Transport Request Item · Transport Request Stop · Transport Trip Allocation · Transport Trip Stop ·
Transport Trip Expense · POD Item · Transport Cost Allocation Detail.

**Submittable:** Rate Contract, Request, Job, Trip (submit = dispatch), Proof of Delivery (submit = verified), Cost Allocation,
Trip Settlement, and Vehicle Insurance Policy (spec A23 uses `on_submit`). All have `amended_from` and `track_changes`; status fields are read-only and set by code.

**Not built (REUSE/MERGED in the spec):** M-002, M-004, M-007, M-009, M-010, M-011, M-012, M-013, M-017, T-001, T-002, T-008,
T-009, T-010, T-011, T-015, T-016, T-017, T-020. Their extra fields are `tms_` custom fields (section 3).

### Form conventions applied
First section unlabeled (identity); named sections; two columns (never four); advanced groups collapsible with
`collapsible_depends_on`; read-only fields grouped in a Status/References section or tab; child grids ≤ 6 columns with widths summing to 10;
hidden read-only UUID fields (`stop_id`, `line_id`, `rate_line_id`, …) filled automatically and immutable; `depends_on` /
`mandatory_depends_on` for direction-specific and ownership-specific fields; masters `autoname = field:<code>`; transactions use a
naming series; `title_field`, `search_fields`, `sort_*`, `in_list_view` (3–5), `in_standard_filter`, `in_preview`, `quick_entry`
(masters with ≤ 6 mandatory fields, never on submittables). JS per doctype sets `set_query` filters (active records, non-group segment,
undisabled/not-on-hold Customer and Supplier, charge/expense Item Groups from Transport Settings, Available vehicles/drivers on a trip,
location type by stop type when core supports it).

---

## 3. Integration with Frappe / ERPNext / logistics_core


<!-- CF:START -->
### Custom fields in detail (202 + extras, prefix `tms_`, module = TMS)

Created by patch `create_custom_fields` (never overwrites an existing field), exported to fixtures and `custom/<doctype>.json`. Layout for each target is one new **Transport** tab (large forms) or collapsible **Transport** section (small forms) appended after the host's last field; inside it, labeled sections with two columns. No `in_list_view` / standard-filter flags were added to host list views (the spec asks for none).

#### Customer  (Transport tab, from spec card TMS-M-002)

**Section: Billing**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_billing_party` | Link → Customer |  | Bill-to party when different from the customer |  |
| `tms_default_billing_profile` | Link → Logistics Billing Profile |  | Billing profile for transport charges |  |
| `tms_default_detention_rule` | Link → Detention Rule |  | Customer detention rule |  |
| `tms_default_fuel_surcharge_rule` | Link → Fuel Surcharge Rule |  | Customer fuel surcharge rule |  |

**Section: Defaults**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_default_service_profile` | Link → Transport Service Profile |  | Default service profile |  |
| `tms_default_route` | Link → Transport Route |  | Default route |  |
| `tms_preferred_vehicle_type` | Link → Transport Vehicle Type |  | Preferred vehicle type |  |
| `tms_preferred_transporter` | Link → Supplier |  | Preferred transporter |  |
| `tms_default_pickup_location` | Link → Logistics Location |  | Default pickup |  |
| `tms_default_delivery_location` | Link → Logistics Location |  | Default delivery |  |

**Section: Proof of Delivery**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_pod_required` | Check |  | POD required |  |
| `tms_signed_pod_required` | Check |  | Signed POD required |  |
| `tms_pod_photo_required` | Check |  | At least one POD photo attachment required |  |
| `tms_temperature_log_required` | Check |  | Temperature log required at POD |  |
| `tms_customer_reference_required` | Check |  | Customer reference mandatory on request |  |
| `tms_purchase_order_required` | Check |  | Customer PO number mandatory on request |  |
| `tms_pod_due_hours` | Int |  | Overrides Transport Settings when set |  |
| `tms_billing_quantity_on_shortage` | Select [Ordered Quantity, Delivered Quantity, Per Contract] |  | Overrides Transport Settings when set |  |

**Section: Trip Sharing**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_allow_consolidated_trip` | Check |  | Jobs may share a vehicle |  |
| `tms_allow_multi_customer_trip` | Check |  | Cargo may travel with other customers' cargo |  |

#### Logistics Location Group  (Transport section, from spec card TMS-M-004)

**Section: Transport**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_is_route_zone` | Check |  | Show this group in transport zone pickers |  |
| `tms_country` | Link → Country |  | Country |  |
| `tms_planning_manager` | Link → Employee |  | Planning manager |  |
| `tms_default_facility` | Link → Logistics Facility |  | Dispatch facility for the zone |  |

#### Item  (Transport section, from spec card TMS-M-007)

**Section: Transport Expense**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_expense_category` | Select [Fuel, Toll, Parking, Driver Allowance, Loading, Unloading, Weighbridge, Permit, Repair, Other] | When `doc.item_group=='Transport Expenses'` | Category |  |
| `tms_payable_to` | Select [Driver, Transporter, Vendor, Company Card] | When `doc.item_group=='Transport Expenses'` | Who is paid |  |
| `tms_rebill_item` | Link → Item | When `doc.tms_billable_to_customer` | Charge item for re-billing (mandatory if billable) | shown when: `doc.tms_billable_to_customer` |
| `tms_expense_claim_type` | Data |  | HRMS claim type (optional) | note: HRMS claim type (HRMS not installed) |
| `tms_receipt_required` | Check |  | Receipt attachment mandatory |  |
| `tms_approval_required` | Check |  | Line approval needed |  |
| `tms_reimbursable` | Check |  | Reimbursed to the driver |  |
| `tms_billable_to_customer` | Check |  | Re-billed to customer |  |

#### Vehicle  (Transport tab, from spec card TMS-M-010)

**Section: Classification**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_vehicle_type` | Link → Transport Vehicle Type | Yes | Vehicle type |  |
| `tms_ownership` | Select [Own, Leased, Subcontracted, Market Hire] | Yes | Ownership | default: `Own` |
| `tms_transporter` | Link → Supplier | When `['Subcontracted','Market Hire'].includes(doc.tms_ownership)` | Mandatory for Subcontracted and Market Hire | shown when: `['Subcontracted','Market Hire'].includes(doc.tms_ownership)` |
| `tms_asset` | Link → Asset | When `['Own','Leased'].includes(doc.tms_ownership)` | Mandatory for Own and Leased | shown when: `['Own','Leased'].includes(doc.tms_ownership)` |
| `tms_active` | Check | Yes | Active | default: `1` |
| `tms_company` | Link → Company | When `['Own','Leased'].includes(doc.tms_ownership)` | Mandatory for Own and Leased | fetched from: `company`; shown when: `['Own','Leased'].includes(doc.tms_ownership)` |
| `tms_branch` | Link → Branch |  | Branch |  |
| `tms_default_driver` | Link → Driver |  | Default driver |  |

**Section: Specification**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_manufacturing_year` | Int |  | Year |  |
| `tms_engine_number` | Data |  | Engine number |  |
| `tms_number_of_axles` | Int |  | Axles |  |
| `tms_fuel_tank_capacity` | Float |  | Tank capacity |  |
| `tms_maximum_weight` | Float |  | From vehicle type, editable | fetched from: `tms_vehicle_type.maximum_weight` |
| `tms_maximum_volume` | Float |  | From vehicle type, editable | fetched from: `tms_vehicle_type.maximum_volume` |
| `tms_crane_capacity` | Float |  | Crane capacity |  |

**Section: Equipment**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_temperature_controlled` | Check |  | Reefer |  |
| `tms_container_transport` | Check |  | Container chassis |  |
| `tms_hazardous_allowed` | Check |  | ADR equipped |  |

**Section: Telematics**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_telematics_provider` | Link → Telematics Provider |  | Provider |  |
| `tms_telematics_vehicle_id` | Data |  | ID at the provider (unique) | unique |

**Section: Compliance Documents**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_documents` | Table → Transport Compliance Document |  | Registration, permit, fitness… |  |

**Section: Compartments**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_compartments` | Table → Vehicle Compartment |  | Multi-temperature compartments |  |

**Section: Status**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_current_status` | Select [Available, On Trip, In Maintenance, Out of Service, Blocked, Disposed] |  | Computed | default: `Available`; read-only |
| `tms_current_location` | Link → Logistics Location |  | Last known location |  |
| `tms_next_service_date` | Date |  | From Maintenance Rule | read-only |
| `tms_last_position_at` | Datetime |  | Telematics | read-only |
| `tms_last_position_lat` | Float |  | Telematics | read-only |
| `tms_last_position_lng` | Float |  | Telematics | read-only |
| `tms_next_service_odometer` | Float |  | From Maintenance Rule | read-only |

#### Driver  (Transport tab, from spec card TMS-M-011)

**Section: Identity**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_driver_type` | Select [Employee, Transporter, Freelance] | Yes | Type | default: `Employee` |
| `tms_company` | Link → Company |  | Company |  |
| `tms_branch` | Link → Branch |  | Branch |  |
| `tms_email` | Data |  | Email |  |
| `tms_portal_user` | Link → User |  | Driver app user |  |
| `tms_legacy_driver_code` | Data |  | Legacy Oracle code |  |

**Section: Licence and Certification**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_licence_country` | Link → Country |  | Licence country |  |
| `tms_hazardous_certified` | Check |  | DG certified |  |
| `tms_hazardous_certificate_expiry` | Date | When `doc.tms_hazardous_certified` | Mandatory when certified | shown when: `doc.tms_hazardous_certified` |

**Section: Shift**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_shift_start_time` | Time |  | Shift start |  |
| `tms_default_vehicle` | Link → Vehicle |  | Default vehicle |  |
| `tms_shift_end_time` | Time |  | Shift end |  |

**Section: Compliance Documents**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_documents` | Table → Transport Compliance Document |  | Driver documents |  |

**Section: Status**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_current_status` | Select [Available, On Trip, Off Duty, On Leave, Blocked] |  | Computed | default: `Available`; read-only |

#### Logistics Document Type  (Transport section, from spec card TMS-M-012)

**Section: Transport**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_applicable_vehicle_type` | Link → Transport Vehicle Type |  | Limit to one vehicle type (blank = all) |  |

#### Logistics Checklist Template  (Transport section, from spec card TMS-M-013)

**Section: Transport**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_vehicle_type` | Link → Transport Vehicle Type |  | Vehicle type |  |
| `tms_inspection_type` | Select [Pre-Trip, Post-Trip, Periodic, Handover, Accident] |  | Inspection |  |
| `tms_effective_from` | Date |  | From |  |
| `tms_effective_to` | Date |  | To |  |

#### Logistics Location  (Transport tab, from spec card TMS-M-017)

**Section: Site Access**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_contact` | Link → Contact |  | Site contact |  |
| `tms_working_days` | Data |  | e.g. Sun-Thu |  |
| `tms_special_instructions` | Small Text |  | Instructions to the driver |  |
| `tms_access_time_from` | Time |  | Gate opens |  |
| `tms_access_time_to` | Time |  | Gate closes |  |

**Section: Appointments**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_appointment_required` | Check |  | Dock appointment needed |  |
| `tms_advance_appointment_hours` | Int |  | Book ahead | shown when: `doc.tms_appointment_required` |
| `tms_customer_free_minutes` | Int |  | Free time at this site |  |
| `tms_detention_rule` | Link → Detention Rule |  | Site detention rule |  |

**Section: Vehicle Limits**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_max_vehicle_length` | Float |  | Limit |  |
| `tms_max_vehicle_height` | Float |  | Limit |  |
| `tms_max_vehicle_weight` | Float |  | Limit |  |
| `tms_allowed_vehicle_types` | Table MultiSelect → Transport Allowed Vehicle Type |  | Blank = any |  |

**Section: Facilities**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_loading_facility_available` | Check |  |  |  |
| `tms_unloading_facility_available` | Check |  |  |  |
| `tms_geofence_radius_m` | Int |  | Radius for arrival detection and POD position check | default: `200` |

#### Data Import  (Transport section, from spec card TMS-T-002)

**Section: Transport**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_source_system` | Data |  | Sending system |  |
| `tms_import_type` | Select [Transport Requests, Rate Lines, Vehicles, Drivers, Routes] |  | Content |  |

#### Issue  (Transport tab, from spec card TMS-T-008)

**Section: Exception**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_exception_type` | Link → Logistics Exception Type | When `doc.issue_type=='Transport Exception'` | Type |  |
| `tms_occurred_at` | Datetime | When `doc.issue_type=='Transport Exception'` |  |  |
| `tms_location` | Link → Logistics Location |  |  |  |
| `tms_billing_impact` | Select [None, Hold Billing, Reduce Charge, Waive Charge, Additional Charge] | When `doc.issue_type=='Transport Exception'` | Effect on billing | default: `None` |
| `tms_liable_party` | Select [Customer, Transporter, Company, Third Party, Insurer] |  | Who bears the cost |  |
| `tms_claim_amount` | Currency |  |  |  |

**Section: Links**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_logistics_job` | Link → Logistics Job |  |  |  |
| `tms_transport_job` | Link → Transport Job |  |  |  |
| `tms_trip` | Link → Transport Trip |  |  |  |
| `tms_trip_stop_id` | Data |  |  |  |
| `tms_proof_of_delivery` | Link → Proof of Delivery |  |  |  |

**Section: Impact**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_affected_quantity` | Float |  |  |  |
| `tms_estimated_delay_minutes` | Int |  |  |  |
| `tms_customer_notified` | Check |  |  |  |
| `tms_customer_notified_at` | Datetime |  |  | shown when: `doc.tms_customer_notified` |

**Section: Customer Impact**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_customer_impact` | Small Text |  |  |  |

**Section: References**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_status_event` | Link → Logistics Status Event |  |  | read-only |

#### Logistics Checklist  (Transport section, from spec card TMS-T-010)

**Section: Vehicle Inspection**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_vehicle` | Link → Vehicle | When `['Transport Trip','Vehicle'].includes(doc.reference_doctype)` |  |  |
| `tms_driver` | Link → Driver |  |  |  |
| `tms_odometer_reading` | Float |  |  |  |
| `tms_overall_result` | Select [Pass, Pass with Defects, Fail] |  | Computed | read-only |
| `tms_dispatch_blocked` | Check |  |  | read-only |
| `tms_asset_repair` | Link → Asset Repair |  | Repair raised | read-only |

#### Asset Repair  (Transport section, from spec card TMS-T-011)

**Section: Transport**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_vehicle` | Link → Vehicle |  |  |  |
| `tms_service_type` | Select [Preventive, Breakdown, Accident, Inspection Defect, Statutory] | When `doc.tms_vehicle` | Type | shown when: `doc.tms_vehicle` |
| `tms_priority` | Select [Low, Medium, High, Critical] |  | Priority | default: `Medium`; shown when: `doc.tms_vehicle` |
| `tms_odometer` | Float |  |  |  |
| `tms_workshop` | Link → Supplier |  |  |  |
| `tms_planned_service_date` | Date |  |  |  |
| `tms_maintenance_rule` | Link → Maintenance Rule |  |  |  |
| `tms_source_checklist` | Link → Logistics Checklist |  | Inspection that raised it |  |
| `tms_vehicle_out_of_service` | Check |  | Sets Vehicle status Out of Service | shown when: `doc.tms_vehicle` |
| `tms_insurance_claim` | Link → Vehicle Insurance Claim |  |  |  |

#### Purchase Order  (Transport section, from spec card TMS-T-016)

**Section: Trip Order**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_trip` | Link → Transport Trip |  |  |  |
| `tms_transport_rate_contract` | Link → Transport Rate Contract |  | Buy card |  |
| `tms_tender_status` | Select [Tendered, Accepted, Rejected, Expired, Cancelled] | When `doc.tms_trip` | Tender | shown when: `doc.tms_trip` |
| `tms_tender_deadline` | Datetime |  |  |  |
| `tms_accepted_at` | Datetime |  |  | shown when: `doc.tms_tender_status=='Accepted'` |
| `tms_transporter_reference` | Data |  |  |  |
| `tms_vehicle` | Link → Vehicle |  | Registered by transporter |  |
| `tms_driver` | Link → Driver |  |  |  |
| `tms_rejection_reason` | Small Text |  |  | shown when: `doc.tms_tender_status=='Rejected'` |

#### Purchase Invoice  (Transport section, from spec card TMS-T-017)

**Section: Freight Bill**

| Field | Type | Required | Purpose | Behaviour |
|---|---|---|---|---|
| `tms_is_freight_bill` | Check |  | Enables TMS matching |  |
| `tms_claimed_amount` | Currency |  | Total on the carrier's document | shown when: `doc.tms_is_freight_bill` |
| `tms_match_status` | Select [Matched, Within Tolerance, Variance - Approval Required, Disputed] |  | Result | shown when: `doc.tms_is_freight_bill`; read-only |
| `tms_variance_amount` | Currency |  |  | shown when: `doc.tms_is_freight_bill`; read-only |

#### Extra customizations outside the spec's field tables

| Target | Field | Type | Why |
|---|---|---|---|
| Logistics Charge Entry | `tms_workflow_state` | Link → Workflow State | State field of a workflow that is driven by a TMS custom field |
| Purchase Order Item | `tms_transport_job` | Link → Transport Job | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Order Item | `tms_rate_line_id` | Data | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_trip` | Link → Transport Trip | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_transport_job` | Link → Transport Job | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_expected_amount` | Currency | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_variance_reason` | Small Text | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_cost_accrual` | Link → Logistics Cost Accrual | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice Item | `tms_matching_status` | Data | Item-row field the spec names in the card text (PO item: link to the job and rate line; PI item: freight-bill matching) |
| Purchase Invoice | `tms_workflow_state` | Link → Workflow State | State field for the Freight Bill Approval workflow |
| Asset Repair | `tms_workflow_state` | Link → Workflow State | State field for the Vehicle Repair Approval workflow |

#### Other customizations of standard/core objects

- **Property Setters:** none. TMS changes no standard property.
- **Client scripts on host doctypes** (`hooks.py` `doctype_js`): Vehicle (type, transporter, telematics provider, default driver, asset, document-type and compartment filters), Driver (default vehicle, document types), Issue (exception type/location filters, intro for Transport Exception), Item (rebill item limited to Logistics Charges), Purchase Order (vehicle and trip filters), Purchase Invoice (freight-bill intro).
- **Server hooks on host doctypes** (`doc_events`): Vehicle/Driver validate (compliance row status, DG certificate rule, S56), Purchase Order validate/update (dimensions, S55, tender acceptance), Purchase Invoice validate/submit/cancel (freight-bill match), Sales Invoice submit/cancel (billing status), Issue insert/update (A21), Logistics Checklist update (A22), Logistics Charge Entry validate/update (A25), Integration Request insert (A12, alongside core's own validate hook).
- **Workflows on host doctypes:** Purchase Invoice (Freight Bill Approval), Asset Repair (Vehicle Repair Approval), Logistics Charge Entry (Logistics Charge Entry Approval).
- **Permissions on host doctypes:** `permission_query_conditions` and `has_permission` for Purchase Order and Purchase Invoice (Transporter Portal User), none on other host doctypes.
- **Item Group:** "Transport Expenses" (same parent as "Logistics Charges"). **Issue Type:** "Transport Exception". **Issue Priority:** "Critical". **Logistics Event Types (22), Logistics Document Types (7), Logistics Reference Types (CUST_REF, CUST_PO)** as seed rows.
<!-- CF:END -->

### Reused core / ERPNext objects
- **logistics_core:** Logistics Job (created on request submit, with Job Service Link and Job Reference rows), Segment, Location, Location Group,
  Facility, Service Type, Transport Mode, Cargo Class, Commodity Group, Dangerous Goods Classification, Temperature Class, Container Type,
  Rate Basis/Type, Charge Period, Dimension Calculation Profile, Document Type, **Document Gate** + **Document Gate Override Log**,
  Checklist (+ Template), Milestone Template, **Status Event**, Exception Type, **Charge Entry** (revenue and cost), Billing Batch,
  Cost Accrual, **Rate Resolution Log**, Integration Endpoint Configuration / Integration Request, Billing Profile.
- **ERPNext/Frappe:** Contract (direction, party, company, dates), Customer (credit limit via `get_credit_limit`/`get_customer_outstanding`),
  Supplier, Item and Item Price (charge/expense items, fuel index), Vehicle, Driver, Asset, Asset Repair, Issue (type "Transport Exception"),
  Purchase Order (trip order), Purchase Invoice (freight bill), Sales Invoice, Journal Entry, Workflow, Data Import, UOM.
- **Accounting dimensions:** Logistics Job and Logistics Segment are registered by core. TMS only *verifies* them (`patches/verify_dimensions.py`)
  and writes both onto every PO/PI item row it creates and on own-fleet Journal Entry rows.
- TMS never modifies logistics_core and never posts to the ledger except own-fleet cost Journal Entries (A15).

### Seed data (patches, idempotent)
`create_roles` (pre-model-sync) → `seed_masters` (Item Group "Transport Expenses" under the same parent as "Logistics Charges", Issue Type
"Transport Exception", Issue Priorities, 22 Logistics Event Types, 7 Document Types, Reference Types CUST_REF/CUST_PO) →
`create_custom_fields` → `create_gates` / `ensure_gates` → `create_workflows` → `verify_dimensions`.
No default Transport Settings record is seeded; the form opens empty with required UOMs highlighted.

### Roles (18) and permissions
18 roles (the spec's 15 table rows include pairs). "Fleet Manager" already existed and is reused (not deleted on uninstall). Masters are
read/write for their owners (Planner: routes, service profiles; Fleet Manager: vehicle type, maintenance, telematics, insurance; Pricing
Manager: contracts, detention, fuel; Finance/Pricing: allowance rules), full for TMS Administrator and System Manager, read-only for every other
TMS role. Portal roles (Driver Portal User, Transporter Portal User) get own-record access only through `permission_query_conditions` and
`has_permission` in `ils_tms/permissions.py` (drivers: trips and PODs; transporters: trip-order POs and freight-bill PIs of their Supplier).
Full matrix: `docs/permissions.md`.

### Workflows (6)
Transport Request Approval (Draft → Pending Approval → Approved; Credit Hold released by Credit Controller) · Transport Rate Exception Approval ·
Freight Bill Approval (Purchase Invoice) · Vehicle Repair Approval (Asset Repair) · Trip Settlement Approval (state field `settlement_status`) ·
Logistics Charge Entry Approval (created because core did not ship one). Transitions on shared doctypes are scoped on `tms_` fields; the
non-transport path stays open to role "All" so other documents behave as before. Conditions can only use `frappe.db.get_value` (Frappe limit), so the
Request approval switch reads Transport Settings that way.

### Document Gates (4)
`TMS-TRIP-DISPATCH` (Transport Trip / Dispatch: vehicle registration, insurance, driver licence mandatory) · `TMS-TRIP-CLOSE` (POD) ·
`TMS-JOB-COMPLETE` (Transport Job / Complete: POD) · `TMS-POD-GEOFENCE` (Proof of Delivery / Verify, override only). Core stores gates but has no
evaluator, so `ils_tms/gates.py` evaluates them (vehicle/driver compliance rows, verified PODs) and exposes the whitelisted `override_gate`
(Transport Operations Manager / TMS Administrator, reason required, writes Document Gate Override Log).

### Scheduler (hooks.py)
Hourly: late events (S23), GPS silence (S25), no-shows (S33), outbound retries (S57). Daily: document status and Blocked/Available flips,
maintenance due, POD overdue (S38), tender expiry (S19), container free time (S60), insurance status, contract expiry. Cron `0 23 28-31 * *`:
month-end accrual (A16/S46), acts only when tomorrow is the 1st.

---

## 4. Automatic updates A01–A26

All hooks check state first, are idempotent (status-event keys, `source_line_key`, existence checks), and skip when
`frappe.flags.in_migrate`, `in_install`, `in_patch`, `in_import` or `ils_migration` is set (`settings.hooks_enabled()`).

| ID | Where | Notes |
|---|---|---|
| A01 | `events/transport_request.validate` | customer defaults, UOM normalisation (S58), totals, chargeable weight, duplicate check |
| A02 | `transport_request.on_submit` → `order_intake.s02_credit_limit` | Block/Warn/Off from Settings; Block parks in Credit Hold |
| A03 | `transport_request.proceed` | creates Logistics Job, Job Service Link, CUST_REF/CUST_PO references; creates one draft Transport Job |
| A04 | `_apply_milestones` | sets the job's milestone template and writes ORDER_RECEIVED; template lines are not expanded (core logic not available) |
| A05 | `_resolve_sell_rates` + `rates.py` | per-charge-item resolution, Rate Resolution Log, Rate Exception draft when none |
| A06 | `transport_job.on_submit` | Charge Entry (source_module TMS) with freight and fuel-surcharge lines |
| A07 | `transport_trip.validate` | capacity, overlap, compatibility, sharing, ownership, fuel totals |
| A08 | `transport_trip.on_update` | pre-trip checklist; subcontracted → trip-order Purchase Order + Integration Request |
| A09 | `transport_trip.before_submit` | gate and hard stops |
| A10 | `transport_trip.on_submit` | vehicle/driver On Trip, jobs Dispatched, DEPARTED events |
| A11 | `_stop_changed` | arrival/departure events, waiting minutes, detention lines, job actual times |
| A12 | `events/telematics.after_insert` | position, geofence arrival, deviation, temperature |
| A13 | `events/proof_of_delivery.on_submit` | job pod_status, billing release per `bill_on`, line Issues, POD_VERIFIED |
| A14 | `transport_trip.complete_trip` | statuses, odometer, post-trip checklist, cost allocation and settlement drafts |
| A15 | `events/transport_cost_allocation.on_submit` | subcontracted cost lines per job; own fleet Journal Entry with dimensions |
| A16 | `tasks.month_end` → `financial.s46_month_end_accrual` | Cost Accrual (Pending) per uninvoiced job |
| A17 | `events/invoices.pi_*` | match to PO, tolerance, accrual reversed, job cost_status |
| A18/A19 | `invoices.si_on_submit`, `si_on_cancel`, `pi_on_cancel` | job and request billing_status recomputed; lines revert |
| A20 | `events/trip_settlement.on_submit` | allowance rows from Driver Allowance Rule, billable expenses → revenue lines, trip Settled |
| A21 | `misc.issue_after_save` | EXCEPTION event, open_exceptions, billing hold |
| A22 | `misc.checklist_on_update` | critical failure blocks dispatch, Asset Repair draft, vehicle In Maintenance |
| A23 | `misc.policy_on_submit` | insurance fields and INSURANCE compliance row to Vehicle |
| A24 | `tasks.daily` | see Scheduler |
| A25 | `misc.charge_entry_validate` | TMS entries in Pending Approval cannot be billed |
| A26 | `events/dock_appointment.on_update` | status events, stop appointment time, no-show charge |

## 5. Exception catalogue S01–S60

One function per case in `ils_tms/exceptions/` (all 60 registered in `CASES`, each with a docstring carrying id, severity, pattern):
`order_intake.py` S01–S10 · `planning.py` S11–S22 · `execution.py` S23–S34 and S60 · `delivery.py` S35–S40 ·
`financial.py` S41–S54 · `master_data.py` S55, S56, S58, S59 · `integration.py` S57.
Policy: Critical → `frappe.throw`; High/Medium → Issue or Status Event (cases the spec says "block" also throw); Low → log. Tolerances and switches come
from Transport Settings. Hard stops: S05, S11, S13, S14, S16, S17, S21, S34. Weight overload (S11) is never overridable; S13/S18 dispatch blocks can be
overridden by a logged Document Gate override; S14 cannot.

## 6. Report
Script Report **Trip Profitability** (ref Transport Trip): per trip and job, revenue (Charge Entry lines), allocated cost, margin, margin %.
Replaces the per-job lines dropped from Trip Settlement.

---

## 7. Verified so far

- `bench migrate` succeeded on `ils.erpdata.in` before the FFMS issue below; all 33 doctypes load (`frappe.get_meta`), field counts match the JSON.
- Desk API `getdoctype` returns the expected tabs/sections for the main forms.
- **12 tests pass** (`ils_tms/tests/`, `IntegrationTestCase`, rolled back): `test_exceptions.py` (S05, S11, S13, S14, S16, S17, S21, S34) and
  `test_hooks.py` (A03, A06, A15, A20). Run: `bench --site ils.erpdata.in run-tests --app quantbit_3pl --module quantbit_3pl.ils_tms.tests.test_exceptions`
  (site needs `allow_tests`).
- Fixtures export twice with no diff. Uninstall cleanup (`ils_tms/uninstall.py`) was run inside a rolled-back transaction: workflows, gates,
  custom fields, event types, Item Group and the roles TMS created are all removed.

## 8. Not done / open items

**Blocking or unverified**
1. `bench migrate` currently fails on an FFMS doctype ("Master Bill of Lading - Airway Bill": folder `master_bill_of_lading_airway_bill` vs expected
   `master_bill_of_lading___airway_bill`). Not TMS; fix in FFMS. `ensure_gates` was run directly with `bench execute`.
2. Fresh install of the app on a new site fails with `TypeError: cannot unpack non-iterable NoneType object`; traceback not captured, cause unknown
   (TMS, core or FFMS). One install bug was already fixed (Transport Settings defaulted Item Group links that do not exist yet; defaults now come from
   the form and from code fallbacks). Uninstall on a fresh site was not tested.
3. Hooks A01–A26 other than A03, A06, A15, A20, and most exception cases beyond the eight hard stops, have no automated test.
   The forms have not been exercised in a browser.
4. The module workspace "Transport Management System(TMS)" exists but is empty (no shortcuts or link cards).
5. Supervisor workers failed because `config/supervisor.conf` pointed to a stale `/usr/local/bin/bench`; changed to `/home/erpadmin/.local/bin/bench`
   (backup `config/supervisor.conf.bak-tms`). Needs `sudo supervisorctl reread && update && restart all`. `bench setup supervisor` would undo it.

**Core v0.3 prerequisites missing in the installed core (TMS guards around them, core untouched)**
Location types (Customer Site, Depot, Toll Post) and `address` · Document Type `applies_to`, `expiry_required`, `blocking_on_expiry`,
`reminder_days_before_expiry`, `attachment_required`, `verification_required` · Checklist Template item fields (`result_type`, `min_value`, `max_value`,
`uom`, `critical`, `photo_required_on_failure`) · Checklist `logistics_job` still mandatory and item measurement fields · Status Event fields
(`event_source`, `reported_at`, `latitude`, `longitude`, `customer_visible`) · Item charge categories Fuel, Toll, Driver Cost, Detention, Cancellation.
Consequences: stop address is filled only when core has it; every expired compliance document counts as blocking; the checklist borrows the first job's
Logistics Job; status-event extras are written only when present; charge items for cancellation/no-show are found by name.

**HRMS not installed:** Expense Claim, Employee Advance, Additional Salary, Salary Component, Expense Claim Type do not exist. Those fields
(`employee_advance`, `expense_claim`, `salary_component`, `tms_expense_claim_type`) are plain Data fields; settlement creates no HRMS payment.

**Differences from the spec**
- Fields marked required on shared doctypes are conditional (section 3). Customer-flag-driven "Cond" fields (reference/PO, signature, temperature,
  receipt, permit number, own-fleet cost center, compliance expiry/attachment) are enforced in code, not with `mandatory_depends_on`
  (`tools/tms/server_conditions.json`).
- `show_title_field_in_link` is off on transactions (titles are not unique).
- One Transport Job per request; planners split it.
- Fuel surcharge "Amount per Km" and rate-basis quantity (per trip / kg / cbm / km / pallet / package / container) follow my reading of the spec.
- Workflow state fields: `workflow_state` on Request and Rate Exception (extra field), `tms_workflow_state` on shared doctypes.
- e-Way Bill / India Compliance are not integrated; S21 checks a permit number and validity only.
- S39 dispute and S42 retroactive-rate cases raise Issues; correction lines/credit notes are not generated automatically.
- Fixtures and `custom/*.json` re-import on every migrate and overwrite user edits to those fields; only the patch is non-overwriting.

## 9. Maintenance notes
- Change a form: edit `tools/tms/plan.py` (or `plan_cf.py` for custom fields) → `gen.py` → `gen_js.py` → `bench migrate` → re-export
  customizations/fixtures. Custom-field changes need a new patch (the creation patch skips existing fields).
- Export fixtures: `bench --site <site> export-fixtures` (declared in `hooks.py`; Custom Field filter is `tms_%` and the TMS module).
- Export customizations: `frappe.modules.utils.export_customizations(module, doctype, sync_on_migrate=1, apply_module_export_filter=1)`.
- Uninstall cleanup lives in `ils_tms/uninstall.py` (`before_uninstall` hook); keep it in step with `constants.py` when adding seed data.

<!-- TEST:START -->
## 10. Test cases

Run: `bench --site ils.erpdata.in run-tests --app quantbit_3pl --module quantbit_3pl.ils_tms.tests.test_exceptions` and `...test_hooks` (needs `allow_tests` in site config). All tests build their data in `setUp` via `ils_tms/tests/world.py` and roll back, so no data is left behind.

### 10.1 Implemented and passing (12)

| Test | Setup | Action | Expected |
|---|---|---|---|
| `test_s05_dangerous_goods_on_route_that_forbids_it` (S05) | Route with `hazardous_allowed=0`; DG class record; unsaved Request with that class | `order_intake.s05_dangerous_goods` | `ValidationError` (hard stop) |
| `test_s11_weight_over_payload_is_a_hard_stop` (S11) | Vehicle type max payload 1000 | Trip with 1500 allocated, then 900 | 1500 raises; 900 passes |
| `test_s13_expired_vehicle_document_blocks_dispatch` (S13) | Vehicle whose registration expired 5 days ago | `planning.s13_vehicle_documents` | `ValidationError` |
| `test_s14_expired_driver_licence_blocks_dispatch` (S14) | Driver with licence expired 3 days ago | `planning.s14_driver_documents` | `ValidationError` |
| `test_s16_failed_critical_pre_trip_item_blocks_dispatch` (S16) | Trip with a pre-trip checklist flagged dispatch-blocked (lookup mocked) | `planning.s16_pre_trip_inspection` | `ValidationError` |
| `test_s17_different_dg_segregation_groups_cannot_share_a_vehicle` (S17) | Two DG classes with groups SA and SB on the trip's jobs | `planning.s17_compatibility` | `ValidationError` |
| `test_s21_permit_expiring_before_planned_delivery_blocks_dispatch` (S21) | Request permit valid until 1 h before trip planned end | `planning.s21_transit_permit` | `ValidationError` |
| `test_s34_seal_mismatch_stops_verification` (S34) | Job seal S1, POD seal S2 | `execution.s34_seal` then POD `before_submit` | seal check True; verification raises |
| `test_a03_request_submit_creates_logistics_job_with_service_link_and_references` (A03) | Submitted Sell contract with a lane rate; Request with customer reference CR1 and PO1 | Request submitted through the workflow | Logistics Job exists; service link row = request; references {CR1, PO1}; a Transport Job exists; status Confirmed or Rate Pending |
| `test_a06_job_submit_creates_revenue_charge_entry_with_tms_source` (A06) | As above | Submit the Transport Job | Charge Entry with `source_module=TMS`, same Logistics Job, first line = freight item, Revenue, rate 1200 |
| `test_a15_cost_allocation_submit_creates_cost_line_per_job` (A15) | Subcontracted trip with one approved expense of 1000 | Cost Allocation (basis Equal) inserted then submitted | `total_trip_cost` 1000; Cost line of 1000 on the job; status Posted |
| `test_a20_settlement_submit_rebills_billable_expense_as_revenue_line` (A20) | Billable expense item with a rebill charge item, expense linked to the job | Trip Settlement `on_submit` | Revenue line for the rebill item exists; trip `settlement_status` = Settled |

### 10.2 Exception catalogue S01–S60: scenarios considered

Status: **Tested** = automated test above; **Coded** = implemented, no automated test yet (planned test = the scenario described).

| Case | Severity | Pattern | Scenario / expected result | Status |
|---|---|---|---|---|
| S01 | Medium | Prevent | same order received twice (API, import or re-keyed). Rejects; returns the existing request | Coded |
| S02 | High | Prevent | customer over credit limit. Returns True when the request must go to Credit Hold | Coded |
| S03 | Medium | Prevent | customer reference or PO missing where the customer requires it. Blocks submit | Coded |
| S04 | Medium | Prevent | pickup in the past, delivery before pickup, window shorter than route transit | Coded |
| S05 | Critical | Prevent | DG cargo on a route or service profile that does not allow it. Hard block | **Tested** |
| S06 | High | Resolve | no valid sell or buy rate. Rate Resolution Log is written; a Rate Exception draft is created | Coded |
| S07 | Low | Detect | several rate lines match; chosen by rate type priority, contract priority, specificity. Logged | Coded |
| S08 | Medium | Correct | the rate date is the planned pickup; the resolved line is stored on the job and never repriced | Coded |
| S09 | High | Correct | customer changes quantity/dates after planning. Blocked once a job is dispatched; change is recorded | Coded |
| S10 | High | Correct | customer cancels. Free before the cancellation point; after it a cancellation charge line is due | Coded |
| S11 | Critical | Prevent | vehicle overloaded. Weight is a hard block that is never overridable; volume/packages use the Settings tolerance | **Tested** |
| S12 | High | Prevent | vehicle or driver double-booked on overlapping planned times. Blocks; the planner reassigns | Coded |
| S13 | Critical | Gate | registration/permit/insurance/fitness expired. Dispatch gate blocks; override only by role with reason | **Tested** |
| S14 | Critical | Gate | licence/DG certificate expired, or DG cargo with an uncertified driver. Blocks dispatch | **Tested** |
| S15 | High | Prevent | maintenance overdue by date/odometer. Blocks when the rule is blocking and Settings say so; else warns | Coded |
| S16 | Critical | Gate | pre-trip inspection failed a critical item. Dispatch blocked | **Tested** |
| S17 | Critical | Prevent | incompatible cargo on one vehicle: DG segregation group, temperature class vs compartment | **Tested** |
| S18 | High | Gate | driver over the daily driving limit or without minimum rest. Blocks dispatch; override with reason | Coded |
| S19 | High | Detect | transporter rejected the trip order or did not answer by the deadline (scheduler). Planner notified with the next transporter | Coded |
| S20 | Medium | Resolve | market-hire vehicle without a contract rate. A Buy Rate Exception draft is raised for approval | Coded |
| S21 | Critical | Gate | transit permit / e-Way Bill missing, or expiring before planned delivery. Blocks dispatch | **Tested** |
| S22 | Medium | Prevent | consolidation rules: several jobs, several customers, customer forbids sharing | Coded |
| S23 | Medium | Detect | expected arrival/departure not received by planned time + tolerance. Status Event LATE once per stop | Coded |
| S24 | Medium | Detect | telematics position beyond tolerance of the planned leg. Issue (High for DG or high-value cargo) | Coded |
| S25 | Medium | Detect | no GPS position for too long during a trip. Alerts the dispatcher; Issue for high-value cargo | Coded |
| S26 | High | Detect | temperature outside the class range ± tolerance. Status Event + Issue; customer notified | Coded |
| S27 | High | Correct | breakdown en route (trip Interrupted). Recovery trip with the remaining stops; allocations Transferred; repair or carrier claim | Coded |
| S28 | Critical | Resolve | accident, cargo damage or theft. Critical Issue, vehicle Out of Service, insurance claim draft, trip interrupted | Coded |
| S29 | Medium | Detect | held at border or customs (stop On Hold). Status Event; waiting charged per detention rule liability | Coded |
| S30 | Low | Detect | driver app offline. Both device and server times are stored; events are ordered by actual time | Coded |
| S31 | Low | Prevent | stop skipped or resequenced: needs an exception type; mandatory route stops cannot be skipped | Coded |
| S32 | Medium | Detect | waiting beyond free time. Revenue and cost lines; approval if the rule requires; none if the vehicle was late | Coded |
| S33 | Medium | Detect | dock appointment not arrived by slot + tolerance. Marked No Show; no-show charge if contracted | Coded |
| S34 | Critical | Gate | seal number differs or seal broken. POD cannot be verified; Critical Issue raised | **Tested** |
| S35 | High | Resolve | consignee refuses delivery. Job Failed; Issue; a Redelivery job draft (new job, not new request) | Coded |
| S36 | High | Resolve | short, damaged or rejected quantity. Issue per line; billing quantity per Settings/Customer | Coded |
| S37 | High | Gate | POD captured away from the delivery site. Verification needs a logged override | Coded |
| S38 | Medium | Detect | delivered stop without POD after pod_due_hours. Reminder; job stays not billable | Coded |
| S39 | High | Correct | customer disputes POD after billing. Issue; correction lines go to Charge Entry; the invoice is untouched | Coded |
| S40 | Medium | Prevent | unsigned POD where signature/photo/temperature log is required. Blocks verification | Coded |
| S41 | High | Prevent | billing before the bill_on event. Lines stay Not Billable until the configured event; returns True when released | Coded |
| S42 | High | Correct | rate contract amended with an earlier valid_from after invoicing. Invoiced lines stay immutable; a difference Issue is raised | Coded |
| S43 | High | Resolve | freight bill differs from trip order. Within tolerance auto-approves; else workflow approval or dispute | Coded |
| S44 | High | Prevent | the same carrier bill submitted twice (supplier bill number). Blocks, regardless of the Accounts Settings switch | Coded |
| S45 | Medium | Resolve | freight bill without a trip order or for an incomplete trip. Held for review | Coded |
| S46 | High | Correct | completed trips not yet billed by the carrier at period end. Cost Accrual + reversing JE; reversed on the freight bill | Coded |
| S47 | Medium | Correct | sell and buy in different currencies. Margin is computed in company currency at the job-date rate | Coded |
| S48 | Medium | Correct | shared trip cost split across jobs by basis; the rounding difference goes to the largest line | Coded |
| S49 | Medium | Correct | own-fleet fuel, tolls and allowance reach job P&L by Journal Entry with Logistics Job/Segment dimensions | Coded |
| S50 | High | Prevent | driver cash advance not reconciled. Settlement blocked until expenses are approved and the balance is zero or paid | Coded |
| S51 | Medium | Prevent | expense without receipt or above the standard price + tolerance needs line approval | Coded |
| S52 | High | Correct | Sales/Purchase Invoice cancelled after charges were billed. Lines return to Unbilled; job billing_status recomputed | Coded |
| S53 | High | Prevent | job cancelled after charges or accruals exist. Blocked until charge lines are cancelled and accruals reversed | Coded |
| S54 | Low | Detect | fuel index price changed. The Item Price is dated, so it applies to jobs with pickup on or after its date | Coded |
| S55 | High | Prevent | disabled or on-hold customer or supplier used on a transport document. Blocks | Coded |
| S56 | Medium | Prevent | vehicle disposed with open trips. Blocked until the trips are reassigned | Coded |
| S57 | Medium | Detect | outbound message to customer or carrier failed. Retry with backoff; after max attempts an Issue is raised | Coded |
| S58 | Medium | Prevent | weights in mixed units (lb vs kg). Item weights are converted and totals normalised to the Settings UOM | Coded |
| S59 | Medium | Prevent | invalid container number (ISO 6346 check digit). Blocks | Coded |
| S60 | High | Detect | shipping-line free time about to run out (D-2) or passed. Alert and demurrage/detention charge to the liable party | Coded |

### 10.3 Automatic updates A01–A26: scenarios considered

| ID | Scenario | Status |
|---|---|---|
| A01 | Request validate: defaults, totals, chargeable weight, duplicate check | Coded |
| A02 | Request submit: credit limit Block/Warn/Off | Coded |
| A03 | Request submit: Logistics Job + service link + references | **Tested** |
| A04 | Request submit: milestone template and ORDER_RECEIVED event | Coded |
| A05 | Request submit: sell-rate resolution, log, Rate Exception draft | Coded |
| A06 | Job submit: Charge Entry with freight and fuel lines | **Tested** |
| A07 | Trip validate: capacity, overlap, compatibility, hours, consolidation | Coded |
| A08 | Trip planned: pre-trip checklist; subcontracted trip order PO | Coded |
| A09 | Trip before_submit: dispatch gate and override | Coded |
| A10 | Trip submit: vehicle/driver On Trip, jobs Dispatched, DEPARTED events | Coded |
| A11 | Stop arrival/departure: events, waiting minutes, detention lines, job times | Coded |
| A12 | Inbound telematics: position, geofence arrival, deviation, temperature | Coded |
| A13 | POD submit: job pod_status, billing release, Issues, POD_VERIFIED | Coded |
| A14 | Trip completed: availability, odometer, post-trip checklist, drafts | Coded |
| A15 | Cost Allocation submit: cost lines / own-fleet JE | **Tested** |
| A16 | Month-end accrual with Cost Accrual | Coded |
| A17 | Freight bill validate/submit: match, tolerance, accrual reversal | Coded |
| A18 | Sales Invoice submit: job/request billing_status | Coded |
| A19 | Invoice cancel: lines and statuses revert | Coded |
| A20 | Settlement submit: allowance, billable expense re-bill, trip Settled | **Tested** |
| A21 | Issue insert/update: event, open_exceptions, billing hold | Coded |
| A22 | Pre-trip checklist critical fail: block, Asset Repair, In Maintenance | Coded |
| A23 | Insurance policy submit: sync to Vehicle | Coded |
| A24 | Daily jobs: expiry, maintenance due, POD overdue, tenders, free time | Coded |
| A25 | Charge Entry Pending Approval blocks billing | Coded |
| A26 | Dock Appointment status: event, stop time, no-show charge | Coded |

### 10.4 Additional checks performed (not automated)

- Every DocType loads with `frappe.get_meta`; field counts equal the JSON files (33 of 33).
- Desk `getdoctype` returns the expected tabs/sections for Transport Settings, Route, Rate Contract, Request, Job, Trip, POD, Trip Settlement, Vehicle and Issue.
- Generator validation: each spec field placed once, ≤ 4 one-word tabs, child grids sum to 10 and ≤ 6 columns, no unlabeled non-first sections, custom-field coverage per target equals the spec table.
- Fixtures exported twice with an empty diff; uninstall cleanup run in a rolled-back transaction (counts before/after/rollback verified).
- Import check of every `ils_tms` module; all 60 cases register in `exceptions.CASES`.

### 10.5 Test cases still to write (priority order)

1. Fresh-site install/uninstall (blocked by the open install error). 2. Request: S01 duplicate, S02 credit Block/Warn, S03, S04, S58 mixed units, S59 container check digit (pure functions, quick).
3. Trip life cycle end to end: dispatch gate with override log (A09/A10), stop events and detention (A11/S32), POD verify with geofence override (A13/S37/S40), completion (A14).
4. Money: freight-bill tolerance and duplicate bill (A17/S43/S44), invoice cancel revert (A19/S52), month-end accrual (A16/S46), cost split rounding (S48), own-fleet JE (A15).
5. Permissions: portal-role `permission_query_conditions` for drivers and transporters; role matrix against `docs/permissions.md`.
6. Workflows: Request approval and Credit Hold release; scoped transitions on Purchase Invoice and Asset Repair leave non-transport documents unaffected.
7. Migration flags: with `frappe.flags.ils_migration` set, no hook fires.
<!-- TEST:END -->
