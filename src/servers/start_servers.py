#!/usr/bin/env python3
"""
Quick start script for all mock servers
Usage: python src/servers/start_servers.py
"""

import subprocess
import sys
import os
import time

def start_server(name, script, port):
	"""Start a server in a subprocess."""
	print(f"Starting {name} on port {port}...")
	env = os.environ.copy()
	env['PORT'] = str(port)
	process = subprocess.Popen(
		[sys.executable, script],
		env=env,
		stdout=subprocess.PIPE,
		stderr=subprocess.PIPE
	)
	return process

def main():
	"""Start all servers."""
	base_dir = os.path.dirname(os.path.abspath(__file__))
	
	servers = [
		("CRM Server", os.path.join(base_dir, "crm_server.py"), 5001),
		("Credit Bureau API", os.path.join(base_dir, "credit_bureau_api.py"), 5002),
		("Offer Mart Server", os.path.join(base_dir, "offer_mart_server.py"), 5003),
		("File Upload Server", os.path.join(base_dir, "file_upload_server.py"), 5004),
	]
	
	processes = []
	
	print("=" * 80)
	print("STARTING ALL MOCK SERVERS")
	print("=" * 80)
	print()
	
	for name, script, port in servers:
		process = start_server(name, script, port)
		processes.append((name, process, port))
		time.sleep(0.5)
	
	time.sleep(2)
	
	print()
	print("=" * 80)
	print("ALL SERVERS STARTED")
	print("=" * 80)
	print()
	print("Available servers:")
	for name, _, port in processes:
		print(f"  - {name}: http://localhost:{port}")
	print()
	print("Press Ctrl+C to stop all servers...")
	print()
	
	try:
		# Wait for all processes
		for name, process, _ in processes:
			process.wait()
	except KeyboardInterrupt:
		print("\nShutting down all servers...")
		for name, process, _ in processes:
			process.terminate()
			process.wait()
		print("All servers stopped.")

if __name__ == '__main__':
	main()

