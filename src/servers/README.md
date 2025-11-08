# Mock Servers

This directory contains mock servers and APIs for the loan processing system.

## Servers

### 1. CRM Server (`crm_server.py`)
Mock CRM server providing customer KYC data.

**Port:** 5001

**Endpoints:**
- `GET /health` - Health check
- `GET /customers` - Get all customers
- `GET /customers/<customer_id>` - Get customer by ID
- `GET /kyc/phone/<phone>` - Get KYC data by phone
- `POST /kyc/verify` - Verify KYC details

**Example:**
```bash
curl http://localhost:5001/kyc/phone/9876500001
```

### 2. Credit Bureau API (`credit_bureau_api.py`)
Mock credit bureau API for fetching credit scores.

**Port:** 5002

**Endpoints:**
- `GET /health` - Health check
- `GET /credit/score?phone=...` - Get credit score by phone
- `GET /credit/history?phone=...` - Get credit history
- `POST /credit/batch` - Get batch credit scores

**Example:**
```bash
curl http://localhost:5002/credit/score?phone=9876500001
```

### 3. Offer Mart Server (`offer_mart_server.py`)
Mock server for pre-approved loan offers.

**Port:** 5003

**Endpoints:**
- `GET /health` - Health check
- `GET /offers?phone=...` - Get offers by phone
- `POST /offers` - Get offers with custom parameters
- `GET /offers/<offer_id>` - Get offer details

**Example:**
```bash
curl http://localhost:5003/offers?phone=9876500001
```

### 4. File Upload Server (`file_upload_server.py`)
Mock server for salary slip file uploads.

**Port:** 5004

**Endpoints:**
- `GET /health` - Health check
- `POST /upload/salary-slip` - Upload salary slip
- `GET /upload/<upload_id>` - Get upload details
- `GET /upload/<upload_id>/parsed` - Get parsed salary data
- `GET /uploads` - List all uploads

**Example:**
```bash
curl -X POST -F "file=@salary_slip.pdf" -F "phone=9876500001" http://localhost:5004/upload/salary-slip
```

## Customer Data

### Synthetic Customer Data (`customer_data.py`)
Generates realistic dummy data for 15+ customers with:
- Name, age, city
- Phone, email, address
- Salary
- Credit score (deterministic based on phone)
- Pre-approved loan limit
- Current loan details

**Usage:**
```python
from servers.customer_data import get_all_customers, get_customer_by_phone

# Get all customers
customers = get_all_customers()

# Get customer by phone
customer = get_customer_by_phone("9876500001")
```

## Running Servers

### Option 1: Run All Servers Together
```bash
python src/servers/server_orchestrator.py
```

This will start all servers on their respective ports.

### Option 2: Run Individual Servers
```bash
# CRM Server
python src/servers/crm_server.py

# Credit Bureau API
python src/servers/credit_bureau_api.py

# Offer Mart Server
python src/servers/offer_mart_server.py

# File Upload Server
python src/servers/file_upload_server.py
```

### Option 3: Using Flask CLI
```bash
export FLASK_APP=src/servers/crm_server.py
flask run --port 5001
```

## Installation

Install required dependencies:
```bash
pip install -r src/servers/requirements.txt
```

## Testing

### Test CRM Server
```bash
# Get all customers
curl http://localhost:5001/customers

# Get customer by phone
curl http://localhost:5001/kyc/phone/9876500001

# Verify KYC
curl -X POST http://localhost:5001/kyc/verify \
  -H "Content-Type: application/json" \
  -d '{"phone": "9876500001", "address": "123 Main Street, Mumbai"}'
```

### Test Credit Bureau API
```bash
# Get credit score
curl http://localhost:5002/credit/score?phone=9876500001

# Get credit history
curl http://localhost:5002/credit/history?phone=9876500001
```

### Test Offer Mart Server
```bash
# Get offers
curl http://localhost:5003/offers?phone=9876500001

# Get offers with custom parameters
curl -X POST http://localhost:5003/offers \
  -H "Content-Type: application/json" \
  -d '{"phone": "9876500001", "requested_amount": 500000, "tenure_months": 60}'
```

### Test File Upload Server
```bash
# Upload salary slip
curl -X POST -F "file=@salary_slip.pdf" -F "phone=9876500001" \
  http://localhost:5004/upload/salary-slip

# Get upload details
curl http://localhost:5004/upload/<upload_id>
```

## Customer Data Structure

Each customer has the following structure:
```json
{
  "customer_id": "ABC12345",
  "name": "Rajesh Kumar",
  "age": 35,
  "city": "Mumbai",
  "phone": "9876500001",
  "email": "rajesh.kumar@example.com",
  "address": "123 Main Street, Mumbai",
  "salary": 150000.0,
  "credit_score": 750,
  "pre_approved_limit": 14400000.0,
  "current_loans": [
    {
      "type": "Home Loan",
      "principal": 8000000.0,
      "outstanding": 5000000.0,
      "emi": 45000.0,
      "tenure_remaining_months": 180,
      "interest_rate": 8.5,
      "status": "Active"
    }
  ],
  "total_outstanding_loans": 5000000.0,
  "total_monthly_emi": 45000.0
}
```

## Notes

- All servers use in-memory storage (data is lost on restart)
- Credit scores are deterministic (same phone = same score)
- File uploads are stored in the `uploads/` directory
- All servers support CORS for cross-origin requests
- Customer data is generated synthetically but realistic

## Integration with Agents

These servers are used by the agent system:
- **CRM Server**: Used by `verification_agent.py`
- **Credit Bureau API**: Used by `underwriting_agent.py`
- **Offer Mart Server**: Can be used for pre-approved offers
- **File Upload Server**: Used for salary slip verification

Update the agent utility functions in `src/agents/utils.py` to use these API endpoints instead of local functions.

