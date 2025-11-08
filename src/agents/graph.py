from __future__ import annotations

from typing import Literal

try:
	from langgraph.graph import StateGraph, END
	LANGGRAPH_AVAILABLE = True
except ImportError:
	LANGGRAPH_AVAILABLE = False

from .types import LoanProcessState
from .master_agent import node as master_agent_node, get_node_name as get_master_node_name
from .sales_agent import node as sales_agent_node, get_node_name as get_sales_node_name
from .verification_agent import node as verification_agent_node, get_node_name as get_verification_node_name
from .underwriting_agent import node as underwriting_agent_node, get_node_name as get_underwriting_node_name
from .sanction_letter_agent import node as sanction_letter_agent_node, get_node_name as get_sanction_node_name


def route_to_agent(state: LoanProcessState) -> Literal["verification_agent", "sales_agent", "underwriting_agent", "sanction_letter_agent", "__end__"]:
	"""
	Routing function for hierarchical orchestration.
	Master agent determines which worker agent to invoke next.
	"""
	next_agent = state.get("next_agent")
	next_action = state.get("next_action", "")
	
	# If workflow is complete, end
	if next_action == "complete":
		return "__end__"
	
	# Check if all agents have completed
	agent_chain = state.get("agent_chain", [])
	underwriting_decision = state.get("underwriting_decision", {}) or {}
	
	# If underwriting is done, check if we need sanction letter or if we're done
	if underwriting_decision:
		if underwriting_decision.get("approved", False):
			# If approved and sanction letter exists, we're done
			if state.get("sanction_letter"):
				return "__end__"
			# If approved but no sanction letter, route to sanction letter agent
			elif next_agent == "sanction_letter_agent":
				return "sanction_letter_agent"
			else:
				# Need to generate sanction letter
				return "sanction_letter_agent"
		else:
			# Rejected, workflow is complete
			return "__end__"
	
	# Route to specified agent
	if next_agent == "verification_agent":
		return "verification_agent"
	elif next_agent == "sales_agent":
		return "sales_agent"
	elif next_agent == "underwriting_agent":
		return "underwriting_agent"
	elif next_agent == "sanction_letter_agent":
		return "sanction_letter_agent"
	
	# If no next agent and we have all required data, check completion
	if (state.get("verification_data") and 
		state.get("sales_data") and 
		state.get("underwriting_decision")):
		# All core agents completed
		decision = state.get("underwriting_decision", {}) or {}
		if decision.get("approved", False):
			# Check if sanction letter is needed
			if state.get("sanction_letter") or state.get("sanction_letter_path"):
				return "__end__"
			# Sanction letter agent should have been routed, but if not, end anyway
			return "__end__"
		else:
			# Rejected, end workflow
			return "__end__"
	
	# Safety: Check agent chain length to prevent infinite loops
	agent_chain = state.get("agent_chain", [])
	if len(agent_chain) >= 10:
		return "__end__"
	
	# No valid route, end to prevent infinite loop
	return "__end__"


def should_continue(state: LoanProcessState) -> Literal["master_agent", "__end__"]:
	"""
	Determine if workflow should continue or end.
	"""
	next_action = state.get("next_action", "")
	
	# Check if workflow is complete
	if next_action == "complete":
		return "__end__"
	
	# Check if we have a final result
	if state.get("result"):
		decision = state.get("underwriting_decision", {}) or {}
		if decision.get("approved", False) and state.get("sanction_letter"):
			return "__end__"
		elif not decision.get("approved", False):
			return "__end__"
	
	# Continue to master agent for next routing decision
	return "master_agent"


