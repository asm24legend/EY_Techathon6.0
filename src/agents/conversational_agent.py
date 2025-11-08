"""
Conversational Master Agent
Handles customer conversations about the loan process using RAG.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from .rag_utils import (
	retrieve_agent_context,
	get_sales_rag,
	get_verification_rag,
	get_underwriting_rag,
	get_sanction_rag
)


def get_combined_knowledge_context(query: str, k: int = 5) -> str:
	"""
	Retrieve knowledge from all agent knowledge bases to answer customer questions.
	"""
	# Retrieve context from all agents
	sales_context = retrieve_agent_context("sales_agent", query, k=3)
	verification_context = retrieve_agent_context("verification_agent", query, k=2)
	underwriting_context = retrieve_agent_context("underwriting_agent", query, k=3)
	sanction_context = retrieve_agent_context("sanction_letter_agent", query, k=2)
	
	# Combine contexts
	combined_context = f"""
SALES INFORMATION:
{sales_context}

VERIFICATION INFORMATION:
{verification_context}

UNDERWRITING INFORMATION:
{underwriting_context}

SANCTION LETTER INFORMATION:
{sanction_context}
"""
	return combined_context


def answer_loan_question(question: str, conversation_history: List[Dict[str, str]] = None) -> str:
	"""
	Answer a customer question about the loan process using RAG.
	
	Args:
		question: Customer's question
		conversation_history: Previous conversation messages
	
	Returns:
		Answer to the question
	"""
	if conversation_history is None:
		conversation_history = []
	
	# Retrieve relevant knowledge
	knowledge_context = get_combined_knowledge_context(question, k=5)
	
	# Simple rule-based response generation based on question keywords
	question_lower = question.lower()
	
	# Interest rate questions
	if any(keyword in question_lower for keyword in ["interest", "rate", "emi", "cost"]):
		answer = generate_interest_rate_answer(question, knowledge_context)
	
	# Eligibility questions
	elif any(keyword in question_lower for keyword in ["eligibility", "qualify", "require", "need", "credit score"]):
		answer = generate_eligibility_answer(question, knowledge_context)
	
	# Documentation questions
	elif any(keyword in question_lower for keyword in ["document", "paper", "proof", "kyc", "salary slip"]):
		answer = generate_documentation_answer(question, knowledge_context)
	
	# Process questions
	elif any(keyword in question_lower for keyword in ["process", "step", "how", "procedure", "workflow"]):
		answer = generate_process_answer(question, knowledge_context)
	
	# Loan types/questions
	elif any(keyword in question_lower for keyword in ["type", "product", "home loan", "personal loan", "tenure"]):
		answer = generate_loan_type_answer(question, knowledge_context)
	
	# Sanction letter questions
	elif any(keyword in question_lower for keyword in ["sanction", "approval", "letter", "approve"]):
		answer = generate_sanction_answer(question, knowledge_context)
	
	# General greeting
	elif any(keyword in question_lower for keyword in ["hello", "hi", "help", "greeting"]):
		answer = generate_greeting()
	
	# Default: general answer
	else:
		answer = generate_general_answer(question, knowledge_context)
	
	return answer


def generate_interest_rate_answer(question: str, context: str) -> str:
	"""Generate answer about interest rates."""
	answer = """**Interest Rates & EMI Information:**

🏦 **Interest Rate Range**: 8.5% - 12% per annum (varies based on credit score and loan amount)

📊 **Rate Factors**:
- **Excellent Credit (750+)**: 0.5% reduction
- **Good Credit (700-749)**: 0.25% reduction  
- **Large Loans (50L+)**: Additional 0.25% reduction
- **Minimum Rate**: 7.0%

💡 **EMI Calculation**: 
- EMI = [P × R × (1+R)^N] / [(1+R)^N - 1]
- P = Principal loan amount
- R = Monthly interest rate
- N = Loan tenure in months

📅 **Loan Tenure**: 5-30 years (common: 10, 15, 20, 25 years)
- Longer tenure = Lower EMI but Higher total interest

Would you like to know more about calculating your EMI or interest rates?"""
	return answer


def generate_eligibility_answer(question: str, context: str) -> str:
	"""Generate answer about eligibility."""
	answer = """**Eligibility Criteria:**

✅ **Credit Score Requirements**:
- **Minimum Score**: 700/900
- **Excellent (750-900)**: Best rates and highest approval
- **Good (700-749)**: Standard rates
- **Fair (650-699)**: Higher rates, limited approval
- **Below 650**: Typically rejected

💰 **Income & Loan Limits**:
- **Pre-approved Limit**: 8x annual salary (adjusted by credit score)
- **EMI Affordability**: EMI should not exceed 50% of monthly salary
- **Recommended**: Keep EMI at 30-40% of monthly salary

