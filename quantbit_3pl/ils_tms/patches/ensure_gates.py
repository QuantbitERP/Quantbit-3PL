from quantbit_3pl.ils_tms.patches import create_gates


def execute():
	"""Adds gates introduced after the first release (POD geofence override). Idempotent."""
	create_gates.execute()