def create_loan_processing_graph():
	"""
	Create LangGraph workflow for hierarchical agentic RAG orchestration.
	
	Workflow:
	1. Master Agent (orchestrator) - routes to worker agents
	2. Verification Agent - verifies KYC details
	3. Sales Agent - negotiates loan terms
	4. Underwriting Agent - assesses eligibility
	5. Sanction Letter Agent - generates sanction letter (if approved)
	
	The master agent uses hierarchical orchestration to coordinate worker agents.
	"""
	if not LANGGRAPH_AVAILABLE:
		raise ImportError(
			"LangGraph is required for graph orchestration. "
			"Install with: pip install langgraph"
		)
	
	# Create StateGraph
	workflow = StateGraph(LoanProcessState)
	
	# Add nodes (agents)
	workflow.add_node(get_master_node_name(), master_agent_node)
	workflow.add_node(get_verification_node_name(), verification_agent_node)
	workflow.add_node(get_sales_node_name(), sales_agent_node)
	workflow.add_node(get_underwriting_node_name(), underwriting_agent_node)
	workflow.add_node(get_sanction_node_name(), sanction_letter_agent_node)
	
	# Set entry point
	workflow.set_entry_point(get_master_node_name())
	
	# Add conditional edges from master agent
	workflow.add_conditional_edges(
		get_master_node_name(),
		route_to_agent,
		{
			"verification_agent": get_verification_node_name(),
			"sales_agent": get_sales_node_name(),
			"underwriting_agent": get_underwriting_node_name(),
			"sanction_letter_agent": get_sanction_node_name(),
			"__end__": END,
		}
	)
	
	# After worker agents complete, check if we should continue or end
	def check_continue(state: LoanProcessState) -> Literal["master_agent", "__end__"]:
		"""Check if workflow should continue or end after worker agent."""
		next_action = state.get("next_action", "")
		
		# If explicitly marked complete, end
		if next_action == "complete":
			return "__end__"
		
		underwriting_decision = state.get("underwriting_decision", {}) or {}
		
		# If underwriting completed
		if underwriting_decision:
			if underwriting_decision.get("approved", False):
				# If approved and sanction letter exists, end
				if state.get("sanction_letter") or state.get("sanction_letter_path"):
					return "__end__"
				# If approved but no sanction letter, go to master to route to sanction letter
				# Only if sanction letter agent hasn't been called
				agent_chain = state.get("agent_chain", [])
				if "sanction_letter_agent" not in agent_chain:
					return "master_agent"
				else:
					# Already called, end
					return "__end__"
			else:
				# Rejected, end workflow
				return "__end__"
		
		# If all core agents completed but no underwriting decision yet, go to master
		if (state.get("verification_data") and 
			state.get("sales_data") and 
			not state.get("underwriting_decision")):
			# Check if underwriting agent was already called
			agent_chain = state.get("agent_chain", [])
			if "underwriting_agent" in agent_chain:
				# Already called, end to prevent loop
				return "__end__"
			return "master_agent"
		
		# Safety: limit iterations by checking agent chain length
		agent_chain = state.get("agent_chain", [])
		if len(agent_chain) >= 10:  # Safety limit
			return "__end__"
		
		# Otherwise, continue to master for next routing decision
		return "master_agent"
	
	# Add conditional edges from worker agents back to master or end
	workflow.add_conditional_edges(
		get_verification_node_name(),
		check_continue,
		{
			"master_agent": get_master_node_name(),
			"__end__": END,
		}
	)
	
	workflow.add_conditional_edges(
		get_sales_node_name(),
		check_continue,
		{
			"master_agent": get_master_node_name(),
			"__end__": END,
		}
	)
	
	workflow.add_conditional_edges(
		get_underwriting_node_name(),
		check_continue,
		{
			"master_agent": get_master_node_name(),
			"__end__": END,
		}
	)
	
	workflow.add_conditional_edges(
		get_sanction_node_name(),
		check_continue,
		{
			"master_agent": get_master_node_name(),
			"__end__": END,
		}
	)
	
	# Compile graph
	# Note: We've fixed the routing logic to prevent infinite loops
	# The graph should terminate after:
	# 1. Master -> Verification -> Master -> Sales -> Master -> Underwriting -> Master -> (Sanction if approved) -> End
	# Maximum expected steps: 8-10
	
	app = workflow.compile(checkpointer=None)  # Disable checkpointer for simplicity
	
	return app


def create_simple_workflow():
	"""
	Create a simple sequential workflow without LangGraph (fallback).
	This executes agents in sequence manually.
	"""
	def execute_workflow(initial_state: LoanProcessState) -> LoanProcessState:
		"""Execute workflow manually."""
		state = initial_state.copy()
		
		# Initialize
		if state.get("messages") is None:
			state["messages"] = []
		if state.get("agent_chain") is None:
			state["agent_chain"] = []
		
		# Workflow: Master -> Verification -> Sales -> Underwriting -> Sanction
		# Step 1: Master agent (orchestration)
		state = master_agent_node(state)
		
		# Step 2: Verification agent
		if state.get("phone") and not state.get("verification_data"):
			state = verification_agent_node(state)
		
		# Step 3: Sales agent
		if state.get("loan_amount") and not state.get("sales_data"):
			state = sales_agent_node(state)
		
		# Step 4: Underwriting agent
		if (state.get("verification_data") and 
			state.get("sales_data") and 
			not state.get("underwriting_decision")):
			state = underwriting_agent_node(state)
		
		# Step 5: Sanction letter agent (if approved)
		decision = state.get("underwriting_decision", {}) or {}
		if decision.get("approved", False) and not state.get("sanction_letter"):
			state = sanction_letter_agent_node(state)
		
		# Final master agent check
		state = master_agent_node(state)
		
		return state
	
	return execute_workflow


def get_workflow_app():
	"""
	Get the workflow app (LangGraph if available, otherwise simple workflow).
	"""
	if LANGGRAPH_AVAILABLE:
		try:
			return create_loan_processing_graph()
		except Exception as e:
			# Fallback to simple workflow if LangGraph fails
			print(f"Warning: LangGraph failed, using simple workflow: {e}")
			return create_simple_workflow()
	else:
		return create_simple_workflow()

