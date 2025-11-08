"""
Example usage of the hierarchical agentic RAG orchestration system.
"""

from .graph import get_workflow_app
from .types import LoanProcessState


def example_loan_application():
	"""Example: Process a loan application through the hierarchical agent system."""
	
	# Initialize state
	initial_state: LoanProcessState = {
		"query": "I want to apply for a home loan",
		"user_input": "I need a home loan of 30 lakhs",
		"user_name": "Rajesh Kumar",
		"phone": "9876543210",
		"email": "rajesh.kumar@example.com",
		"address": "123 Main Street, Mumbai, Maharashtra 400001",
		"loan_amount": 3000000.0,
		"tenure_months": 240,  # 20 years
		"salary": 150000.0,  # Monthly salary
		"messages": [],
		"rag_context": {},
		"current_agent": None,
		"next_agent": None,
		"agent_chain": [],
		"documents_uploaded": True,
		"otp_verified": True,
	}
	
	# Get workflow app
	app = get_workflow_app()
	
	# Execute workflow
	if hasattr(app, 'invoke'):
		# LangGraph app
		print("Executing LangGraph workflow...")
		final_state = app.invoke(initial_state)
	else:
		# Simple workflow function
		print("Executing simple workflow...")
		final_state = app(initial_state)
	
	# Print results
	print("\n=== Workflow Execution Summary ===")
	print(f"Agent Chain: {final_state.get('agent_chain', [])}")
	print(f"\nMessages:")
	for msg in final_state.get("messages", []):
		print(f"  - {msg}")
	
	print(f"\nResult: {final_state.get('result', 'N/A')}")
	
	if final_state.get("underwriting_decision"):
		decision = final_state["underwriting_decision"]
		print(f"\nUnderwriting Decision:")
		print(f"  Approved: {decision.get('approved', False)}")
		print(f"  Amount: ₹{decision.get('approved_amount', 0):,.2f}")
		print(f"  Credit Score: {decision.get('credit_score', 0)}/900")
	
	if final_state.get("sanction_letter_path"):
		print(f"\nSanction Letter: {final_state['sanction_letter_path']}")
	
	return final_state


if __name__ == "__main__":
	example_loan_application()

