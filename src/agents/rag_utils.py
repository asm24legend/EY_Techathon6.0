from __future__ import annotations

import os
from typing import List, Dict, Optional
from pathlib import Path

try:
	from langchain.embeddings import HuggingFaceEmbeddings
	from langchain.vectorstores import FAISS
	from langchain.text_splitter import RecursiveCharacterTextSplitter
	from langchain.docstore.document import Document
	LANGCHAIN_AVAILABLE = True
except ImportError:
	try:
		from langchain_community.embeddings import HuggingFaceEmbeddings
		from langchain_community.vectorstores import FAISS
		from langchain.text_splitter import RecursiveCharacterTextSplitter
		from langchain.docstore.document import Document
		LANGCHAIN_AVAILABLE = True
	except ImportError:
		LANGCHAIN_AVAILABLE = False

# Fallback to simple in-memory storage if langchain not available
if not LANGCHAIN_AVAILABLE:
	from typing import Any
	import hashlib


# Knowledge bases for each agent domain
SALES_KNOWLEDGE_BASE = """
Home Loan Products:
- Home Purchase Loan: For buying a new or resale property
- Home Construction Loan: For building a house on own land
- Home Improvement Loan: For renovating or repairing existing home
- Home Extension Loan: For extending or adding to existing home
- Plot Loan: For purchasing a plot of land

Interest Rate Guidelines:
- Base interest rates range from 8.5% to 12% per annum
- Rates depend on credit score, loan amount, and tenure
- Excellent credit (750+): 0.5% reduction
- Good credit (700-749): 0.25% reduction
- Large loans (50L+): Additional 0.25% reduction
- Minimum interest rate: 7.0%

Loan Tenure:
- Minimum tenure: 5 years
- Maximum tenure: 30 years
- Common tenures: 10, 15, 20, 25 years
- Longer tenure = lower EMI but higher total interest

EMI Calculation:
- EMI = [P × R × (1+R)^N] / [(1+R)^N - 1]
- P = Principal loan amount
- R = Monthly interest rate (annual rate / 12 / 100)
- N = Loan tenure in months

Negotiation Tips:
- Higher loan amounts typically get better rates
- Existing customers may get preferential rates
- Salaried individuals often get better rates than self-employed
- Property location and type affect interest rates
"""

VERIFICATION_KNOWLEDGE_BASE = """
KYC Verification Process:
- Phone number verification is mandatory
- Address verification matches against CRM database
- Email verification for communication
- Aadhaar card verification for identity
- PAN card verification for financial records

CRM Data Structure:
- Customer records stored by phone number
- Each record contains: name, phone, address, email
- Address format: Street, City, State, PIN Code
- Phone numbers are normalized (remove spaces/dashes)

Verification Rules:
- Phone must match CRM exactly (normalized)
- Address can have minor variations (case, punctuation)
- Missing records require manual verification
- Failed verification blocks loan processing

Document Requirements:
- Valid ID proof (Aadhaar, PAN, Passport)
- Address proof (Utility bill, Bank statement)
- Income proof (Salary slips, IT returns)
- Property documents (if applicable)
"""

UNDERWRITING_KNOWLEDGE_BASE = """
Credit Score Guidelines:
- Credit score range: 300-900
- Minimum acceptable score: 700
- Excellent: 750-900 (best rates)
- Good: 700-749 (standard rates)
- Fair: 650-699 (higher rates, limited approval)
- Poor: Below 650 (typically rejected)

Pre-Approved Limit Calculation:
- Base multiplier: 8x annual salary
- Excellent credit (800+): 9.6x annual salary
- Very good credit (750-799): 8.8x annual salary
- Good credit (700-749): 8x annual salary
- Fair credit (650-699): 6.4x annual salary
- Poor credit (below 650): 4.8x annual salary

Eligibility Rules:
1. Credit score must be ≥ 700
2. Loan amount ≤ pre-approved limit: Instant approval
3. Loan amount ≤ 2× pre-approved limit: Requires salary slip, EMI ≤ 50% salary
4. Loan amount > 2× pre-approved limit: Rejected
5. EMI must not exceed 50% of monthly salary

EMI Affordability:
- Maximum EMI: 50% of monthly salary
- Recommended EMI: 30-40% of monthly salary
- Formula: EMI = [P × R × (1+R)^N] / [(1+R)^N - 1]

Risk Assessment:
- Low risk: Credit score 750+, EMI < 30% salary
- Medium risk: Credit score 700-749, EMI 30-50% salary
- High risk: Credit score < 700 or EMI > 50% salary
"""

SANCTION_LETTER_KNOWLEDGE_BASE = """
Sanction Letter Requirements:
- Generated only for approved loans
- Must include all loan terms and conditions
- Valid for 90 days from issue date
- Subject to document verification

Required Information:
- Customer name and contact details
- Sanctioned loan amount
- Interest rate (fixed or floating)
- Loan tenure
- EMI amount
- Credit score
- Terms and conditions

Standard Terms:
1. Sanction valid for 90 days
2. Subject to submission of all documents
3. Interest rates subject to market conditions
4. EMI calculated based on current rate
5. Final approval subject to verification

Document Format:
- Official letterhead
- Date of issue
- Customer details
- Loan details table
- Terms and conditions section
- Authorized signature

Rejection Letter:
- Must state reason for rejection
- Credit score below threshold
- Loan amount exceeds limit
- EMI exceeds affordability
- Incomplete documentation
"""


