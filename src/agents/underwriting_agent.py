from __future__ import annotations

from typing import Dict, List

from .types import LoanProcessState
from .utils import fetch_credit_score_from_bureau, calculate_pre_approved_limit
from .rag_utils import retrieve_agent_context


NODE_NAME = "underwriting_agent"


def get_node_name() -> str:
	return NODE_NAME


def node(state: LoanProcessState) -> LoanProcessState:
	"""
	Underwriting Agent:
	- Fetches credit score (out of 900) from mock credit bureau API
	- Validates eligibility using RAG-enhanced knowledge:
	  - If loan amount ≤ pre-approved limit, approve instantly
	  - If ≤ 2× pre-approved limit, request salary slip upload. 
	    Approve only if expected EMI ≤ 50% of salary
	  - Reject if > 2× pre-approved limit or credit score < 700
	"""
	messages: List[str] = state.get("messages", []) or []
	
	# Update current agent
	state["current_agent"] = NODE_NAME
	
	# Retrieve RAG context for underwriting decision
	loan_amount = state.get("loan_amount") or 0.0
	salary = state.get("salary") or 0.0
	rag_query = f"credit score eligibility underwriting approval pre-approved limit EMI affordability {loan_amount} {salary}"
	rag_context = retrieve_agent_context(NODE_NAME, rag_query, k=4)
	
	# Store RAG context in state
	if state.get("rag_context") is None:
		state["rag_context"] = {}
	state["rag_context"][NODE_NAME] = rag_context
	
	messages.append(f"Underwriting Agent: Retrieved relevant knowledge context using RAG.")
	
	# Get required data from state
	phone = state.get("phone") or ""
	expected_emi = state.get("expected_emi") or 0.0
	salary_slip_uploaded = state.get("documents_uploaded", False)
	
	# Fetch credit score from mock credit bureau API
	credit_score = fetch_credit_score_from_bureau(phone, state.get("user_name"))
	state["credit_score"] = credit_score
	
	messages.append(
		f"Underwriting Agent: Fetched credit score from bureau: {credit_score}/900"
	)
	
	# Calculate pre-approved limit based on salary and credit score
	if salary > 0:
		pre_approved_limit = calculate_pre_approved_limit(salary, credit_score)
		state["pre_approved_limit"] = pre_approved_limit
		messages.append(
			f"Underwriting Agent: Calculated pre-approved limit: ₹{pre_approved_limit:,.2f}"
		)
	else:
		pre_approved_limit = 0.0
		messages.append("Underwriting Agent: Salary not provided. Cannot calculate pre-approved limit.")
	
	# Eligibility validation rules
	approved = False
	approval_reason = ""
	rejection_reason = ""
	approved_amount = 0.0
	interest_rate = state.get("interest_rate") or 8.5
	
	# Rule 1: Reject if credit score < 700
	if credit_score < 700:
		approved = False
		rejection_reason = f"Credit score {credit_score} is below minimum threshold of 700"
		messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
	
	# Rule 2: If loan amount > 2× pre-approved limit, reject
	elif pre_approved_limit > 0 and loan_amount > 2 * pre_approved_limit:
		approved = False
		rejection_reason = (
			f"Loan amount ₹{loan_amount:,.2f} exceeds 2× pre-approved limit "
			f"(₹{2 * pre_approved_limit:,.2f})"
		)
		messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
	
	# Rule 3: If loan amount ≤ pre-approved limit, approve instantly
	elif pre_approved_limit > 0 and loan_amount <= pre_approved_limit:
		approved = True
		approved_amount = loan_amount
		approval_reason = "Loan amount within pre-approved limit - instant approval"
		messages.append(f"Underwriting Agent: APPROVED - {approval_reason}")
	
	# Rule 4: If loan amount ≤ 2× pre-approved limit, check EMI vs salary
	elif pre_approved_limit > 0 and loan_amount <= 2 * pre_approved_limit:
		if not salary_slip_uploaded:
			approved = False
			rejection_reason = "Salary slip upload required for loan amount above pre-approved limit"
			messages.append(f"Underwriting Agent: PENDING - {rejection_reason}")
		elif salary > 0 and expected_emi > 0:
			# Approve only if expected EMI ≤ 50% of salary
			if expected_emi <= 0.5 * salary:
				approved = True
				approved_amount = loan_amount
				approval_reason = (
					f"Loan approved - EMI (₹{expected_emi:,.2f}) ≤ 50% of salary "
					f"(₹{salary:,.2f})"
				)
				messages.append(f"Underwriting Agent: APPROVED - {approval_reason}")
			else:
				approved = False
				rejection_reason = (
					f"EMI (₹{expected_emi:,.2f}) exceeds 50% of salary (₹{salary:,.2f})"
				)
				messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
		else:
			approved = False
			rejection_reason = "Unable to verify EMI affordability - salary or EMI data missing"
			messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
	
	# Fallback: If no pre-approved limit calculated, use basic validation
	else:
		if credit_score >= 700 and expected_emi > 0 and salary > 0:
			if expected_emi <= 0.5 * salary:
				approved = True
				approved_amount = loan_amount
				approval_reason = "Approved based on credit score and EMI affordability"
				messages.append(f"Underwriting Agent: APPROVED - {approval_reason}")
			else:
				approved = False
				rejection_reason = "EMI exceeds 50% of salary"
				messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
		else:
			approved = False
			rejection_reason = "Insufficient data for underwriting decision"
			messages.append(f"Underwriting Agent: REJECTED - {rejection_reason}")
	
	# Store underwriting decision
	underwriting_decision: Dict = {
		"approved": approved,
		"approved_amount": approved_amount,
		"requested_amount": loan_amount,
		"interest_rate": interest_rate,
		"credit_score": credit_score,
		"pre_approved_limit": pre_approved_limit,
		"expected_emi": expected_emi,
		"salary": salary,
		"approval_reason": approval_reason if approved else None,
		"rejection_reason": rejection_reason if not approved else None,
	}
	
	state["underwriting_decision"] = underwriting_decision
	state["messages"] = messages
	
	return state


