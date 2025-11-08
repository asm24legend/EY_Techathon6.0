from __future__ import annotations

from typing import Dict, List, Optional, TypedDict


class LoanProcessState(TypedDict, total=False):
	# User input fields
	query: str
	user_input: Optional[str]
	user_name: Optional[str]
	phone: Optional[str]
	email: Optional[str]
	address: Optional[str]
	current_step: Optional[str]
	next_action: Optional[str]
	otp_verified: Optional[bool]
	documents_uploaded: Optional[bool]
	eligibility: Optional[Dict]
	
	# Loan details
	loan_amount: Optional[float]
	tenure_months: Optional[int]
	interest_rate: Optional[float]
	salary: Optional[float]
	pre_approved_limit: Optional[float]
	expected_emi: Optional[float]
	
	# Messages and outputs
	messages: List[str]
	
	# RAG context for hierarchical orchestration
	rag_context: Optional[Dict[str, str]]  # Context retrieved by each agent
	current_agent: Optional[str]  # Current agent processing
	next_agent: Optional[str]  # Next agent to route to
	agent_chain: Optional[List[str]]  # Sequence of agents in workflow
	
	# Agent outputs
	sales_data: Optional[Dict]
	verification_data: Optional[Dict]
	credit_score: Optional[int]
	underwriting_decision: Optional[Dict]
	sanction_letter_path: Optional[str]  # PDF file path
	sanction_letter: Optional[str]  # Text content
	
	# Final consolidated result
	result: Optional[str]


