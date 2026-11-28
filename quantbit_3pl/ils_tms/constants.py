"""Names shared by patches, fixtures, hooks and uninstall."""
MODULE = "Transport Management System(TMS)"

# 18 roles from the spec's 15 table rows ("Fleet User / Fleet Manager" etc. are pairs)
ROLES = [
	"Transport Request User", "Transport Planner", "Transport Dispatcher", "Transport Operations User",
	"Transport Operations Manager", "Fleet User", "Fleet Manager", "Transport Pricing User",
	"Transport Pricing Manager", "Transport Billing User", "Transport Billing Manager",
	"Transport Payables User", "Transport Finance Manager", "Credit Controller", "Driver Portal User",
	"Transporter Portal User", "TMS Integration User", "TMS Administrator",
]
PORTAL_ROLES = ["Driver Portal User", "Transporter Portal User"]

EXPENSE_ITEM_GROUP = "Transport Expenses"

# Logistics Event Types TMS writes (code, name, category)
EVENT_TYPES = [
	("ORDER_RECEIVED", "Order Received", "Milestone"), ("ORDER_CHANGED", "Order Changed", "Status Change"),
	("DEPARTED", "Departed", "Departure"), ("ARRIVED", "Arrived", "Arrival"), ("LATE", "Late", "Exception"),
	("DELIVERED", "Delivered", "Milestone"), ("POD_VERIFIED", "POD Verified", "Documentation"),
	("POD_DISPUTED", "POD Disputed", "Exception"), ("LOADING_STARTED", "Loading / Unloading Started", "Loading"),
	("LOADING_COMPLETED", "Loading / Unloading Completed", "Loading"), ("STOP_SKIPPED", "Stop Skipped", "Exception"),
	("STOP_FAILED", "Stop Failed", "Exception"), ("STOP_ON_HOLD", "Stop On Hold", "Exception"),
	("EXCEPTION", "Exception Raised", "Exception"), ("APPOINTMENT_CONFIRMED", "Appointment Confirmed", "Status Change"),
	("APPOINTMENT_ARRIVED", "Appointment Arrived", "Arrival"), ("APPOINTMENT_NO_SHOW", "Appointment No Show", "Exception"),
	("APPOINTMENT_COMPLETED", "Appointment Completed", "Status Change"), ("CONTAINER_MOVED", "Container Moved", "Milestone"),
	("TRIP_INTERRUPTED", "Trip Interrupted", "Exception"), ("TRIP_COMPLETED", "Trip Completed", "Milestone"),
	("JOB_CANCELLED", "Job Cancelled", "Status Change"),
]

# Document types the dispatch / close / complete gates need (code, name, category)
DOCUMENT_TYPES = [
	("VEH-REG", "Vehicle Registration", "Compliance"), ("INSURANCE", "Vehicle Insurance", "Compliance"),
	("VEH-FITNESS", "Vehicle Fitness", "Compliance"), ("VEH-PERMIT", "Vehicle Permit", "Compliance"),
	("DRV-LICENCE", "Driver Licence", "Compliance"), ("DRV-DG-CERT", "Driver DG Certificate", "Compliance"),
	("POD", "Proof of Delivery", "Transport"),
]

# code, name, doctype, stage, [(document type, mandatory)]
GATES = [
	("TMS-TRIP-DISPATCH", "Transport Trip Dispatch", "Transport Trip", "Dispatch",
	 [("VEH-REG", 1), ("INSURANCE", 1), ("VEH-FITNESS", 0), ("VEH-PERMIT", 0), ("DRV-LICENCE", 1)]),
	("TMS-TRIP-CLOSE", "Transport Trip Close", "Transport Trip", "Close", [("POD", 1)]),
	("TMS-JOB-COMPLETE", "Transport Job Complete", "Transport Job", "Complete", [("POD", 1)]),
	("TMS-POD-GEOFENCE", "POD Geofence Override", "Proof of Delivery", "Verify", []),
]

WORKFLOW_NAMES = [
	"Transport Request Approval", "Transport Rate Exception Approval", "Freight Bill Approval",
	"Vehicle Repair Approval", "Trip Settlement Approval", "Logistics Charge Entry Approval",
]
ISSUE_TYPE = "Transport Exception"
ISSUE_PRIORITIES = ["Critical", "High", "Medium", "Low"]
