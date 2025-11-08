"""
Mock Servers Package
Provides mock APIs for CRM, Credit Bureau, Offer Mart, and File Upload services.
"""

from .customer_data import (
	get_all_customers,
	get_customer_by_phone,
	get_customer_by_id,
	SYNTHETIC_CUSTOMERS
)

__all__ = [
	"get_all_customers",
	"get_customer_by_phone",
	"get_customer_by_id",
	"SYNTHETIC_CUSTOMERS",
]

