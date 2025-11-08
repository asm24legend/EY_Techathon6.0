"""
Server Orchestrator - Runs all mock servers
Main entry point to start all mock APIs (CRM, Credit Bureau, Offer Mart, File Upload)
"""

from __future__ import annotations

import os
import sys
import threading
import time
from typing import List

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def run_server(server_module: str, port: int):
	"""Run a Flask server in a separate thread."""
	def run():
		os.environ['PORT'] = str(port)
		if server_module == 'crm_server':
			from servers.crm_server import app
		elif server_module == 'credit_bureau_api':
			from servers.credit_bureau_api import app
		elif server_module == 'offer_mart_server':
			from servers.offer_mart_server import app
		elif server_module == 'file_upload_server':
			from servers.file_upload_server import app
		else:
			print(f"Unknown server module: {server_module}")
			return
		
		app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
	
	thread = threading.Thread(target=run, daemon=True)
	thread.start()
	return thread


def main():
	"""Start all mock servers."""
	print("=" * 80)
	print("MOCK SERVERS ORCHESTRATOR")
	print("=" * 80)
	print("\nStarting all mock servers...\n")
	
	# Server configuration
	servers = [
		("CRM Server", "crm_server", 5001),
		("Credit Bureau API", "credit_bureau_api", 5002),
		("Offer Mart Server", "offer_mart_server", 5003),
		("File Upload Server", "file_upload_server", 5004),
	]
	
	threads = []
	
	# Start all servers
	for server_name, server_module, port in servers:
		print(f"Starting {server_name} on port {port}...")
		thread = run_server(server_module, port)
		threads.append(thread)
		time.sleep(1)  # Small delay between starts
	
	# Wait a bit for servers to start
	time.sleep(2)
	
	print("\n" + "=" * 80)
	print("ALL SERVERS STARTED")
	print("=" * 80)
	print("\nAvailable servers:")
	print("  - CRM Server:          http://localhost:5001")
	print("  - Credit Bureau API:   http://localhost:5002")
	print("  - Offer Mart Server:   http://localhost:5003")
	print("  - File Upload Server:  http://localhost:5004")
	print("\nPress Ctrl+C to stop all servers...\n")
	
	# Keep main thread alive
	try:
		while True:
			time.sleep(1)
	except KeyboardInterrupt:
		print("\n\nShutting down all servers...")
		sys.exit(0)


if __name__ == '__main__':
	main()

