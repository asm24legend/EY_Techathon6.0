from __future__ import annotations

import os
from datetime import datetime
from typing import List

from .types import LoanProcessState
from .rag_utils import retrieve_agent_context

try:
	from reportlab.lib.pagesizes import letter, A4
	from reportlab.lib import colors
	from reportlab.lib.units import inch
	from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
	from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
	from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
	REPORTLAB_AVAILABLE = True
except ImportError:
	REPORTLAB_AVAILABLE = False


NODE_NAME = "sanction_letter_agent"


def get_node_name() -> str:
	return NODE_NAME


def generate_pdf_sanction_letter(
	state: LoanProcessState,
	output_dir: str = "output"
) -> str:
	"""
	Generate a PDF sanction letter.
	Returns the path to the generated PDF file.
	"""
	# Create output directory if it doesn't exist
	os.makedirs(output_dir, exist_ok=True)
	
	# Get decision data
	decision = state.get("underwriting_decision", {}) or {}
	approved = decision.get("approved", False)
	approved_amount = decision.get("approved_amount", 0)
	requested_amount = decision.get("requested_amount", 0)
	interest_rate = decision.get("interest_rate", 0.0)
	tenure_months = state.get("tenure_months", 0)
	expected_emi = decision.get("expected_emi", 0.0)
	credit_score = decision.get("credit_score", 0)
	
	# Get customer details
	user_name = state.get("user_name") or "Customer"
	phone = state.get("phone") or ""
	email = state.get("email") or ""
	verification_data = state.get("verification_data", {}) or {}
	crm_address = verification_data.get("crm_address") or ""
	
	# Generate filename with timestamp
	timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
	filename = f"sanction_letter_{user_name.replace(' ', '_')}_{timestamp}.pdf"
	filepath = os.path.join(output_dir, filename)
	
	if not REPORTLAB_AVAILABLE:
		# Fallback: Generate text-based sanction letter
		letter_content = generate_text_sanction_letter(state)
		with open(filepath.replace(".pdf", ".txt"), "w", encoding="utf-8") as f:
			f.write(letter_content)
		return filepath.replace(".pdf", ".txt")
	
	# Create PDF document
	doc = SimpleDocTemplate(filepath, pagesize=A4)
	story = []
	styles = getSampleStyleSheet()
	
	# Custom styles
	title_style = ParagraphStyle(
		'CustomTitle',
		parent=styles['Heading1'],
		fontSize=20,
		textColor=colors.HexColor('#1a472a'),
		spaceAfter=30,
		alignment=TA_CENTER,
		bold=True
	)
	
	heading_style = ParagraphStyle(
		'CustomHeading',
		parent=styles['Heading2'],
		fontSize=14,
		textColor=colors.HexColor('#2d5016'),
		spaceAfter=12,
		spaceBefore=12,
	)
	
	normal_style = ParagraphStyle(
		'CustomNormal',
		parent=styles['Normal'],
		fontSize=11,
		alignment=TA_JUSTIFY,
		spaceAfter=10,
	)
	
	# Title
	title_text = "LOAN SANCTION LETTER" if approved else "LOAN APPLICATION DECISION"
	story.append(Paragraph(title_text, title_style))
	story.append(Spacer(1, 0.3*inch))
	
	# Date
	date_str = datetime.now().strftime("%B %d, %Y")
	story.append(Paragraph(f"Date: {date_str}", styles['Normal']))
	story.append(Spacer(1, 0.2*inch))
	
	# Customer details
	story.append(Paragraph("To,", styles['Normal']))
	story.append(Paragraph(f"<b>{user_name}</b>", normal_style))
	if crm_address:
		story.append(Paragraph(crm_address.replace("\n", "<br/>"), normal_style))
	if phone:
		story.append(Paragraph(f"Phone: {phone}", normal_style))
	if email:
		story.append(Paragraph(f"Email: {email}", normal_style))
	story.append(Spacer(1, 0.3*inch))
	
	# Main content
	if approved:
		story.append(Paragraph(
			"<b>SUBJECT: SANCTION OF HOME LOAN</b>",
			heading_style
		))
		story.append(Paragraph(
			f"Dear {user_name.split()[0] if user_name else 'Customer'},",
			normal_style
		))
		story.append(Paragraph(
			"We are pleased to inform you that your loan application has been reviewed and "
			"approved subject to the terms and conditions mentioned below.",
			normal_style
		))
	else:
		story.append(Paragraph(
			"<b>SUBJECT: LOAN APPLICATION DECISION</b>",
			heading_style
		))
		story.append(Paragraph(
			f"Dear {user_name.split()[0] if user_name else 'Customer'},",
			normal_style
		))
		rejection_reason = decision.get("rejection_reason", "Application criteria not met")
		story.append(Paragraph(
			f"Thank you for your loan application. After careful review, we regret to inform you "
			f"that your application has not been approved at this time. Reason: {rejection_reason}.",
			normal_style
		))
	
	story.append(Spacer(1, 0.2*inch))
	
	# Loan details table
	if approved:
		loan_details = [
			['Loan Details', ''],
			['Requested Amount', f'₹{requested_amount:,.2f}'],
			['Sanctioned Amount', f'₹{approved_amount:,.2f}'],
			['Interest Rate (p.a.)', f'{interest_rate:.2f}%'],
			['Loan Tenure', f'{tenure_months} months ({tenure_months//12} years)'],
			['EMI', f'₹{expected_emi:,.2f}'],
			['Credit Score', f'{credit_score}/900'],
		]
		
		table = Table(loan_details, colWidths=[3*inch, 4*inch])
		table.setStyle(TableStyle([
			('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2d5016')),
			('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
			('ALIGN', (0, 0), (-1, -1), 'LEFT'),
			('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
			('FONTSIZE', (0, 0), (-1, 0), 12),
			('BOTTOMPADDING', (0, 0), (-1, 0), 12),
			('BACKGROUND', (0, 1), (-1, -1), colors.beige),
			('GRID', (0, 0), (-1, -1), 1, colors.black),
			('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
		]))
		story.append(table)
		story.append(Spacer(1, 0.3*inch))
		
		# Terms and conditions
		story.append(Paragraph("<b>Terms and Conditions:</b>", heading_style))
		terms = [
			"1. This sanction is valid for 90 days from the date of issue.",
			"2. The loan is subject to submission of all required documents.",
			"3. Interest rates are subject to change as per market conditions.",
			"4. The EMI is calculated based on the current interest rate and may vary.",
			"5. All terms are subject to final verification and approval.",
		]
		for term in terms:
			story.append(Paragraph(term, normal_style))
	
	story.append(Spacer(1, 0.3*inch))
	
	# Closing
	story.append(Paragraph("Thank you for choosing our services.", normal_style))
	story.append(Spacer(1, 0.2*inch))
	story.append(Paragraph("Sincerely,<br/><b>Loan Processing Department</b>", normal_style))
	
	# Build PDF
	doc.build(story)
	return filepath


def generate_text_sanction_letter(state: LoanProcessState) -> str:
	"""Generate a text-based sanction letter (fallback if PDF library not available)."""
	decision = state.get("underwriting_decision", {}) or {}
	approved = decision.get("approved", False)
	approved_amount = decision.get("approved_amount", 0)
	requested_amount = decision.get("requested_amount", 0)
	interest_rate = decision.get("interest_rate", 0.0)
	tenure_months = state.get("tenure_months", 0)
	expected_emi = decision.get("expected_emi", 0.0)
	credit_score = decision.get("credit_score", 0)
	
	user_name = state.get("user_name") or "Customer"
	date_str = datetime.now().strftime("%B %d, %Y")
	
	letter = f"""
{'='*70}
LOAN SANCTION LETTER
{'='*70}

Date: {date_str}

To,
{user_name}

{'SUBJECT: SANCTION OF HOME LOAN' if approved else 'SUBJECT: LOAN APPLICATION DECISION'}

Dear {user_name.split()[0] if user_name else 'Customer'},

{'We are pleased to inform you that your loan application has been reviewed and approved.' if approved else f'We regret to inform you that your application has not been approved. Reason: {decision.get("rejection_reason", "Application criteria not met")}.'}

{'LOAN DETAILS:' if approved else ''}
{'='*70}"""
	
	if approved:
		letter += f"""
Requested Amount:     ₹{requested_amount:,.2f}
Sanctioned Amount:    ₹{approved_amount:,.2f}
Interest Rate (p.a.): {interest_rate:.2f}%
Loan Tenure:          {tenure_months} months ({tenure_months//12} years)
EMI:                  ₹{expected_emi:,.2f}
Credit Score:         {credit_score}/900

Terms and Conditions:
1. This sanction is valid for 90 days from the date of issue.
2. The loan is subject to submission of all required documents.
3. Interest rates are subject to change as per market conditions.
4. The EMI is calculated based on the current interest rate and may vary.
5. All terms are subject to final verification and approval.
"""
	
	letter += f"""
{'='*70}

Thank you for choosing our services.

Sincerely,
Loan Processing Department
{'='*70}
"""
	return letter


def node(state: LoanProcessState) -> LoanProcessState:
	"""
	Sanction Letter Generator: Generates an automated PDF sanction letter
	if all conditions are met using RAG-enhanced knowledge.
	"""
	messages: List[str] = state.get("messages", []) or []
	
	# Update current agent
	state["current_agent"] = NODE_NAME
	
	# Retrieve RAG context for sanction letter generation
	decision = state.get("underwriting_decision", {}) or {}
	approved = decision.get("approved", False)
	rag_query = f"sanction letter format terms conditions loan approval {approved}"
	rag_context = retrieve_agent_context(NODE_NAME, rag_query, k=3)
	
	# Store RAG context in state
	if state.get("rag_context") is None:
		state["rag_context"] = {}
	state["rag_context"][NODE_NAME] = rag_context
	
	messages.append(f"Sanction Letter Agent: Retrieved relevant knowledge context using RAG.")
	
	if not approved:
		messages.append(
			"Sanction Letter Agent: Loan not approved. Skipping sanction letter generation."
		)
		state["messages"] = messages
		return state
	
	messages.append("Sanction Letter Agent: Generating PDF sanction letter...")
	
	# Generate PDF sanction letter
	try:
		pdf_path = generate_pdf_sanction_letter(state)
		messages.append(f"Sanction Letter Agent: PDF generated successfully at {pdf_path}")
		
		# Also generate text version for state
		text_letter = generate_text_sanction_letter(state)
		
		state["sanction_letter_path"] = pdf_path
		state["sanction_letter"] = text_letter
		state["result"] = f"Sanction letter generated: {pdf_path}"
	except Exception as e:
		messages.append(f"Sanction Letter Agent: Error generating PDF - {str(e)}")
		# Fallback to text
		text_letter = generate_text_sanction_letter(state)
		state["sanction_letter"] = text_letter
		state["result"] = text_letter
	
	state["messages"] = messages
	return state


