"""
Credit Bureau API - Mock API to fetch credit scores
Provides endpoints to retrieve credit scores and credit history.
"""

from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS
from typing import Dict, Optional
import sys
import os
import random
import hashlib
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servers.customer_data import get_customer_by_phone, get_customer_by_id

app = Flask(__name__)
CORS(app)


def generate_credit_score(phone: str, name: Optional[str] = None, age: Optional[int] = None, salary: Optional[float] = None) -> int:
	"""Generate deterministic credit score."""
	# Check if customer exists in our database
	customer = get_customer_by_phone(phone)
	if customer:
		return customer["credit_score"]
	
	# Generate score based on phone hash for consistency
	random.seed(hash(phone) % 10000)
	base_score = 650 + (hash(phone) % 200)  # Range: 650-850
	
	# Adjust based on additional factors
	if age and age >= 40:
		base_score += 30
	elif age and age >= 30:
		base_score += 15
	
	if salary and salary >= 200000:
		base_score += 40
	elif salary and salary >= 100000:
		base_score += 20
	
	return max(300, min(900, base_score))


def generate_credit_history(phone: str, credit_score: int) -> Dict:
	"""Generate credit history details."""
	random.seed(hash(phone) % 1000)
	
	# Determine tier
	if credit_score >= 750:
		tier = "Excellent"
		delinquencies = random.randint(0, 1)
		open_accounts = random.randint(3, 8)
	elif credit_score >= 700:
		tier = "Good"
		delinquencies = random.randint(0, 2)
		open_accounts = random.randint(2, 6)
	elif credit_score >= 650:
		tier = "Fair"
		delinquencies = random.randint(1, 3)
		open_accounts = random.randint(1, 4)
	else:
		tier = "Poor"
		delinquencies = random.randint(2, 5)
		open_accounts = random.randint(0, 3)
	
	return {
		"tier": tier,
		"delinquencies_last_2_years": delinquencies,
		"total_open_accounts": open_accounts,
		"oldest_account_age_months": random.randint(12, 120),
		"total_credit_limit": credit_score * 1000,  # Mock calculation
		"utilization_percentage": random.randint(10, 80),
		"hard_inquiries_last_12_months": random.randint(0, 5)
	}


@app.route('/health', methods=['GET'])
def health():
	"""Health check endpoint."""
	return jsonify({"status": "healthy", "service": "Credit Bureau API"})


@app.route('/credit/score', methods=['GET'])
def get_credit_score():
	"""
	Get credit score by phone or customer ID.
	Query params: ?phone=... or ?customer_id=...
	"""
	phone = request.args.get('phone')
	customer_id = request.args.get('customer_id')
	
	if not phone and not customer_id:
		return jsonify({"error": "Either 'phone' or 'customer_id' parameter is required"}), 400
	
	customer = None
	if phone:
		normalized_phone = phone.strip().replace(" ", "").replace("-", "")
		customer = get_customer_by_phone(normalized_phone)
	elif customer_id:
		customer = get_customer_by_id(customer_id)
	
	if customer:
		credit_score = customer["credit_score"]
		credit_history = generate_credit_history(customer["phone"], credit_score)
	else:
		# Generate score for unknown customer
		credit_score = generate_credit_score(phone or "", None, None, None)
		credit_history = generate_credit_history(phone or customer_id or "", credit_score)
	
	response = {
		"credit_score": credit_score,
		"max_score": 900,
		"bureau": "Mock Credit Bureau",
		"fetched_at": datetime.now().isoformat(),
		"history": credit_history
	}
	
	if customer:
		response["customer_id"] = customer["customer_id"]
		response["customer_name"] = customer["name"]
	
	return jsonify(response)


@app.route('/credit/history', methods=['GET'])
def get_credit_history():
	"""
	Get detailed credit history.
	Query params: ?phone=... or ?customer_id=...
	"""
	phone = request.args.get('phone')
	customer_id = request.args.get('customer_id')
	
	if not phone and not customer_id:
		return jsonify({"error": "Either 'phone' or 'customer_id' parameter is required"}), 400
	
	customer = None
	if phone:
		customer = get_customer_by_phone(phone)
	elif customer_id:
		customer = get_customer_by_id(customer_id)
	
	if not customer:
		return jsonify({"error": "Customer not found"}), 404
	
	credit_score = customer["credit_score"]
	credit_history = generate_credit_history(customer["phone"], credit_score)
	
	return jsonify({
		"customer_id": customer["customer_id"],
		"customer_name": customer["name"],
		"credit_score": credit_score,
		"credit_history": credit_history,
		"fetched_at": datetime.now().isoformat()
	})


@app.route('/credit/batch', methods=['POST'])
def get_batch_credit_scores():
	"""
	Get credit scores for multiple customers.
	Body: { "phones": ["...", "..."], "customer_ids": ["...", "..."] }
	"""
	data = request.get_json() or {}
	phones = data.get("phones", [])
	customer_ids = data.get("customer_ids", [])
	
	results = []
	
	for phone in phones:
		customer = get_customer_by_phone(phone)
		if customer:
			results.append({
				"phone": phone,
				"customer_id": customer["customer_id"],
				"credit_score": customer["credit_score"]
			})
	
	for customer_id in customer_ids:
		customer = get_customer_by_id(customer_id)
		if customer:
			results.append({
				"customer_id": customer_id,
				"phone": customer["phone"],
				"credit_score": customer["credit_score"]
			})
	
	return jsonify({"results": results, "count": len(results)})


if __name__ == '__main__':
	port = int(os.environ.get('PORT', 5002))
	print(f"Credit Bureau API starting on http://localhost:{port}")
	print(f"Available endpoints:")
	print(f"  GET  /health")
	print(f"  GET  /credit/score?phone=... or ?customer_id=...")
	print(f"  GET  /credit/history?phone=... or ?customer_id=...")
	print(f"  POST /credit/batch")
	app.run(host='0.0.0.0', port=port, debug=True)

