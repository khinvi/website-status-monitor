#!/usr/bin/env python3
"""
Test script for the Flask API endpoints.
This script demonstrates how to interact with all the API endpoints.
"""

import requests
import json
import time
import sys

# API base URL
BASE_URL = "http://localhost:8080"

def print_response(response, title="Response"):
    """Pretty print API response."""
    print(f"\n{title}:")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Body: {json.dumps(response.json(), indent=2)}")
    except:
        print(f"Body: {response.text}")

def test_root_endpoint():
    """Test the root endpoint."""
    print("\n" + "="*60)
    print("Testing GET /")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/")
    print_response(response)

def test_config_endpoints():
    """Test configuration endpoints."""
    print("\n" + "="*60)
    print("Testing Configuration Endpoints")
    print("="*60)
    
    # Get current config
    print("\n1. Getting current configuration...")
    response = requests.get(f"{BASE_URL}/config")
    print_response(response, "GET /config")
    
    # Update config
    print("\n2. Updating configuration...")
    new_config = {
        "sampling_period": 5,
        "uptime_interval": 300  # 5 minutes
    }
    response = requests.post(f"{BASE_URL}/config", json=new_config)
    print_response(response, "POST /config")

def test_site_management():
    """Test site management endpoints."""
    print("\n" + "="*60)
    print("Testing Site Management Endpoints")
    print("="*60)
    
    test_sites = [
        "http://localhost:8080",
        "http://localhost:8081",
        "https://www.google.com",
        "https://httpbin.org/delay/1"
    ]
    
    # Add sites
    print("\n1. Adding sites...")
    for url in test_sites:
        response = requests.post(f"{BASE_URL}/sites", json={"url": url})
        print(f"Adding {url}: {response.status_code} - {response.json().get('message', 'No message')}")
    
    # List sites
    print("\n2. Listing all sites...")
    response = requests.get(f"{BASE_URL}/sites")
    print_response(response, "GET /sites")
    
    # Try to add duplicate
    print("\n3. Testing duplicate site addition...")
    response = requests.post(f"{BASE_URL}/sites", json={"url": test_sites[0]})
    print_response(response, "POST /sites (duplicate)")
    
    # Remove a site
    print("\n4. Removing a site...")
    response = requests.delete(f"{BASE_URL}/sites", json={"url": test_sites[-1]})
    print_response(response, "DELETE /sites")
    
    # Try to remove non-existent site
    print("\n5. Trying to remove non-existent site...")
    response = requests.delete(f"{BASE_URL}/sites", json={"url": "http://notmonitored.com"})
    print_response(response, "DELETE /sites (non-existent)")

def test_data_endpoint():
    """Test data retrieval endpoint."""
    print("\n" + "="*60)
    print("Testing Data Retrieval")
    print("="*60)
    
    print("\nWaiting 10 seconds for data collection...")
    time.sleep(10)
    
    print("\nGetting monitoring data...")
    response = requests.get(f"{BASE_URL}/data")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Timestamp: {data['timestamp']}")
        print(f"Uptime Interval: {data['uptime_interval']} seconds")
        print(f"Number of sites: {len(data['sites'])}")
        
        for url, site_data in data['sites'].items():
            stats = site_data['statistics']
            latest = site_data['latest']
            print(f"\n  {url}:")
            print(f"    Uptime: {stats['uptime_percentage']}%")
            print(f"    Avg Latency: {stats['average_latency']}s")
            print(f"    Checks: {stats['total_checks']} total ({stats['successful_checks']} success, {stats['failed_checks']} failed)")
            print(f"    Latest: {latest['status']} at {latest['timestamp']}")
    else:
        print_response(response)

def test_status_endpoint():
    """Test status endpoint."""
    print("\n" + "="*60)
    print("Testing Status Endpoint")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/status")
    print_response(response, "GET /status")

def test_control_endpoints():
    """Test control endpoints."""
    print("\n" + "="*60)
    print("Testing Control Endpoints")
    print("="*60)
    
    # Stop monitoring
    print("\n1. Stopping monitoring...")
    response = requests.post(f"{BASE_URL}/control/stop")
    print_response(response, "POST /control/stop")
    
    time.sleep(2)
    
    # Check status
    print("\n2. Checking status after stop...")
    response = requests.get(f"{BASE_URL}/status")
    status = response.json()
    print(f"Active sites: {status['active_sites']}")
    for url, info in status['sites'].items():
        print(f"  {url}: Thread alive? {info['thread_alive']}")
    
    # Start monitoring
    print("\n3. Starting monitoring...")
    response = requests.post(f"{BASE_URL}/control/start")
    print_response(response, "POST /control/start")
    
    time.sleep(2)
    
    # Check status again
    print("\n4. Checking status after start...")
    response = requests.get(f"{BASE_URL}/status")
    status = response.json()
    print(f"Active sites: {status['active_sites']}")
    for url, info in status['sites'].items():
        print(f"  {url}: Thread alive? {info['thread_alive']}")

def test_error_handling():
    """Test error handling."""
    print("\n" + "="*60)
    print("Testing Error Handling")
    print("="*60)
    
    # Invalid endpoint
    print("\n1. Testing invalid endpoint...")
    response = requests.get(f"{BASE_URL}/invalid")
    print_response(response, "GET /invalid")
    
    # Missing required field
    print("\n2. Testing missing required field...")
    response = requests.post(f"{BASE_URL}/sites", json={})
    print_response(response, "POST /sites (missing url)")
    
    # Invalid config values
    print("\n3. Testing invalid config values...")
    response = requests.post(f"{BASE_URL}/config", json={"sampling_period": -1})
    print_response(response, "POST /config (negative value)")

def main():
    """Run all tests."""
    print("="*60)
    print("Flask API Test Suite")
    print("="*60)
    print("\nMake sure the Flask app is running on http://localhost:5000")
    print("Run with: python app.py")
    print("\nStarting tests in 3 seconds...")
    time.sleep(3)
    
    try:
        # Test connection
        response = requests.get(f"{BASE_URL}/", timeout=2)
    except requests.exceptions.ConnectionError:
        print("\nError: Cannot connect to the API at http://localhost:5000")
        print("Please start the Flask app first with: python app.py")
        sys.exit(1)
    
    # Run tests
    test_root_endpoint()
    test_config_endpoints()
    test_site_management()
    test_data_endpoint()
    test_status_endpoint()
    test_control_endpoints()
    test_error_handling()
    
    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60)

if __name__ == "__main__":
    main()