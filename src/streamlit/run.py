#!/usr/bin/env python3
"""
Quick launcher script for Streamlit app
Usage: python src/streamlit/run.py
"""

import subprocess
import sys
import os

def main():
	"""Launch Streamlit app."""
	app_path = os.path.join(os.path.dirname(__file__), "app.py")
	
	print("=" * 60)
	print("Starting Streamlit Loan Processing System...")
	print("=" * 60)
	print(f"App path: {app_path}")
	print("\nThe app will open in your browser.")
	print("Press Ctrl+C to stop the server.\n")
	
	try:
		subprocess.run([
			sys.executable,
			"-m",
			"streamlit",
			"run",
			app_path,
			"--server.headless",
			"false"
		])
	except KeyboardInterrupt:
		print("\n\nShutting down Streamlit app...")

if __name__ == "__main__":
	main()

