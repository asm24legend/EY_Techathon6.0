"""
File Upload Server - Mock API for Salary Slip Upload
Simulates file upload functionality for salary slips (dummy PDF/image).
"""

from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.utils import secure_filename
from typing import Dict
import os
import uuid
from datetime import datetime
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from servers.customer_data import get_customer_by_phone, get_customer_by_id
import random

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory store for uploaded files (mock database)
upload_store: Dict[str, Dict] = {}


def allowed_file(filename: str) -> bool:
	"""Check if file extension is allowed."""
	return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def parse_salary_slip(filename: str, file_path: str, customer: Dict = None) -> Dict:
	"""
	Mock salary slip parsing.
	In a real scenario, this would use OCR or PDF parsing.
	"""
	# Generate mock parsed data
	# In reality, this would extract data from the uploaded file
	random.seed(hash(filename) % 1000)
	
	# Use customer salary if available, otherwise generate
	if customer:
		base_salary = customer["salary"]
	else:
		base_salary = 50000 + (hash(filename) % 150000)
	
	parsed_data = {
		"employer_name": f"MockCorp {random.choice(['Pvt Ltd', 'Inc', 'Limited'])}",
		"employee_name": customer["name"] if customer else "Employee Name",
		"employee_id": f"EMP{random.randint(10000, 99999)}",
		"gross_salary": base_salary,
		"net_salary": round(base_salary * 0.75, 2),  # After deductions
		"currency": "INR",
		"pay_period": "Monthly",
		"pay_date": datetime.now().strftime("%Y-%m-%d"),
		"deductions": {
			"pf": round(base_salary * 0.12, 2),
			"tax": round(base_salary * 0.10, 2),
			"other": round(base_salary * 0.03, 2)
		},
		"parsed_at": datetime.now().isoformat(),
		"parsing_confidence": round(0.85 + (hash(filename) % 15) / 100, 2)
	}
	
	return parsed_data


@app.route('/health', methods=['GET'])
def health():
	"""Health check endpoint."""
	return jsonify({"status": "healthy", "service": "File Upload Server"})


@app.route('/upload/salary-slip', methods=['POST'])
def upload_salary_slip():
	"""
	Upload salary slip file.
	Expected: multipart/form-data with 'file' field and optional 'phone' or 'customer_id'
	"""
	if 'file' not in request.files:
		return jsonify({"error": "No file provided"}), 400
	
	file = request.files['file']
	phone = request.form.get('phone')
	customer_id = request.form.get('customer_id')
	
	if file.filename == '':
		return jsonify({"error": "No file selected"}), 400
	
	if not allowed_file(file.filename):
		return jsonify({
			"error": f"File type not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
		}), 400
	
	# Check file size
	file.seek(0, os.SEEK_END)
	file_size = file.tell()
	file.seek(0)
	
	if file_size > MAX_FILE_SIZE:
		return jsonify({"error": f"File size exceeds maximum of {MAX_FILE_SIZE / (1024*1024)}MB"}), 400
	
	# Get customer if phone/customer_id provided
	customer = None
	if phone:
		normalized_phone = phone.strip().replace(" ", "").replace("-", "")
		customer = get_customer_by_phone(normalized_phone)
	elif customer_id:
		customer = get_customer_by_id(customer_id)
	
	# Save file
	filename = secure_filename(file.filename)
	unique_filename = f"{uuid.uuid4()}_{filename}"
	file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
	file.save(file_path)
	
	# Parse salary slip (mock)
	parsed_data = parse_salary_slip(filename, file_path, customer)
	
	# Store upload record
	upload_id = str(uuid.uuid4())
	upload_store[upload_id] = {
		"upload_id": upload_id,
		"original_filename": filename,
		"stored_filename": unique_filename,
		"file_path": file_path,
		"file_size": file_size,
		"file_type": filename.rsplit('.', 1)[1].lower(),
		"customer_id": customer["customer_id"] if customer else None,
		"phone": phone,
		"uploaded_at": datetime.now().isoformat(),
		"parsed_data": parsed_data
	}
	
	return jsonify({
		"upload_id": upload_id,
		"message": "File uploaded successfully",
		"filename": filename,
		"file_size": file_size,
		"uploaded_at": datetime.now().isoformat(),
		"parsed_data": parsed_data
	})


@app.route('/upload/<upload_id>', methods=['GET'])
def get_upload_details(upload_id: str):
	"""Get details of an uploaded file."""
	if upload_id not in upload_store:
		return jsonify({"error": "Upload not found"}), 404
	
	upload_record = upload_store[upload_id].copy()
	# Don't expose full file path for security
	upload_record.pop("file_path", None)
	return jsonify(upload_record)


@app.route('/upload/<upload_id>/parsed', methods=['GET'])
def get_parsed_data(upload_id: str):
	"""Get parsed salary slip data."""
	if upload_id not in upload_store:
		return jsonify({"error": "Upload not found"}), 404
	
	return jsonify({
		"upload_id": upload_id,
		"parsed_data": upload_store[upload_id]["parsed_data"]
	})


@app.route('/uploads', methods=['GET'])
def list_uploads():
	"""List all uploads (with optional filtering)."""
	phone = request.args.get('phone')
	customer_id = request.args.get('customer_id')
	
	uploads = []
	for upload_id, record in upload_store.items():
		if phone and record.get("phone") != phone:
			continue
		if customer_id and record.get("customer_id") != customer_id:
			continue
		
		# Return summary without file path
		summary = {
			"upload_id": upload_id,
			"original_filename": record["original_filename"],
			"file_type": record["file_type"],
			"file_size": record["file_size"],
			"customer_id": record.get("customer_id"),
			"uploaded_at": record["uploaded_at"]
		}
		uploads.append(summary)
	
	return jsonify({"uploads": uploads, "count": len(uploads)})


if __name__ == '__main__':
	import random
	port = int(os.environ.get('PORT', 5004))
	print(f"File Upload Server starting on http://localhost:{port}")
	print(f"Available endpoints:")
	print(f"  GET  /health")
	print(f"  POST /upload/salary-slip")
	print(f"  GET  /upload/<upload_id>")
	print(f"  GET  /upload/<upload_id>/parsed")
	print(f"  GET  /uploads")
	app.run(host='0.0.0.0', port=port, debug=True)