class SimpleVectorStore:
	"""Simple in-memory vector store fallback when langchain not available."""
	
	def __init__(self, documents: List[str]):
		self.documents = documents
		self.index: Dict[str, List[str]] = {}
		self._build_index()
	
	def _build_index(self):
		"""Build simple keyword index."""
		for i, doc in enumerate(self.documents):
			words = doc.lower().split()
			for word in words:
				if word not in self.index:
					self.index[word] = []
				if i not in self.index[word]:
					self.index[word].append(i)
	
	def similarity_search(self, query: str, k: int = 3) -> List[str]:
		"""Simple keyword-based search."""
		query_words = query.lower().split()
		scores: Dict[int, int] = {}
		
		for word in query_words:
			if word in self.index:
				for doc_idx in self.index[word]:
					scores[doc_idx] = scores.get(doc_idx, 0) + 1
		
		# Sort by score and return top k
		sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
		results = []
		for doc_idx, score in sorted_docs[:k]:
			if doc_idx < len(self.documents):
				results.append(self.documents[doc_idx])
		
		# If no matches, return first k documents
		if not results:
			results = self.documents[:k]
		
		return results


class RAGSystem:
	"""RAG system for agent knowledge retrieval."""
	
	def __init__(self, knowledge_base: str, agent_name: str):
		self.agent_name = agent_name
		self.knowledge_base = knowledge_base
		self.vector_store: Optional[Any] = None
		self._initialize_vector_store()
	
	def _initialize_vector_store(self):
		"""Initialize vector store with knowledge base."""
		if not LANGCHAIN_AVAILABLE:
			# Use simple fallback - split into chunks manually
			chunk_size = 500
			chunks = [
				self.knowledge_base[i:i+chunk_size] 
				for i in range(0, len(self.knowledge_base), chunk_size)
			]
			if not chunks:
				chunks = [self.knowledge_base]
			self.vector_store = SimpleVectorStore(chunks)
			return
		
		try:
			# Use FAISS with HuggingFace embeddings
			embeddings = HuggingFaceEmbeddings(
				model_name="sentence-transformers/all-MiniLM-L6-v2"
			)
			
			# Split documents
			text_splitter = RecursiveCharacterTextSplitter(
				chunk_size=500,
				chunk_overlap=50
			)
			documents = [Document(page_content=text) for text in text_splitter.split_text(self.knowledge_base)]
			
			# Create vector store
			self.vector_store = FAISS.from_documents(documents, embeddings)
		except Exception as e:
			# Fallback to simple store
			print(f"Warning: Could not initialize FAISS vector store: {e}. Using simple fallback.")
			chunks = [self.knowledge_base[i:i+500] for i in range(0, len(self.knowledge_base), 500)]
			self.vector_store = SimpleVectorStore(chunks)
	
	def retrieve_context(self, query: str, k: int = 3) -> str:
		"""Retrieve relevant context from knowledge base."""
		if not self.vector_store:
			return self.knowledge_base[:1000]  # Return first 1000 chars as fallback
		
		try:
			if LANGCHAIN_AVAILABLE and hasattr(self.vector_store, 'similarity_search'):
				docs = self.vector_store.similarity_search(query, k=k)
				context = "\n\n".join([doc.page_content if hasattr(doc, 'page_content') else str(doc) for doc in docs])
			else:
				# Simple vector store
				contexts = self.vector_store.similarity_search(query, k=k)
				context = "\n\n".join(contexts)
			
			return context
		except Exception as e:
			print(f"Error retrieving context: {e}")
			return self.knowledge_base[:1000]


# Initialize RAG systems for each agent
_sales_rag: Optional[RAGSystem] = None
_verification_rag: Optional[RAGSystem] = None
_underwriting_rag: Optional[RAGSystem] = None
_sanction_rag: Optional[RAGSystem] = None


def get_sales_rag() -> RAGSystem:
	"""Get or create sales agent RAG system."""
	global _sales_rag
	if _sales_rag is None:
		_sales_rag = RAGSystem(SALES_KNOWLEDGE_BASE, "sales_agent")
	return _sales_rag


def get_verification_rag() -> RAGSystem:
	"""Get or create verification agent RAG system."""
	global _verification_rag
	if _verification_rag is None:
		_verification_rag = RAGSystem(VERIFICATION_KNOWLEDGE_BASE, "verification_agent")
	return _verification_rag


def get_underwriting_rag() -> RAGSystem:
	"""Get or create underwriting agent RAG system."""
	global _underwriting_rag
	if _underwriting_rag is None:
		_underwriting_rag = RAGSystem(UNDERWRITING_KNOWLEDGE_BASE, "underwriting_agent")
	return _underwriting_rag


def get_sanction_rag() -> RAGSystem:
	"""Get or create sanction letter agent RAG system."""
	global _sanction_rag
	if _sanction_rag is None:
		_sanction_rag = RAGSystem(SANCTION_LETTER_KNOWLEDGE_BASE, "sanction_letter_agent")
	return _sanction_rag


def retrieve_agent_context(agent_name: str, query: str, k: int = 3) -> str:
	"""
	Retrieve context for a specific agent using RAG.
	
	Args:
		agent_name: Name of the agent (sales_agent, verification_agent, etc.)
		query: Query string for retrieval
		k: Number of documents to retrieve
		
	Returns:
		Retrieved context string
	"""
	rag_map = {
		"sales_agent": get_sales_rag,
		"verification_agent": get_verification_rag,
		"underwriting_agent": get_underwriting_rag,
		"sanction_letter_agent": get_sanction_rag,
	}
	
	if agent_name in rag_map:
		rag_system = rag_map[agent_name]()
		return rag_system.retrieve_context(query, k)
	
	return ""

