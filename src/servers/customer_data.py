"""
Synthetic Customer Data Generator
Generates realistic dummy data for at least 10 customers with:
- Name, age, city
- Current loan details
- Credit score
- Pre-approved personal loan limit
"""

from __future__ import annotations

from typing import Dict, List
import random
import hashlib


# Indian cities
CITIES = [
	"Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
	"Kolkata", "Pune", "Ahmedabad", "Jaipur", "Surat"
]

# Indian first names
FIRST_NAMES = [
	"Rajesh", "Priya", "Amit", "Sneha", "Vikram",
	"Anita", "Rahul", "Pooja", "Suresh", "Kavita",
	"Arjun", "Divya", "Manoj", "Swati", "Kiran"
]

# Indian last names
LAST_NAMES = [
	"Kumar", "Sharma", "Patel", "Singh", "Reddy",
	"Gupta", "Verma", "Mehta", "Joshi", "Malhotra",
	"Shah", "Rao", "Iyer", "Nair", "Desai"
]


def generate_customer_id(phone: str) -> str:
	"""Generate deterministic customer ID from phone number."""
	return hashlib.md5(phone.encode()).hexdigest()[:8].upper()


def calculate_credit_score(phone: str, age: int, salary: float) -> int:
	"""
	Calculate deterministic credit score based on customer attributes.
	Ensures same customer always gets same score.
	"""
	# Use phone number as seed for consistency
	random.seed(hash(phone) % 10000)
	base_score = 650 + (hash(phone) % 200)  # Range: 650-850
	
	# Age factor: older customers tend to have better credit
	if age >= 40:
		base_score += 30
	elif age >= 30:
		base_score += 15
	
	# Salary factor: higher salary = better credit
	if salary >= 200000:
		base_score += 40
	elif salary >= 100000:
		base_score += 20
	elif salary >= 50000:
		base_score += 10
	
	# Ensure score is within valid range
	return max(300, min(900, base_score))


def calculate_pre_approved_limit(salary: float, credit_score: int, age: int) -> float:
	"""Calculate pre-approved personal loan limit."""
	annual_salary = salary * 12
	base_multiplier = 8.0
	
	# Credit score adjustments
	if credit_score >= 800:
		multiplier = base_multiplier * 1.3
	elif credit_score >= 750:
		multiplier = base_multiplier * 1.15
	elif credit_score >= 700:
		multiplier = base_multiplier
	elif credit_score >= 650:
		multiplier = base_multiplier * 0.75
	else:
		multiplier = base_multiplier * 0.5
	
	# Age factor: older customers get slightly higher limits
	if age >= 45:
		multiplier *= 1.1
	elif age >= 35:
		multiplier *= 1.05
	
	pre_approved_limit = annual_salary * multiplier
	return round(pre_approved_limit, 2)


def generate_phone_number(index: int) -> str:
	"""Generate phone number starting with 98765."""
	return f"98765{index:05d}"


def generate_email(first_name: str, last_name: str) -> str:
	"""Generate email address."""
	return f"{first_name.lower()}.{last_name.lower()}@example.com"


def generate_current_loans(credit_score: int, salary: float) -> List[Dict]:
	"""Generate current loan details based on credit profile."""
	loans = []
	
	# Higher credit score = more likely to have loans, but manageable
	if credit_score >= 750 and random.random() > 0.3:
		# Home loan
		loans.append({
			"type": "Home Loan",
			"principal": round(salary * 12 * random.uniform(5, 8), 2),
			"outstanding": round(salary * 12 * random.uniform(2, 5), 2),
			"emi": round(salary * random.uniform(0.25, 0.35), 2),
			"tenure_remaining_months": random.randint(60, 240),
			"interest_rate": round(random.uniform(7.5, 9.5), 2),
			"status": "Active"
		})
	
	if credit_score >= 700 and random.random() > 0.5:
		# Personal loan
		loans.append({
			"type": "Personal Loan",
			"principal": round(salary * random.uniform(3, 6), 2),
			"outstanding": round(salary * random.uniform(1, 3), 2),
			"emi": round(salary * random.uniform(0.15, 0.25), 2),
			"tenure_remaining_months": random.randint(12, 60),
			"interest_rate": round(random.uniform(11, 15), 2),
			"status": "Active"
		})
	
	if credit_score >= 650 and random.random() > 0.7:
		# Car loan
		loans.append({
			"type": "Car Loan",
			"principal": round(salary * random.uniform(2, 4), 2),
			"outstanding": round(salary * random.uniform(0.5, 2), 2),
			"emi": round(salary * random.uniform(0.10, 0.20), 2),
			"tenure_remaining_months": random.randint(24, 60),
			"interest_rate": round(random.uniform(8.5, 12), 2),
			"status": "Active"
		})
	
	return loans


