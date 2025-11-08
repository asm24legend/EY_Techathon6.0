"""
Offer Mart Server - Mock API for Pre-approved Loan Offers
Provides endpoints to fetch pre-approved loan offers for customers.
"""

from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS
from typing import Dict, List, Optional
import sys
import os
from datetime import datetime
import random

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servers.customer_data import get_customer_by_phone, get_customer_by_id
from datetime import timedelta

app = Flask(__name__)
CORS(app)


def calculate_interest_rate(credit_score: int, loan_amount: float, tenure_months: int) -> float:
	"""Calculate interest rate based on credit score and loan parameters."""
	base_rate = 12.0  # Base interest rate
	
	# Credit score adjustments
	if credit_score >= 800:
		rate = base_rate - 2.5  # Excellent: 9.5%
	elif credit_score >= 750:
		rate = base_rate - 1.5  # Very Good: 10.5%
	elif credit_score >= 700:
		rate = base_rate - 0.5  # Good: 11.5%
	elif credit_score >= 650:
		rate = base_rate + 1.0  # Fair: 13%
	else:
		rate = base_rate + 3.0  # Poor: 15%
	
	# Loan amount adjustments
	if loan_amount >= 5000000:
		rate -= 0.5  # Large loans get better rates
	elif loan_amount >= 2000000:
		rate -= 0.25
	
	# Tenure adjustments
	if tenure_months >= 60:
		rate += 0.5  # Longer tenure = slightly higher rate
	
	return max(8.0, min(18.0, rate))  # Clamp between 8% and 18%


def generate_offers(customer: Dict, requested_amount: Optional[float] = None, tenure_months: Optional[int] = None) -> List[Dict]:
	"""Generate pre-approved loan offers for a customer."""
	credit_score = customer["credit_score"]
	pre_approved_limit = customer["pre_approved_limit"]
	salary = customer["salary"]
	
	# Determine loan amount
	if requested_amount:
		loan_amount = min(requested_amount, pre_approved_limit)
	else:
		loan_amount = pre_approved_limit * 0.8  # 80% of pre-approved limit
	
	# Determine tenure
	if not tenure_months:
		tenure_months = 60  # Default 5 years
	
	# Base interest rate
	base_rate = calculate_interest_rate(credit_score, loan_amount, tenure_months)
	
	offers = []
	
	# Offer 1: Standard Personal Loan
	offers.append({
		"offer_id": f"OFF-{customer['customer_id']}-001",
		"product_name": "Standard Personal Loan",
		"loan_amount": round(loan_amount, 2),
		"tenure_months": tenure_months,
		"interest_rate": round(base_rate, 2),
		"processing_fee_percent": 1.0,
		"processing_fee_amount": round(loan_amount * 0.01, 2),
		"emi": calculate_emi(loan_amount, base_rate, tenure_months),
		"eligibility": "Pre-approved",
		"features": [
			"Flexible repayment options",
			"No collateral required",
			"Quick disbursal"
		]
	})
	
	# Offer 2: Quick Loan (higher rate, faster approval)
	if loan_amount <= 500000:
		quick_amount = min(loan_amount, 500000)
		offers.append({
			"offer_id": f"OFF-{customer['customer_id']}-002",
			"product_name": "Quick Personal Loan",
			"loan_amount": round(quick_amount, 2),
			"tenure_months": min(tenure_months, 36),
			"interest_rate": round(base_rate + 2.0, 2),
			"processing_fee_percent": 1.5,
			"processing_fee_amount": round(quick_amount * 0.015, 2),
			"emi": calculate_emi(quick_amount, base_rate + 2.0, min(tenure_months, 36)),
			"eligibility": "Pre-approved",
			"features": [
				"Instant approval",
				"Same-day disbursal",
				"Minimal documentation"
			]
		})
	
	# Offer 3: Salary-linked Loan (better rate, lower amount)
	if credit_score >= 700:
		salary_linked_amount = min(loan_amount, salary * 10)
		offers.append({
			"offer_id": f"OFF-{customer['customer_id']}-003",
			"product_name": "Salary-linked Personal Loan",
			"loan_amount": round(salary_linked_amount, 2),
			"tenure_months": 48,
			"interest_rate": round(base_rate - 0.5, 2),
			"processing_fee_percent": 0.5,
			"processing_fee_amount": round(salary_linked_amount * 0.005, 2),
			"emi": calculate_emi(salary_linked_amount, base_rate - 0.5, 48),
			"eligibility": "Pre-approved",
			"features": [
				"Lower interest rate",
				"Salary account discount",
				"Flexible tenure"
			]
		})
	
	return offers


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
	"""Calculate EMI (Equated Monthly Installment)."""
	if tenure_months == 0 or annual_rate == 0:
		return 0.0
	monthly_rate = annual_rate / 12 / 100
	emi = principal * monthly_rate * (1 + monthly_rate) ** tenure_months / ((1 + monthly_rate) ** tenure_months - 1)
	return round(emi, 2)


