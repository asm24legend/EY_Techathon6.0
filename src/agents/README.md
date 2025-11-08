# Hierarchical Agentic RAG Orchestration System

This module implements a hierarchical agentic RAG (Retrieval Augmented Generation) orchestration system for loan processing using LangGraph.

## Architecture

### Master Agent (Orchestrator)
The **Master Agent** coordinates the workflow and routes requests to worker agents based on the current state. It uses hierarchical orchestration logic to:
- Determine which worker agent should be invoked next
- Track agent execution chain
- Make routing decisions based on workflow state
- Coordinate between multiple worker agents

### Worker Agents
Each worker agent has its own RAG system with domain-specific knowledge:

1. **Sales Agent** (`sales_agent.py`)
   - Negotiates loan terms (amount, tenure, interest rates)
   - Discusses customer needs
   - Uses RAG to retrieve relevant product information and negotiation guidelines

2. **Verification Agent** (`verification_agent.py`)
   - Confirms KYC details (phone, address) from CRM
   - Uses RAG to understand verification processes and requirements

3. **Underwriting Agent** (`underwriting_agent.py`)
   - Fetches credit score from credit bureau API
   - Validates eligibility using complex business rules
   - Uses RAG to retrieve underwriting guidelines and risk assessment criteria

4. **Sanction Letter Agent** (`sanction_letter_agent.py`)
   - Generates PDF sanction letters for approved loans
   - Uses RAG to retrieve letter format and terms requirements

## RAG System

### Knowledge Bases
Each agent has its own knowledge base stored in `rag_utils.py`:
- **SALES_KNOWLEDGE_BASE**: Loan products, interest rates, tenure options, EMI calculations
- **VERIFICATION_KNOWLEDGE_BASE**: KYC processes, CRM data structure, verification rules
- **UNDERWRITING_KNOWLEDGE_BASE**: Credit scores, eligibility rules, risk assessment
- **SANCTION_LETTER_KNOWLEDGE_BASE**: Letter formats, terms and conditions, requirements

### Vector Stores
- Uses FAISS (Facebook AI Similarity Search) for vector storage
- Uses HuggingFace embeddings (sentence-transformers/all-MiniLM-L6-v2)
- Falls back to simple keyword-based search if LangChain/FAISS not available

## Workflow

The workflow follows this sequence:

```
1. Master Agent (Entry Point)
   ↓
2. Verification Agent (KYC Verification)
   ↓
3. Master Agent (Routing Decision)
   ↓
4. Sales Agent (Loan Terms Negotiation)
   ↓
5. Master Agent (Routing Decision)
   ↓
6. Underwriting Agent (Eligibility Assessment)
   ↓
7. Master Agent (Routing Decision)
   ↓
8. Sanction Letter Agent (If Approved)
   ↓
9. Master Agent (Workflow Complete)
   ↓
10. END
```

## Usage

### Basic Usage

```python
from src.agents import get_workflow_app, LoanProcessState

# Initialize state
initial_state: LoanProcessState = {
    "query": "I want to apply for a home loan",
    "user_name": "John Doe",
    "phone": "9876543210",
    "email": "john@example.com",
    "loan_amount": 3000000.0,
    "tenure_months": 240,
    "salary": 150000.0,
    "messages": [],
    "rag_context": {},
    "agent_chain": [],
    "documents_uploaded": True,
}

# Get workflow app
app = get_workflow_app()

# Execute workflow
if hasattr(app, 'invoke'):
    # LangGraph app
    final_state = app.invoke(initial_state)
else:
    # Simple workflow
    final_state = app(initial_state)

# Access results
print(final_state.get("result"))
print(final_state.get("underwriting_decision"))
```

### Example

See `example_usage.py` for a complete example.

## State Management

The `LoanProcessState` includes:
- **User Input Fields**: query, user_input, user_name, phone, email, address
- **Loan Details**: loan_amount, tenure_months, interest_rate, salary
- **RAG Context**: rag_context (per-agent context), current_agent, agent_chain
- **Agent Outputs**: sales_data, verification_data, underwriting_decision, sanction_letter
- **Final Result**: result

## Dependencies

Install required dependencies:
```bash
pip install -r requirements.txt
```

Key dependencies:
- `langgraph`: Graph-based agent orchestration
- `langchain`: RAG framework
- `faiss-cpu`: Vector store
- `sentence-transformers`: Embeddings
- `reportlab`: PDF generation

## Features

### Hierarchical Orchestration
- Master agent coordinates worker agents
- Dynamic routing based on state
- Agent execution tracking

### RAG-Enhanced Agents
- Each agent retrieves relevant context from its knowledge base
- Context-aware decision making
- Domain-specific knowledge bases

### Flexible Workflow
- LangGraph-based orchestration (if available)
- Simple sequential fallback (if LangGraph not available)
- Conditional routing based on state

## File Structure

```
src/agents/
├── __init__.py              # Package exports
├── types.py                 # LoanProcessState definition
├── rag_utils.py             # RAG system and knowledge bases
├── graph.py                 # LangGraph workflow orchestrator
├── master_agent.py          # Master orchestrator agent
├── sales_agent.py           # Sales/negotiation agent
├── verification_agent.py    # KYC verification agent
├── underwriting_agent.py    # Underwriting/eligibility agent
├── sanction_letter_agent.py # Sanction letter generator
├── utils.py                 # Utility functions (CRM, credit bureau)
└── example_usage.py         # Usage examples
```

## Extending the System

### Adding a New Agent

1. Create agent file (e.g., `new_agent.py`)
2. Implement `node(state: LoanProcessState) -> LoanProcessState`
3. Add RAG context retrieval using `retrieve_agent_context()`
4. Add agent to workflow in `graph.py`
5. Update master agent routing logic

### Adding Knowledge Base Content

1. Add knowledge base string to `rag_utils.py`
2. Create RAG system instance
3. Agent will automatically retrieve relevant context

## Notes

- The system falls back to simple keyword-based search if vector stores are not available
- All agents use RAG to enhance their decision-making with domain knowledge
- The master agent maintains the agent execution chain for tracking and debugging
- Workflow state is immutable-friendly (agents return new state dictionaries)

