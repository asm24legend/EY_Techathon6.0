"""
Streamlit UI for Loan Processing System
Interactive interface for loan application with hierarchical agentic RAG orchestration.
"""
import streamlit as st
import sys
import os
from pathlib import Path

# Add project root to path
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent
sys.path.insert(0, str(project_root))

# Import from agents and servers
try:
	from src.agents.graph import get_workflow_app
	from src.agents.types import LoanProcessState
	from src.agents.conversational_agent import answer_loan_question
	from src.servers.customer_data import get_all_customers, get_customer_by_phone
except ImportError:
	# Fallback import path
	try:
		sys.path.insert(0, str(project_root / "src"))
		from agents.graph import get_workflow_app
		from agents.types import LoanProcessState
		from agents.conversational_agent import answer_loan_question
		from servers.customer_data import get_all_customers, get_customer_by_phone
	except ImportError:
		# Ultimate fallback
		def answer_loan_question(question: str, conversation_history=None):
			return "I'm here to help with loan-related questions. Please ensure all modules are properly installed."
		get_workflow_app = None
		LoanProcessState = None
		get_all_customers = lambda: []
		get_customer_by_phone = lambda x: None


# Page configuration
st.set_page_config(
	page_title="Loan Processing System",
	page_icon="🏦",
	layout="wide",
	initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
	<style>
	.main-header {
		font-size: 2.5rem;
		font-weight: bold;
		color: #1f77b4;
		text-align: center;
		margin-bottom: 2rem;
	}
	.agent-card {
		background-color: #f0f2f6;
		padding: 1rem;
		border-radius: 0.5rem;
		margin: 1rem 0;
		border-left: 4px solid #1f77b4;
	}
	.success-card {
		background-color: #d4edda;
		border-left: 4px solid #28a745;
	}
	.error-card {
		background-color: #f8d7da;
		border-left: 4px solid #dc3545;
	}
	.info-card {
		background-color: #d1ecf1;
		border-left: 4px solid #17a2b8;
	}
	</style>
""", unsafe_allow_html=True)


def initialize_session_state():
	"""Initialize session state variables."""
	if 'workflow_state' not in st.session_state:
		st.session_state.workflow_state = None
	if 'step' not in st.session_state:
		st.session_state.step = 1
	if 'messages' not in st.session_state:
		st.session_state.messages = []
	if 'agent_chain' not in st.session_state:
		st.session_state.agent_chain = []
	if 'chat_history' not in st.session_state:
		st.session_state.chat_history = []
	if 'chat_initialized' not in st.session_state:
		st.session_state.chat_initialized = False


def format_currency(amount: float) -> str:
	"""Format amount as currency."""
	return f"₹{amount:,.2f}"


def run_workflow(initial_state: LoanProcessState):
	"""Execute the loan processing workflow."""
	try:
		app = get_workflow_app()
		
		with st.spinner("Processing loan application through agent system..."):
			if hasattr(app, 'invoke'):
				# LangGraph app - use invoke with config to handle recursion
				try:
					# Try with default config first
					final_state = app.invoke(initial_state, config={"recursion_limit": 50})
				except Exception as langgraph_error:
					# If LangGraph fails, fallback to simple workflow
					st.warning(f"LangGraph encountered an issue, using simple workflow: {langgraph_error}")
					from src.agents.graph import create_simple_workflow
					simple_app = create_simple_workflow()
					final_state = simple_app(initial_state)
			else:
				# Simple workflow function
				final_state = app(initial_state)
		
		return final_state
	except Exception as e:
		st.error(f"Error executing workflow: {str(e)}")
		if st.checkbox("Show error details"):
			st.exception(e)
		
		# Try fallback to simple workflow
		try:
			st.info("Attempting to use simple workflow fallback...")
			from src.agents.graph import create_simple_workflow
			simple_app = create_simple_workflow()
			final_state = simple_app(initial_state)
			return final_state
		except Exception as fallback_error:
			st.error(f"Fallback workflow also failed: {fallback_error}")
			return None


def main():
	"""Main Streamlit app."""
	initialize_session_state()
	
	# Header
	st.markdown('<div class="main-header">🏦 Loan Processing System</div>', unsafe_allow_html=True)
	st.markdown("### Hierarchical Agentic RAG Orchestration")
	
	# Sidebar
	with st.sidebar:
		st.header("📋 Navigation")
		page = st.radio(
			"Select Page",
			["Chat with Agent", "New Application", "View Customers", "About"]
		)
		
		st.markdown("---")
		st.header("ℹ️ Information")
		st.info("""
		**💬 Chat with Agent**: Ask questions about loans, eligibility, rates, and process
		
		**Agents**:
		- **Master Agent**: Orchestrates workflow & answers questions
		- **Verification Agent**: KYC verification
		- **Sales Agent**: Loan terms negotiation
		- **Underwriting Agent**: Eligibility assessment
		- **Sanction Letter Agent**: Generate approval letter
		""")
	
	# Main content based on selected page
	if page == "Chat with Agent":
		show_chat_interface()
	elif page == "New Application":
		show_loan_application_form()
	elif page == "View Customers":
		show_customers_page()
	elif page == "About":
		show_about_page()


def show_loan_application_form():
	"""Show loan application form and process workflow."""
	st.header("📝 New Loan Application")
	
	# Quick fill section
	st.subheader("Quick Fill from Existing Customers")
	use_existing = st.checkbox("Use existing customer data")
	
	prefill_data = {}
	if use_existing:
		try:
			customers = get_all_customers()
			customer_options = [""] + [f"{c['name']} - {c['phone']}" for c in customers[:15]]
			selected_customer = st.selectbox("Select Customer", customer_options)
			
			if selected_customer:
				selected_phone = selected_customer.split(" - ")[1]
				customer = get_customer_by_phone(selected_phone)
				if customer:
					prefill_data = {
						"name": customer["name"],
						"phone": customer["phone"],
						"email": customer["email"],
						"address": customer["address"],
						"salary": customer["salary"],
						"age": customer["age"]
					}
					st.success(f"Selected: {customer['name']}")
		except Exception as e:
			st.warning(f"Could not load customers: {e}")
	
	st.markdown("---")
	
	# Application form
	with st.form("loan_application_form"):
		col1, col2 = st.columns(2)
		
		with col1:
			st.subheader("Personal Information")
			name = st.text_input(
				"Full Name *",
				value=prefill_data.get("name", ""),
				placeholder="Rajesh Kumar"
			)
			phone = st.text_input(
				"Phone Number *",
				value=prefill_data.get("phone", ""),
				placeholder="9876500001"
			)
			email = st.text_input(
				"Email *",
				value=prefill_data.get("email", ""),
				placeholder="rajesh.kumar@example.com"
			)
			address = st.text_area(
				"Address *",
				value=prefill_data.get("address", ""),
				placeholder="123 Main Street, Mumbai, Maharashtra 400001",
				height=100
			)
			age = st.number_input(
				"Age",
				min_value=18,
				max_value=100,
				value=prefill_data.get("age", 35)
			)
		
		with col2:
			st.subheader("Loan Details")
			loan_amount = st.number_input(
				"Loan Amount (₹) *",
				min_value=100000,
				max_value=10000000,
				value=3000000,
				step=100000
			)
			tenure_years = st.number_input(
				"Tenure (Years)",
				min_value=1,
				max_value=30,
				value=20
			)
			tenure_months = tenure_years * 12
			salary = st.number_input(
				"Monthly Salary (₹) *",
				min_value=10000,
				max_value=1000000,
				value=int(prefill_data.get("salary", 150000)),
				step=10000
			)
			
			st.subheader("Documents")
			salary_slip = st.file_uploader(
				"Upload Salary Slip (PDF/Image)",
				type=['pdf', 'png', 'jpg', 'jpeg'],
				help="Upload your salary slip for verification"
			)
			documents_uploaded = salary_slip is not None
			if salary_slip:
				st.success(f"File uploaded: {salary_slip.name}")
		
		submitted = st.form_submit_button("🚀 Submit Application", use_container_width=True)
	
	# Process application
	if submitted:
		# Validate required fields
		if not all([name, phone, email, address, loan_amount, salary]):
			st.error("❌ Please fill in all required fields (*)")
			return
		
		# Initialize state
		initial_state: LoanProcessState = {
			"query": f"I want to apply for a home loan of {loan_amount}",
			"user_input": f"Loan amount: {loan_amount}, Tenure: {tenure_years} years",
			"user_name": name,
			"phone": phone,
			"email": email,
			"address": address,
			"loan_amount": float(loan_amount),
			"tenure_months": tenure_months,
			"salary": float(salary),
			"messages": [],
			"rag_context": {},
			"current_agent": None,
			"next_agent": None,
			"agent_chain": [],
			"documents_uploaded": documents_uploaded,
			"otp_verified": True,  # Assume OTP verified for demo
		}
		
		# Run workflow
		final_state = run_workflow(initial_state)
		
		if final_state:
			st.session_state.workflow_state = final_state
			st.session_state.messages = final_state.get("messages", [])
			st.session_state.agent_chain = final_state.get("agent_chain", [])
			st.success("✅ Application processed successfully!")
			st.session_state.step = 2
			st.rerun()
	
	# Display results if workflow completed
	if st.session_state.workflow_state:
		display_workflow_results(st.session_state.workflow_state)


def display_workflow_results(final_state: LoanProcessState):
	"""Display workflow execution results."""
	st.markdown("---")
	st.header("📊 Application Results")
	
	# Agent chain visualization
	st.subheader("🔄 Workflow Execution")
	agent_chain = final_state.get("agent_chain", [])
	
	if agent_chain:
		cols = st.columns(len(agent_chain) + 1)
		cols[0].write("**Start**")
		for idx, agent in enumerate(agent_chain):
			with cols[idx + 1]:
				st.success(f"**{idx + 1}**")
				st.caption(agent.replace("_", " ").title())
		cols[-1].write("**End**")
	
	# Messages
	with st.expander("📝 Processing Messages", expanded=False):
		messages = final_state.get("messages", [])
		if messages:
			for msg in messages:
				st.text(msg)
		else:
			st.info("No messages available")
	
	# Verification Results
	if final_state.get("verification_data"):
		st.markdown("---")
		st.subheader("🔍 Verification Results")
		verification_data = final_state["verification_data"]
		
		col1, col2, col3 = st.columns(3)
		
		with col1:
			phone_status = "✅ Verified" if verification_data.get("phone_verified") else "❌ Not Verified"
			st.metric("Phone Verification", phone_status)
		with col2:
			address_status = "✅ Verified" if verification_data.get("address_verified") else "❌ Not Verified"
			st.metric("Address Verification", address_status)
		with col3:
			kyc_status = "✅ Verified" if verification_data.get("kyc_verified") else "❌ Not Verified"
			st.metric("KYC Status", kyc_status)
		
		if verification_data.get("crm_name"):
			st.info(f"**CRM Record Found**: {verification_data['crm_name']}")
			if verification_data.get("crm_address"):
				st.text(f"Address: {verification_data['crm_address']}")
	
	# Sales Results
	if final_state.get("sales_data"):
		st.markdown("---")
		st.subheader("💼 Sales & Negotiation Results")
		sales_data = final_state["sales_data"]
		
		col1, col2, col3, col4 = st.columns(4)
		
		with col1:
			st.metric("Interest Rate", f"{sales_data.get('interest_rate', 0):.2f}%")
		with col2:
			st.metric("EMI", format_currency(sales_data.get("emi", 0)))
		with col3:
			st.metric("Tenure", f"{sales_data.get('tenure_months', 0) // 12} years")
		with col4:
			st.metric("Product", sales_data.get("product", "N/A"))
		
		st.info(f"**Base Rate**: {sales_data.get('base_rate', 0):.2f}% | **Negotiated Rate**: {sales_data.get('interest_rate', 0):.2f}%")
	
	# Underwriting Results
	if final_state.get("underwriting_decision"):
		st.markdown("---")
		st.subheader("📋 Underwriting Decision")
		decision = final_state["underwriting_decision"]
		
		col1, col2, col3 = st.columns(3)
		
		with col1:
			credit_score = decision.get("credit_score", 0)
			score_tier = "Excellent" if credit_score >= 750 else "Good" if credit_score >= 700 else "Fair" if credit_score >= 650 else "Poor"
			st.metric("Credit Score", f"{credit_score}/900", score_tier)
		
		with col2:
			pre_approved = decision.get("pre_approved_limit", 0)
			st.metric("Pre-approved Limit", format_currency(pre_approved))
		
		with col3:
			approved = decision.get("approved", False)
			status_text = "🟢 Approved" if approved else "🔴 Rejected"
			st.metric("Status", status_text)
		
		# Decision details
		st.markdown("---")
		if approved:
			st.success("### ✅ Loan Approved!")
			col1, col2 = st.columns(2)
			with col1:
				st.info(f"**Approved Amount**: {format_currency(decision.get('approved_amount', 0))}")
				st.info(f"**Interest Rate**: {decision.get('interest_rate', 0):.2f}%")
			with col2:
				st.info(f"**EMI**: {format_currency(decision.get('expected_emi', 0))}")
				st.info(f"**Requested Amount**: {format_currency(decision.get('requested_amount', 0))}")
			
			if decision.get("approval_reason"):
				st.success(f"**Approval Reason**: {decision['approval_reason']}")
		else:
			st.error("### ❌ Loan Rejected")
			if decision.get("rejection_reason"):
				st.error(f"**Rejection Reason**: {decision['rejection_reason']}")
			
			# Show details for rejected application
			with st.expander("View Details"):
				st.json(decision)
	
	# Sanction Letter
	if final_state.get("sanction_letter_path"):
		st.markdown("---")
		st.subheader("📄 Sanction Letter")
		letter_path = final_state["sanction_letter_path"]
		st.success(f"Sanction letter generated: {os.path.basename(letter_path)}")
		
		# Display letter content
		if final_state.get("sanction_letter"):
			with st.expander("📖 View Sanction Letter Content"):
				st.text(final_state["sanction_letter"])
		
		# Download button
		if os.path.exists(letter_path):
			with open(letter_path, "rb") as f:
				st.download_button(
					label="📥 Download Sanction Letter (PDF)",
					data=f.read(),
					file_name=os.path.basename(letter_path),
					mime="application/pdf",
					use_container_width=True
				)
	
	# Final Result
	if final_state.get("result"):
		st.markdown("---")
		st.info(f"**Final Result**: {final_state['result']}")
	
	# RAG Context (for debugging)
	with st.expander("🔧 Debug: RAG Context"):
		rag_context = final_state.get("rag_context", {})
		if rag_context:
			st.json(rag_context)
		else:
			st.info("No RAG context available")
	
	# Reset button
	st.markdown("---")
	if st.button("🔄 Submit New Application", use_container_width=True):
		st.session_state.workflow_state = None
		st.session_state.step = 1
		st.rerun()


def show_chat_interface():
	"""Show chat interface for conversing with the master agent."""
	st.header("💬 Chat with Loan Assistant")
	st.markdown("Ask me anything about the loan process, eligibility, documents, interest rates, and more!")
	
	# Initialize chat with greeting
	if not st.session_state.chat_initialized:
		st.session_state.chat_history = [
			{
				"role": "assistant",
				"content": """👋 **Hello! I'm your Loan Assistant**

I can help you with:
- 📊 Loan eligibility and requirements
- 💰 Interest rates and EMI calculations
- 📄 Required documents
- 🔄 Application process
- 🏠 Loan products and types
- 📋 Credit score information

**Ask me anything about loans!** 

For example:
- "What documents do I need?"
- "What is the interest rate?"
- "How is EMI calculated?"
- "What credit score is required?"
- "What is the loan process?"

How can I help you today?"""
			}
		]
		st.session_state.chat_initialized = True
	
	# Display chat history
	chat_container = st.container()
	with chat_container:
		for message in st.session_state.chat_history:
			if message["role"] == "user":
				with st.chat_message("user"):
					st.markdown(message["content"])
			else:
				with st.chat_message("assistant"):
					st.markdown(message["content"])
	
	# Chat input
	user_input = st.chat_input("Type your question here...")
	
	if user_input:
		# Add user message to history
		st.session_state.chat_history.append({
			"role": "user",
			"content": user_input
		})
		
		# Get answer from conversational agent
		with st.spinner("Thinking..."):
			try:
				answer = answer_loan_question(
					user_input,
					conversation_history=st.session_state.chat_history
				)
			except Exception as e:
				answer = f"I apologize, but I encountered an error: {str(e)}. Please try rephrasing your question."
		
		# Add assistant response to history
		st.session_state.chat_history.append({
			"role": "assistant",
			"content": answer
		})
		
		# Rerun to update chat
		st.rerun()
	
	# Quick action buttons
	st.markdown("---")
	st.subheader("💡 Quick Questions")
	
	col1, col2, col3 = st.columns(3)
	
	with col1:
		if st.button("📄 What documents do I need?"):
			user_input = "What documents do I need?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	with col2:
		if st.button("💰 What is the interest rate?"):
			user_input = "What is the interest rate?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	with col3:
		if st.button("📊 What credit score is required?"):
			user_input = "What credit score is required?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	col4, col5, col6 = st.columns(3)
	
	with col4:
		if st.button("🔄 What is the loan process?"):
			user_input = "What is the loan process?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	with col5:
		if st.button("🏠 What loan types are available?"):
			user_input = "What loan types are available?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	with col6:
		if st.button("✅ Am I eligible for a loan?"):
			user_input = "What are the eligibility requirements?"
			st.session_state.chat_history.append({"role": "user", "content": user_input})
			answer = answer_loan_question(user_input, st.session_state.chat_history)
			st.session_state.chat_history.append({"role": "assistant", "content": answer})
			st.rerun()
	
	# Clear chat button
	st.markdown("---")
	if st.button("🗑️ Clear Chat", use_container_width=True):
		st.session_state.chat_history = []
		st.session_state.chat_initialized = False
		st.rerun()
	
	# Link to application
	st.markdown("---")
	st.info("💡 **Ready to apply?** Navigate to 'New Application' page to start your loan application!")


def show_customers_page():
	"""Show existing customers page."""
	st.header("👥 Existing Customers")
	
	try:
		customers = get_all_customers()
		st.info(f"**Total customers in database**: {len(customers)}")
		
		# Search and filter
		col1, col2 = st.columns(2)
		with col1:
			search_term = st.text_input("🔍 Search by name or phone", "")
		with col2:
			min_credit = st.slider("📊 Minimum Credit Score", 300, 900, 300)
		
		# Filter customers
		filtered_customers = customers
		if search_term:
			filtered_customers = [
				c for c in filtered_customers
				if search_term.lower() in c["name"].lower() or search_term in c["phone"]
			]
		filtered_customers = [c for c in filtered_customers if c["credit_score"] >= min_credit]
		
		st.success(f"**Found**: {len(filtered_customers)} customers")
		
		# Display customers
		for idx, customer in enumerate(filtered_customers):
			with st.expander(f"👤 {customer['name']} - {customer['phone']} | Credit: {customer['credit_score']}/900"):
				col1, col2, col3 = st.columns(3)
				
				with col1:
					st.write("**📋 Personal Info**")
					st.write(f"**Age**: {customer['age']}")
					st.write(f"**City**: {customer['city']}")
					st.write(f"**Email**: {customer['email']}")
					st.write(f"**Address**: {customer['address']}")
				
				with col2:
					st.write("**💰 Financial Info**")
					st.write(f"**Salary**: {format_currency(customer['salary'])}/month")
					st.write(f"**Credit Score**: {customer['credit_score']}/900")
					st.write(f"**Pre-approved Limit**: {format_currency(customer['pre_approved_limit'])}")
				
				with col3:
					st.write("**📊 Current Loans**")
					if customer['current_loans']:
						for loan in customer['current_loans']:
							st.write(f"- **{loan['type']}**")
							st.write(f"  - Outstanding: {format_currency(loan['outstanding'])}")
							st.write(f"  - EMI: {format_currency(loan['emi'])}")
							st.write(f"  - Rate: {loan['interest_rate']}%")
					else:
						st.write("✅ No current loans")
				
				st.markdown("---")
	except Exception as e:
		st.error(f"Error loading customers: {e}")
		if st.checkbox("Show error details"):
			st.exception(e)


def show_about_page():
	"""Show about page."""
	st.header("ℹ️ About")
	
	st.markdown("""
	## 🏦 Loan Processing System with Hierarchical Agentic RAG Orchestration
	
	This system demonstrates a complete loan processing workflow using multiple AI agents
	coordinated by a master orchestrator agent. Each agent uses RAG (Retrieval Augmented
	Generation) to retrieve relevant domain knowledge before making decisions.
	
	### 🏗️ Architecture
	
	#### Master Agent
	- Orchestrates the entire workflow
	- Routes requests to appropriate worker agents
	- Tracks agent execution chain
	- Makes routing decisions based on workflow state
	
	#### Worker Agents
	
	1. **🔍 Verification Agent**
	   - Verifies KYC details (phone, address)
	   - Fetches data from CRM server
	   - Uses RAG for verification guidelines
	   
	2. **💼 Sales Agent**
	   - Negotiates loan terms
	   - Calculates EMI and interest rates
	   - Uses RAG for product knowledge and negotiation
	   
	3. **📋 Underwriting Agent**
	   - Fetches credit score from credit bureau
	   - Validates eligibility using business rules
	   - Uses RAG for risk assessment guidelines
	   
	4. **📄 Sanction Letter Agent**
	   - Generates PDF sanction letters
	   - Uses RAG for letter format and terms
	   
	### ✨ Features
	
	- **RAG-Enhanced**: Each agent retrieves relevant context from knowledge bases
	- **Hierarchical Orchestration**: Master agent coordinates worker agents
	- **LangGraph Integration**: Uses LangGraph for workflow management
	- **Mock Servers**: Integrated with CRM, Credit Bureau, and File Upload APIs
	- **Real-time Processing**: Interactive UI with real-time status updates
	- **Comprehensive Results**: Detailed output from each agent
	
	### 🛠️ Technology Stack
	
	- **Streamlit**: Interactive web UI
	- **LangGraph**: Agent workflow orchestration
	- **LangChain**: RAG framework
	- **FAISS**: Vector store for embeddings
	- **Flask**: Mock API servers
	- **ReportLab**: PDF generation
	
	### 📖 Usage
	
	1. Fill in the loan application form
	2. Submit to process through agent system
	3. View results from each agent
	4. Download sanction letter if approved
	""")
	
	st.markdown("---")
	st.subheader("📊 System Status")
	
	# Check if servers are running (optional)
	st.info("""
	**📌 Note**: Make sure the mock servers are running:
	- **CRM Server**: http://localhost:5001
	- **Credit Bureau API**: http://localhost:5002
	- **Offer Mart Server**: http://localhost:5003
	- **File Upload Server**: http://localhost:5004
	
	**🚀 To start servers:**
	```bash
	python src/servers/server_orchestrator.py
	```
	""")
	
	st.markdown("---")
	st.subheader("📝 Workflow Process")
	
	st.markdown("""
	1. **User Input**: Customer fills loan application form
	2. **Master Agent**: Orchestrates workflow and routes to agents
	3. **Verification Agent**: Verifies KYC details from CRM
	4. **Sales Agent**: Negotiates loan terms and calculates EMI
	5. **Underwriting Agent**: Assesses eligibility and creditworthiness
	6. **Sanction Letter Agent**: Generates approval letter (if approved)
	7. **Results Display**: Show comprehensive results to user
	""")


if __name__ == "__main__":
	main()

