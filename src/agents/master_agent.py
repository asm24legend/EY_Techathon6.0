from __future__ import annotations
from typing import List, Literal

from .types import LoanProcessState
from .rag_utils import retrieve_agent_context


NODE_NAME = "master_agent"


def get_node_name() -> str:
	return NODE_NAME


def should_route_to_agent(state: LoanProcessState, agent_name: str) -> bool:
	"""
	Determine if we should route to a specific agent based on workflow state.
	This implements hierarchical orchestration logic.
	"""
	# Initialize agent chain if not present
	if state.get("agent_chain") is None:
		state["agent_chain"] = []
	
	# Check if agent already executed
	if agent_name in state["agent_chain"]:
		return False
	
	# Routing logic for each agent
	if agent_name == "sales_agent":
		# Route to sales agent if we have basic info but need loan terms negotiation
		return (
			state.get("user_name") is not None
			and state.get("phone") is not None
			and state.get("loan_amount") is not None
			and state.get("sales_data") is None
		)
	
	elif agent_name == "verification_agent":
		# Route to verification agent if we have phone but haven't verified
		return (
			state.get("phone") is not None
			and (
				state.get("verification_data") is None
				or not state.get("verification_data", {}).get("kyc_verified", False)
			)
		)
	
	elif agent_name == "underwriting_agent":
		# Route to underwriting after verification and sales
		return (
			state.get("verification_data") is not None
			and state.get("verification_data", {}).get("kyc_verified", False)
			and state.get("sales_data") is not None
			and state.get("underwriting_decision") is None
		)
	
	elif agent_name == "sanction_letter_agent":
		# Route to sanction letter generator only if approved
		decision = state.get("underwriting_decision", {}) or {}
		return (
			decision.get("approved", False)
			and state.get("sanction_letter") is None
		)
	
	return False


def determine_next_agent(state: LoanProcessState) -> str | None:
	"""
	Hierarchical orchestration: Master agent decides which worker agent to invoke next.
	Returns agent name or None if workflow is complete.
	"""
	# Order of agent execution in workflow
	agent_workflow = [
		"verification_agent",  # First verify KYC
		"sales_agent",          # Then negotiate terms
		"underwriting_agent",   # Then assess eligibility
		"sanction_letter_agent" # Finally generate letter if approved
	]
	
	# Check each agent in workflow order
	for agent_name in agent_workflow:
		if should_route_to_agent(state, agent_name):
			return agent_name
	
	return None


def node(state: LoanProcessState) -> LoanProcessState:
	"""
	Master Agent with Hierarchical RAG Orchestration:
	- Uses RAG to understand workflow and routing decisions
	- Orchestrates worker agents (Sales, Verification, Underwriting, Sanction)
	- Routes based on workflow state and agent dependencies
	- Maintains agent chain for execution tracking
	"""
	messages: List[str] = state.get("messages", []) or []
	
	# Update current agent
	state["current_agent"] = NODE_NAME
	
	# Retrieve RAG context for orchestration (could use a master knowledge base)
	user_query = state.get("query", "") or state.get("user_input", "") or ""
	rag_query = f"loan processing workflow orchestration agent routing {user_query}"
	
	# Use a combined context from all agent knowledge bases for master agent
	# In a real implementation, you might have a separate master knowledge base
	messages.append("Master Agent: Using hierarchical RAG orchestration to route workflow.")
	
	# Initialize agent chain if not present
	if state.get("agent_chain") is None:
		state["agent_chain"] = []
		messages.append("Master Agent: Initializing agent workflow chain.")
	
	# Determine next agent to invoke
	next_agent = determine_next_agent(state)
	
	if next_agent:
		messages.append(f"Master Agent: Routing to {next_agent} for processing.")
		state["next_agent"] = next_agent
		state["next_action"] = f"route_to_{next_agent}"
		
		# Add to agent chain
		if next_agent not in state["agent_chain"]:
			state["agent_chain"].append(next_agent)
	else:
		# No next agent to route to - check completion status
		decision = state.get("underwriting_decision", {}) or {}
		
		if decision:
			# Underwriting decision exists
			if decision.get("approved", False):
				if state.get("sanction_letter"):
					# Complete: approved and letter generated
					messages.append("Master Agent: Workflow complete - sanction letter generated.")
					state["next_action"] = "complete"
					state["result"] = "Loan application processed successfully. Sanction letter generated."
				else:
					# Need to generate sanction letter
					messages.append("Master Agent: Routing to sanction letter agent.")
					state["next_agent"] = "sanction_letter_agent"
					state["next_action"] = "route_to_sanction_letter_agent"
					if "sanction_letter_agent" not in state.get("agent_chain", []):
						state["agent_chain"].append("sanction_letter_agent")
			else:
				# Complete: rejected
				messages.append("Master Agent: Workflow complete - loan rejected.")
				state["next_action"] = "complete"
				state["result"] = f"Loan application rejected. Reason: {decision.get('rejection_reason', 'Not specified')}"
		else:
			# Check what's missing
			if not state.get("verification_data"):
				messages.append("Master Agent: Verification data missing. Workflow cannot proceed.")
				state["next_action"] = "complete"
				state["result"] = "Workflow incomplete: Verification required"
			elif not state.get("sales_data"):
				messages.append("Master Agent: Sales data missing. Workflow cannot proceed.")
				state["next_action"] = "complete"
				state["result"] = "Workflow incomplete: Sales negotiation required"
			else:
				# Should have been routed to underwriting, mark as complete
				messages.append("Master Agent: All required agents processed. Workflow complete.")
				state["next_action"] = "complete"
				state["result"] = "Workflow processed. Check results above."
	
	state["messages"] = messages
	return state



