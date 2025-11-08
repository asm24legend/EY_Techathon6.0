"""
CRM Server - Mock API for Customer KYC Data
Provides endpoints to fetch and verify customer KYC information.
"""

from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS
from typing import Dict, Optional
import sys
import os

# Add parent directory to path to import customer_data
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servers.customer_data import (
	get_customer_by_phone,
	get_customer_by_id,
	get_all_customers,
	SYNTHETIC_CUSTOMERS
)

app = Flask(__name__)
CORS(app)


def normalize_phone(phone: str) -> str:
	"""Normalize phone number."""
	return phone.strip().replace(" ", "").replace("-", "").replace("+", "")


@app.route('/health', methods=['GET'])
def health():
	"""Health check endpoint."""
	return jsonify({"status": "healthy", "service": "CRM Server"})


@app.route('/customers', methods=['GET'])
def get_customers():
	"""Get all customers."""
	customers = get_all_customers()
	# Return only KYC-relevant fields
	kyc_data = []
	for customer in customers:
		kyc_data.append({
			"customer_id": customer["customer_id"],
			"name": customer["name"],
			"phone": customer["phone"],
			"email": customer["email"],
			"address": customer["address"],
			"city": customer["city"],
			"age": customer["age"]
		})
	return jsonify({"customers": kyc_data, "count": len(kyc_data)})


@app.route('/customers/<customer_id>', methods=['GET'])
def get_customer(customer_id: str):
	"""Get customer by ID."""
	customer = get_customer_by_id(customer_id)
	if not customer:
		return jsonify({"error": "Customer not found"}), 404
	
	return jsonify({
		"customer_id": customer["customer_id"],
		"name": customer["name"],
		"phone": customer["phone"],
		"email": customer["email"],
		"address": customer["address"],
		"city": customer["city"],
		"age": customer["age"]
	})


@app.route('/kyc/verify', methods=['POST'])
def verify_kyc():
	"""
	Verify KYC details.
	Expected body: { "phone": "...", "address": "..." (optional) }
	"""
	data = request.get_json() or {}
	phone = data.get("phone")
	
	if not phone:
		return jsonify({"error": "Phone number is required"}), 400
	
	normalized_phone = normalize_phone(phone)
	customer = get_customer_by_phone(normalized_phone)
	
	if not customer:
		return jsonify({
			"verified": False,
			"phone_verified": False,
			"address_verified": False,
			"error": "Customer not found in CRM"
		}), 404
	
	# Verify phone
	phone_verified = customer["phone"] == normalized_phone
	
	# Verify address if provided
	address_verified = False
	provided_address = data.get("address", "").strip().lower()
	if provided_address:
		crm_address = customer["address"].strip().lower()
		# Simple matching (in real scenario, use more sophisticated matching)
		address_verified = (
			crm_address == provided_address
			or provided_address in crm_address
			or crm_address in provided_address
		)
	else:
		# If address not provided, consider it verified (just phone check)
		address_verified = True
	
	result = {
		"verified": phone_verified and address_verified,
		"phone_verified": phone_verified,
		"address_verified": address_verified,
		"customer_id": customer["customer_id"],
		"crm_name": customer["name"],
		"crm_address": customer["address"],
		"crm_email": customer["email"],
		"crm_city": customer["city"]
	}
	
	return jsonify(result)


@app.route('/kyc/phone/<phone>', methods=['GET'])
def get_kyc_by_phone(phone: str):
	"""Get KYC data by phone number."""
	normalized_phone = normalize_phone(phone)
	customer = get_customer_by_phone(normalized_phone)
	
	if not customer:
		return jsonify({"error": "Customer not found"}), 404
	
	return jsonify({
		"customer_id": customer["customer_id"],
		"name": customer["name"],
		"phone": customer["phone"],
		"email": customer["email"],
		"address": customer["address"],
		"city": customer["city"],
		"age": customer["age"]
	})


if __name__ == '__main__':
	port = int(os.environ.get('PORT', 5001))
	print(f"CRM Server starting on http://localhost:{port}")
	print(f"Available endpoints:")
	print(f"  GET  /health")
	print(f"  GET  /customers")
	print(f"  GET  /customers/<customer_id>")
	print(f"  GET  /kyc/phone/<phone>")
	print(f"  POST /kyc/verify")
	app.run(host='0.0.0.0', port=port, debug=True)

