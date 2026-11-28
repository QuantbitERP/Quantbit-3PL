from quantbit_3pl.logistics_core.document import LogisticsLog


class LogisticsStatusEvent(LogisticsLog):
	number_field = 'event_number'
	log_doctype = 'Logistics Status Event'