📋 **Eligibility Rules**:
1. Credit score ≥ 700
2. Loan amount ≤ pre-approved limit: Instant approval
3. Loan amount ≤ 2× pre-approved limit: Requires salary slip, EMI ≤ 50% salary
4. Loan amount > 2× pre-approved limit: Rejected

Would you like to check your eligibility or know more about credit scores?"""
	return answer


def generate_documentation_answer(question: str, context: str) -> str:
	"""Generate answer about documentation."""
	answer = """**Required Documents:**

📄 **KYC Documents**:
- Valid ID proof (Aadhaar, PAN, Passport)
- Address proof (Utility bill, Bank statement)
- Phone number verification (mandatory)
- Email verification

💼 **Income Documents**:
- Salary slips (last 3-6 months)
- Bank statements
- IT returns (for self-employed)
- Employment certificate

🏠 **Property Documents** (for home loans):
- Property documents
- Sale deed
- NOC from builder/society

📱 **Verification Process**:
- Phone number verification via CRM
- Address verification against CRM database
- Salary slip upload and verification
- KYC verification through CRM

All documents are verified securely through our systems. Would you like to know more about the verification process?"""
	return answer


def generate_process_answer(question: str, context: str) -> str:
	"""Generate answer about the loan process."""
	answer = """**Loan Application Process:**

🔄 **Step-by-Step Process**:

1. **📝 Application Submission**
   - Fill in personal information
   - Provide loan details (amount, tenure)
   - Upload required documents

2. **🔍 KYC Verification**
   - Phone and address verification
   - Document verification
   - CRM record check

3. **💼 Sales & Negotiation**
   - Loan terms negotiation
   - Interest rate discussion
   - EMI calculation

4. **📋 Underwriting**
   - Credit score check
   - Eligibility assessment
   - Risk evaluation
   - Approval/Rejection decision

5. **📄 Sanction Letter** (if approved)
   - Generate sanction letter
   - Include all terms and conditions
   - Valid for 90 days

⏱️ **Timeline**: Typically 1-3 business days for processing

Would you like to start an application or know more about any specific step?"""
	return answer


def generate_loan_type_answer(question: str, context: str) -> str:
	"""Generate answer about loan types."""
	answer = """**Loan Products Available:**

🏠 **Home Loan Products**:
- **Home Purchase Loan**: For buying new or resale property
- **Home Construction Loan**: For building house on own land
- **Home Improvement Loan**: For renovating existing home
- **Home Extension Loan**: For extending existing home
- **Plot Loan**: For purchasing plot of land

⏰ **Loan Tenure Options**:
- Minimum: 5 years
- Maximum: 30 years
- Common tenures: 10, 15, 20, 25 years

💰 **Loan Amount**:
- Based on property value and eligibility
- Maximum: Pre-approved limit or property value (whichever is lower)
- Minimum: ₹1,00,000

Which type of loan are you interested in? I can provide more specific details."""
	return answer


def generate_sanction_answer(question: str, context: str) -> str:
	"""Generate answer about sanction letters."""
	answer = """**Sanction Letter Information:**

📄 **What is a Sanction Letter?**
- Official document confirming loan approval
- Contains all loan terms and conditions
- Generated only for approved loans

✅ **Contents**:
- Customer details
- Sanctioned loan amount
- Interest rate (fixed or floating)
- Loan tenure
- EMI amount
- Credit score
- Terms and conditions

⏱️ **Validity**: 90 days from date of issue

📋 **Standard Terms**:
1. Sanction valid for 90 days
2. Subject to submission of all documents
3. Interest rates subject to market conditions
4. EMI calculated based on current rate
5. Final approval subject to verification

After approval, you'll receive the sanction letter via email and can download it as PDF.

Would you like to know more about the approval process?"""
	return answer


def generate_greeting() -> str:
	"""Generate greeting message."""
	answer = """👋 **Hello! I'm your Loan Assistant**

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
	return answer


def generate_general_answer(question: str, context: str) -> str:
	"""Generate general answer using RAG context."""
	# Extract key information from context
	answer = f"""**I understand you're asking about: "{question}"**

Based on our loan processing system:

{context[:500]}...

**Here's what I can help you with:**
- 📊 Eligibility criteria and credit score requirements
- 💰 Interest rates and EMI calculations
- 📄 Required documents and KYC process
- 🔄 Loan application workflow
- 🏠 Different loan products available
- 📋 Pre-approved limits and loan amounts

Could you be more specific about what you'd like to know? For example:
- "What documents do I need for a home loan?"
- "How is my EMI calculated?"
- "What credit score do I need?"

Or you can ask me about any step in the loan process!"""
	return answer

