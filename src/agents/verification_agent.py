from __future__ import annotations

from typing import Dict, List

from .types import LoanProcessState
from .utils import verify_kyc_details, fetch_kyc_from_crm
from .rag_utils import retrieve_agent_context


NODE_NAME = "verification_agent"


def get_node_name() -> str:
	return NODE_NAME


def node(state: LoanProcessState) -> LoanProcessState:
	"""
	Verification Agent: Confirms KYC details (phone, address) from a dummy CRM server
	using RAG-enhanced knowledge.
	"""
	messages: List[str] = state.get("messages", []) or []
	
	# Update current agent
	state["current_agent"] = NODE_NAME
	
	# Retrieve RAG context for verification process
	rag_query = f"KYC verification phone address CRM verification process {state.get('phone', '')}"
	rag_context = retrieve_agent_context(NODE_NAME, rag_query, k=3)
	
	# Store RAG context in state
	if state.get("rag_context") is None:
		state["rag_context"] = {}
	state["rag_context"][NODE_NAME] = rag_context
	
	messages.append(f"Verification Agent: Retrieved relevant knowledge context using RAG.")
	
	phone = state.get("phone")
	# Address might be stored in state or in verification_data from previous step
	address = state.get("address") or (state.get("verification_data", {}).get("address") if state.get("verification_data") else None)
	
	if not phone:
		messages.append("Verification Agent: Phone number not provided. Cannot verify KYC.")
		verification_data: Dict = {
			"kyc_verified": False,
			"phone_verified": False,
			"address_verified": False,
			"error": "Phone number required for KYC verification",
		}
		state["verification_data"] = verification_data
		state["messages"] = messages
		return state
	
	# Verify KYC details from CRM
	kyc_result = verify_kyc_details(phone, address)
	
	if not kyc_result.get("kyc_found", False):
		messages.append(
			f"Verification Agent: Customer with phone {phone} not found in CRM database."
		)
		verification_data: Dict = {
			"kyc_verified": False,
			"phone_verified": False,
			"address_verified": False,
			"kyc_found": False,
			"error": "Customer not found in CRM",
		}
	else:
		phone_verified = kyc_result.get("phone_verified", False)
		address_verified = kyc_result.get("address_verified", False)
		
		if phone_verified and address_verified:
			messages.append(
				"Verification Agent: KYC verification successful - Phone and Address verified."
			)
		elif phone_verified:
			messages.append(
				"Verification Agent: Phone verified. Address verification pending or mismatch."
			)
		else:
			messages.append("Verification Agent: Phone verification failed.")
		
		# Get full CRM data
		crm_data = fetch_kyc_from_crm(phone)
		
		verification_data: Dict = {
			"kyc_verified": phone_verified and address_verified,
			"phone_verified": phone_verified,
			"address_verified": address_verified,
			"kyc_found": True,
			"crm_name": crm_data.get("name") if crm_data else None,
			"crm_address": crm_data.get("address") if crm_data else None,
			"crm_email": crm_data.get("email") if crm_data else None,
		}
	
	state["verification_data"] = verification_data
	state["messages"] = messages
	return state


