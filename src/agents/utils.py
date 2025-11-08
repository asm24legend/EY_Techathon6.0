from __future__ import annotations

import random
from typing import Dict, Optional


# Dummy CRM Server - stores customer KYC details
_DUMMY_CRM_DATABASE: Dict[str, Dict[str, str]] = {
	"9876543210": {
		"phone": "9876543210",
		"address": "123 Main Street, Mumbai, Maharashtra 400001",
		"name": "Rajesh Kumar",
		"email": "rajesh.kumar@example.com",
	},
	"9876543211": {
		"phone": "9876543211",
		"address": "456 Park Avenue, Delhi, Delhi 110001",
		"name": "Priya Sharma",
		"email": "priya.sharma@example.com",
	},
	"9876543212": {
		"phone": "9876543212",
		"address": "789 MG Road, Bangalore, Karnataka 560001",
		"name": "Amit Patel",
		"email": "amit.patel@example.com",
	},
}


def fetch_kyc_from_crm(phone: str) -> Optional[Dict[str, str]]:
	"""
	Fetch KYC details from dummy CRM server.
	Returns customer details if found, None otherwise.
	"""
	# Normalize phone number (remove spaces, dashes, etc.)
	normalized_phone = phone.strip().replace(" ", "").replace("-", "")
	
	# Check if customer exists in CRM
	if normalized_phone in _DUMMY_CRM_DATABASE:
		return _DUMMY_CRM_DATABASE[normalized_phone].copy()
	
	# If not found, return None
	return None


def verify_kyc_details(phone: str, address: Optional[str] = None) -> Dict[str, bool]:
	"""
	Verify KYC details (phone and address) from CRM.
	Returns verification status for each field.
	"""
	crm_data = fetch_kyc_from_crm(phone)
	
	if not crm_data:
		return {
			"phone_verified": False,
			"address_verified": False,
			"kyc_found": False,
		}
	
	verification_result = {
		"phone_verified": True,
		"address_verified": False,
		"kyc_found": True,
		"crm_address": crm_data.get("address"),
		"crm_name": crm_data.get("name"),
	}
	
	# If address is provided, verify it matches CRM
	if address:
		crm_address_normalized = crm_data.get("address", "").lower().strip()
		provided_address_normalized = address.lower().strip()
		# Simple matching (in real scenario, would use more sophisticated matching)
		verification_result["address_verified"] = (
			crm_address_normalized == provided_address_normalized
			or provided_address_normalized in crm_address_normalized
			or crm_address_normalized in provided_address_normalized
		)
	
	return verification_result


def fetch_credit_score_from_bureau(phone: str, name: Optional[str] = None) -> int:
	"""
	Fetch credit score (out of 900) from mock credit bureau API.
	Returns a random credit score between 650-850 for demo purposes.
	In production, this would call an actual credit bureau API.
	"""
	# For demo: generate a deterministic but seemingly random score based on phone
	# This ensures same phone number gets same score
	random.seed(hash(phone) % 1000)
	base_score = random.randint(650, 850)
	
	# Slight variation based on name if provided
	if name:
		random.seed(hash(name) % 100)
		variation = random.randint(-20, 20)
		base_score = max(650, min(900, base_score + variation))
	
	random.seed()  # Reset random seed
	return base_score


def calculate_pre_approved_limit(salary: float, credit_score: int) -> float:
	"""
	Calculate pre-approved loan limit based on salary and credit score.
	Typically 5-10x annual salary, adjusted by credit score.
	"""
	annual_salary = salary * 12
	base_multiplier = 8.0  # 8x annual salary base
	
	# Adjust multiplier based on credit score
	if credit_score >= 800:
		multiplier = base_multiplier * 1.2  # 20% higher for excellent credit
	elif credit_score >= 750:
		multiplier = base_multiplier * 1.1  # 10% higher for very good credit
	elif credit_score >= 700:
		multiplier = base_multiplier  # Standard multiplier
	elif credit_score >= 650:
		multiplier = base_multiplier * 0.8  # 20% lower for fair credit
	else:
		multiplier = base_multiplier * 0.6  # 40% lower for poor credit
	
	pre_approved_limit = annual_salary * multiplier
	return round(pre_approved_limit, 2)