@app.route('/health', methods=['GET'])
def health():
	"""Health check endpoint."""
	return jsonify({"status": "healthy", "service": "Offer Mart Server"})


@app.route('/offers', methods=['GET', 'POST'])
def get_offers():
	"""
	Get pre-approved loan offers.
	GET: ?phone=... or ?customer_id=...
	POST: { "phone": "...", "requested_amount": ..., "tenure_months": ... }
	"""
	if request.method == 'GET':
		phone = request.args.get('phone')
		customer_id = request.args.get('customer_id')
	else:
		data = request.get_json() or {}
		phone = data.get('phone')
		customer_id = data.get('customer_id')
		requested_amount = data.get('requested_amount')
		tenure_months = data.get('tenure_months')
	
	if not phone and not customer_id:
		return jsonify({"error": "Either 'phone' or 'customer_id' is required"}), 400
	
	customer = None
	if phone:
		normalized_phone = phone.strip().replace(" ", "").replace("-", "")
		customer = get_customer_by_phone(normalized_phone)
	elif customer_id:
		customer = get_customer_by_id(customer_id)
	
	if not customer:
		return jsonify({"error": "Customer not found"}), 404
	
	# Generate offers
	if request.method == 'POST':
		offers = generate_offers(customer, requested_amount, tenure_months)
	else:
		offers = generate_offers(customer)
	
	return jsonify({
		"customer_id": customer["customer_id"],
		"customer_name": customer["name"],
		"credit_score": customer["credit_score"],
		"pre_approved_limit": customer["pre_approved_limit"],
		"offers": offers,
		"generated_at": datetime.now().isoformat(),
		"valid_until": (datetime.now() + timedelta(days=90)).isoformat()
	})


@app.route('/offers/<offer_id>', methods=['GET'])
def get_offer_details(offer_id: str):
	"""Get details of a specific offer."""
	# Extract customer ID from offer ID (format: OFF-<CUSTOMER_ID>-001)
	parts = offer_id.split('-')
	if len(parts) >= 2:
		customer_id = parts[1]
		customer = get_customer_by_id(customer_id)
		if customer:
			offers = generate_offers(customer)
			for offer in offers:
				if offer["offer_id"] == offer_id:
					return jsonify(offer)
	
	return jsonify({"error": "Offer not found"}), 404


if __name__ == '__main__':
	from datetime import timedelta
	port = int(os.environ.get('PORT', 5003))
	print(f"Offer Mart Server starting on http://localhost:{port}")
	print(f"Available endpoints:")
	print(f"  GET  /health")
	print(f"  GET  /offers?phone=... or ?customer_id=...")
	print(f"  POST /offers")
	print(f"  GET  /offers/<offer_id>")
	app.run(host='0.0.0.0', port=port, debug=True)