def generate_customer(index: int) -> Dict:
	"""Generate a single customer with all details."""
	first_name = random.choice(FIRST_NAMES)
	last_name = random.choice(LAST_NAMES)
	full_name = f"{first_name} {last_name}"
	phone = generate_phone_number(index)
	city = random.choice(CITIES)
	age = random.randint(25, 55)
	salary = random.choice([50000, 75000, 100000, 125000, 150000, 200000, 250000])
	
	# Calculate derived attributes
	credit_score = calculate_credit_score(phone, age, salary)
	pre_approved_limit = calculate_pre_approved_limit(salary, credit_score, age)
	current_loans = generate_current_loans(credit_score, salary)
	
	customer = {
		"customer_id": generate_customer_id(phone),
		"name": full_name,
		"first_name": first_name,
		"last_name": last_name,
		"age": age,
		"city": city,
		"phone": phone,
		"email": generate_email(first_name, last_name),
		"salary": salary,
		"credit_score": credit_score,
		"pre_approved_limit": pre_approved_limit,
		"current_loans": current_loans,
		"total_outstanding_loans": sum(loan["outstanding"] for loan in current_loans),
		"total_monthly_emi": sum(loan["emi"] for loan in current_loans),
		"address": f"{random.randint(1, 999)} {random.choice(['Main Street', 'Park Avenue', 'MG Road', 'Church Street', 'Market Road'])}, {city}"
	}
	
	return customer


def generate_all_customers(count: int = 15) -> List[Dict]:
	"""Generate multiple customers."""
	customers = []
	for i in range(1, count + 1):
		customers.append(generate_customer(i))
	return customers


# Generate 15 customers by default
SYNTHETIC_CUSTOMERS = generate_all_customers(15)


def get_customer_by_phone(phone: str) -> Dict | None:
	"""Get customer by phone number."""
	normalized_phone = phone.strip().replace(" ", "").replace("-", "")
	for customer in SYNTHETIC_CUSTOMERS:
		if customer["phone"] == normalized_phone:
			return customer.copy()
	return None


def get_customer_by_id(customer_id: str) -> Dict | None:
	"""Get customer by customer ID."""
	for customer in SYNTHETIC_CUSTOMERS:
		if customer["customer_id"] == customer_id:
			return customer.copy()
	return None


def get_all_customers() -> List[Dict]:
	"""Get all customers."""
	return [customer.copy() for customer in SYNTHETIC_CUSTOMERS]


if __name__ == "__main__":
	# Print all customers
	print("=" * 80)
	print("SYNTHETIC CUSTOMER DATA")
	print("=" * 80)
	
	for customer in SYNTHETIC_CUSTOMERS:
		print(f"\nCustomer ID: {customer['customer_id']}")
		print(f"Name: {customer['name']}")
		print(f"Age: {customer['age']}, City: {customer['city']}")
		print(f"Phone: {customer['phone']}, Email: {customer['email']}")
		print(f"Salary: ₹{customer['salary']:,.2f}/month")
		print(f"Credit Score: {customer['credit_score']}/900")
		print(f"Pre-approved Limit: ₹{customer['pre_approved_limit']:,.2f}")
		print(f"Current Loans: {len(customer['current_loans'])}")
		if customer['current_loans']:
			for loan in customer['current_loans']:
				print(f"  - {loan['type']}: Outstanding ₹{loan['outstanding']:,.2f}, EMI ₹{loan['emi']:,.2f}")
		print("-" * 80)

