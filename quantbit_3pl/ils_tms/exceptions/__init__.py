"""Exception catalogue S01-S60, one function per case id, grouped by area.

Patterns: Prevent (validate), Gate (Document Gate/Checklist), Detect (scheduler/inbound event),
Resolve (Issue), Correct (amendment/reversal). Severity policy: Critical -> frappe.throw (hard stop),
High/Medium -> Issue or Status Event, Low -> log only. Tolerances and switches come from Transport Settings.
"""
import frappe
from frappe import _

CASES = {}


def case(case_id, severity, pattern):
	def deco(fn):
		CASES[case_id] = dict(severity=severity, pattern=pattern, fn=fn.__module__ + "." + fn.__name__)
		fn.case_id, fn.severity, fn.pattern = case_id, severity, pattern
		return fn
	return deco


def stop(case_id, message):
	"""Hard stop."""
	frappe.throw(message, title=_("{0}").format(case_id))


def log_low(case_id, message):
	"""Low severity: information only."""
	frappe.logger("ils_tms").info(f"{case_id}: {message}")
