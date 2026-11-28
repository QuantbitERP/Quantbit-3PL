# TMS permission matrix

Generated from the DocType files in `transport_management_system(tms)/doctype`.
R read · W write · C create · D delete · S submit · X cancel/amend. Child tables inherit their parent. Blank = no access.

| DocType | Credit Controller | Driver Portal User | Fleet Manager | Fleet User | TMS Administrator | TMS Integration User | Transport Billing Manager | Transport Billing User | Transport Dispatcher | Transport Finance Manager | Transport Operations Manager | Transport Operations User | Transport Payables User | Transport Planner | Transport Pricing Manager | Transport Pricing User | Transport Request User | System Manager |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Container Movement | R |  | R | R | RWCD | R | R | R | RWCD | R | RWCD | RWCD | R | RWCD | R | R | R | RWCD |
| Detention Rule | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | R | RWCD | R | R | RWCD |
| Dock Appointment | R |  | R | R | RWCD | R | R | R | RWCD | R | RWCD | RWCD | R | RWCD | R | R | R | RWCD |
| Driver Allowance Rule | R |  | R | R | RWCD | R | R | R | R | RWCD | R | R | R | R | RWCD | R | R | RWCD |
| Fuel Surcharge Rule | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | R | RWCD | R | R | RWCD |
| Maintenance Rule | R |  | RWCD | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCD |
| Proof of Delivery | R | RWC | R | R | RWCD | R | R | R | R | R | RWCDSX | RWCD | R | R | R | R | R | RWCDSX |
| Telematics Provider | R |  | RWCD | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCD |
| Transport Cost Allocation | R |  | R | R | RWCD | R | R | R | R | RWCDSX | R | R | RWCD | R | R | R | R | RWCDSX |
| Transport Job | R |  | R | R | RWCD | R | R | R | R | R | RWCSX | R | R | RWCDSX | R | R | R | RWCDSX |
| Transport Rate Contract | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | R | RWCDSX | R | R | RWCDSX |
| Transport Rate Exception | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | RWCD | RWCD | RWCD | R | RWCD |
| Transport Request | RWCDSX |  | R | R | RWCD | R | R | R | R | R | RWCDSX | R | R | RWCDSX | R | R | RWCDSX | RWCDSX |
| Transport Route | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | RWCD | R | R | R | RWCD |
| Transport Service Profile | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | RWCD | R | R | R | RWCD |
| Transport Settings | R |  | R | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCD |
| Transport Trip | R | RWC | R | R | RWCD | R | R | R | RWCDSX | R | RWCDSX | RWCD | R | RWCD | R | R | R | RWCDSX |
| Transport Vehicle Type | R |  | RWCD | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCD |
| Trip Settlement | R |  | R | R | RWCD | R | R | R | R | RWCDSX | R | R | RWCD | R | R | R | R | RWCDSX |
| Vehicle Insurance Claim | R |  | RWCD | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCD |
| Vehicle Insurance Policy | R |  | RWCDSX | R | RWCD | R | R | R | R | R | R | R | R | R | R | R | R | RWCDSX |

## Portal roles (own records only)

- **Driver Portal User**: Transport Trip where `driver.tms_portal_user` is the user; Proof of Delivery they own or on their trips (`permission_query_conditions` + `has_permission` in `ils_tms/permissions.py`).
- **Transporter Portal User**: Purchase Orders that are trip orders (`tms_trip` set) and freight-bill Purchase Invoices of Suppliers that list the user under Portal Users.
- Users who also hold any staff TMS role, or System Manager, are not restricted by these conditions.

## Master ownership

Transport Planner: Route, Service Profile · Fleet Manager: Vehicle Type, Maintenance Rule, Telematics Provider, Vehicle Insurance Policy/Claim · Transport Pricing Manager: Rate Contract, Detention Rule, Fuel Surcharge Rule, Driver Allowance Rule (with Finance Manager) · TMS Administrator and System Manager: all, including Transport Settings. Every other TMS role has read access.

## Workflow approvers

Transport Request: Operations Manager (approval), Credit Controller (credit hold release) · Rate Exception: Pricing Manager · Freight bill (Purchase Invoice): Finance Manager · Asset Repair: Fleet Manager · Trip Settlement: Finance Manager · Charge Entry: Billing Manager.
