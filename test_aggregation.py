#!/usr/bin/env python3
"""
Test script for PoCL aggregation functionality
Tests the web interface API endpoints
"""

import requests
import json
import time
import sys

# Configuration
BASE_URL = "http://localhost:5004"
API_BASE = f"{BASE_URL}/api"

def test_api_endpoint(endpoint, method="GET", data=None):
    """Test an API endpoint"""
    url = f"{API_BASE}/{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=10)
        else:
            print(f"❌ Unsupported method: {method}")
            return False
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ {endpoint}: {result.get('message', 'Success')}")
            return True
        else:
            print(f"❌ {endpoint}: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"❌ {endpoint}: Connection failed - is the server running?")
        return False
    except Exception as e:
        print(f"❌ {endpoint}: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🧪 Testing PoCL Web Interface API Endpoints")
    print("=" * 50)
    
    # Test basic endpoints
    endpoints = [
        ("system_info", "GET"),
        ("aggregation_status", "GET"),
        ("node_status", "GET"),
    ]
    
    print("\n📊 Testing basic endpoints...")
    basic_success = 0
    for endpoint, method in endpoints:
        if test_api_endpoint(endpoint, method):
            basic_success += 1
    
    print(f"\n📈 Basic endpoints: {basic_success}/{len(endpoints)} passed")
    
    # Test aggregation endpoints
    print("\n🔄 Testing aggregation endpoints...")
    aggregation_endpoints = [
        ("start_aggregation", "POST"),
        ("stop_aggregation", "POST"),
        ("pause_aggregation", "POST"),
    ]
    
    agg_success = 0
    for endpoint, method in endpoints:
        if test_api_endpoint(endpoint, method):
            agg_success += 1
    
    print(f"📈 Aggregation endpoints: {agg_success}/{len(aggregation_endpoints)} passed")
    
    # Test node management endpoints
    print("\n🖥️ Testing node management endpoints...")
    node_endpoints = [
        ("ping_node/nodeA", "GET"),
        ("disconnect_node/nodeA", "POST"),
    ]
    
    node_success = 0
    for endpoint, method in node_endpoints:
        if test_api_endpoint(endpoint, method):
            node_success += 1
    
    print(f"📈 Node management endpoints: {node_success}/{len(node_endpoints)} passed")
    
    # Summary
    total_tests = len(endpoints) + len(aggregation_endpoints) + len(node_endpoints)
    total_success = basic_success + agg_success + node_success
    
    print("\n" + "=" * 50)
    print(f"📊 Test Summary: {total_success}/{total_tests} endpoints working")
    
    if total_success == total_tests:
        print("🎉 All tests passed! The web interface should work correctly.")
    else:
        print("⚠️ Some tests failed. Check the server logs for details.")
    
    return total_success == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
