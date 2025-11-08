from __future__ import annotations

from typing import Dict, List

from .types import LoanProcessState
from .rag_utils import retrieve_agent_context


NODE_NAME = "sales_agent"


def get_node_name() -> str:
	return NODE_NAME


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
	"""Calculate EMI (Equated Monthly Installment)."""
	if tenure_months == 0 or annual_rate == 0:
		return 0.0
	monthly_rate = annual_rate / 12 / 100
	emi = principal * monthly_rate * (1 + monthly_rate) ** tenure_months / ((1 + monthly_rate) ** tenure_months - 1)
	return round(emi, 2)


def negotiate_interest_rate(base_rate: float, loan_amount: float, credit_score: int | None) -> float:
	"""
	Negotiate interest rate based on loan amount and credit score.
	Higher amounts and better credit scores get better rates.
	"""
	rate = base_rate
	
	if credit_score and credit_score >= 750:
		rate -= 0.5  # 0.5% reduction for excellent credit
	elif credit_score and credit_score >= 700:
		rate -= 0.25  # 0.25% reduction for good credit
	
	if loan_amount >= 5000000:
		rate -= 0.25  # 0.25% reduction for large loans
	elif loan_amount >= 3000000:
		rate -= 0.15  # 0.15% reduction for medium-large loans
	
	return max(7.0, rate)  # Minimum rate of 7%


def node(state: LoanProcessState) -> LoanProcessState:
	"""
	Sales Agent: Negotiates loan terms, discusses customer needs,
	amount, tenure and interest rates using RAG-enhanced knowledge.
	"""
	messages: List[str] = state.get("messages", []) or []
	
	# Update current agent
	state["current_agent"] = NODE_NAME
	
	# Retrieve RAG context based on query
	user_query = state.get("query", "") or state.get("user_input", "") or ""
	rag_query = f"loan terms negotiation interest rate tenure EMI {user_query}"
	rag_context = retrieve_agent_context(NODE_NAME, rag_query, k=3)
	
	# Store RAG context in state
	if state.get("rag_context") is None:
		state["rag_context"] = {}
	state["rag_context"][NODE_NAME] = rag_context
	
	messages.append(f"Sales Agent: Retrieved relevant knowledge context using RAG.")
	
	# Get loan details from state or use defaults
	loan_amount = state.get("loan_amount") or 0.0
	tenure_months = state.get("tenure_months") or 240  # Default 20 years
	salary = state.get("salary") or 0.0
	credit_score = state.get("credit_score")
	
	# Base interest rate (can be adjusted based on negotiation)
	base_rate = 8.5
	interest_rate = negotiate_interest_rate(base_rate, loan_amount, credit_score)
	
	# Calculate EMI
	emi = calculate_emi(loan_amount, interest_rate, tenure_months) if loan_amount > 0 else 0.0
	
	messages.append(
		f"Sales Agent: Negotiating loan terms - "
		f"Amount: ₹{loan_amount:,.0f}, Tenure: {tenure_months} months, "
		f"Interest Rate: {interest_rate:.2f}%, EMI: ₹{emi:,.2f}"
	)
	
	# If customer has specific requirements, adjust terms
	if loan_amount > 0 and tenure_months > 0:
		messages.append(
			"Sales Agent: Discussed customer needs and finalized loan terms."
		)
	
	# Store sales data
	sales_data: Dict = {
		"lead_captured": True,
		"product": "Home Loan",
		"requested_amount": loan_amount,
		"negotiated_amount": loan_amount,
		"tenure_months": tenure_months,
		"interest_rate": interest_rate,
		"emi": emi,
		"base_rate": base_rate,
		"salary": salary,
	}
	
	state["sales_data"] = sales_data
	state["interest_rate"] = interest_rate
	state["expected_emi"] = emi
	state["tenure_months"] = tenure_months
	state["messages"] = messages
	
	return state


