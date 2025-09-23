#!/usr/bin/env python3
"""Test script for frontend-backend integration.

This script tests the key API endpoints that the frontend uses
to ensure they're working correctly.
"""

import asyncio
import aiohttp
import json
import sys
from typing import Dict, Any


class FrontendIntegrationTester:
    """Test frontend-backend integration."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def test_health_endpoints(self) -> Dict[str, bool]:
        """Test health endpoints."""
        results = {}
        
        try:
            # Test API Gateway health
            async with self.session.get(f"{self.base_url}/health") as response:
                results["api_gateway_health"] = response.status == 200
                if response.status == 200:
                    data = await response.json()
                    results["api_gateway_status"] = data.get("status") == "ok"
            
            # Test API Gateway readiness
            async with self.session.get(f"{self.base_url}/ready") as response:
                results["api_gateway_ready"] = response.status == 200
                if response.status == 200:
                    data = await response.json()
                    results["api_gateway_dependencies"] = data.get("dependencies", {})
        
        except Exception as e:
            print(f"Health check failed: {e}")
            results["health_error"] = str(e)
        
        return results
    
    async def test_cases_api(self) -> Dict[str, Any]:
        """Test cases API endpoints."""
        results = {}
        
        try:
            # Test list cases
            async with self.session.get(f"{self.base_url}/api/v1/cases/") as response:
                results["list_cases_status"] = response.status
                if response.status == 200:
                    data = await response.json()
                    results["cases_count"] = len(data)
                    results["cases_data"] = data[:2] if data else []  # First 2 cases for inspection
                else:
                    error_text = await response.text()
                    results["list_cases_error"] = error_text
        
        except Exception as e:
            print(f"Cases API test failed: {e}")
            results["cases_error"] = str(e)
        
        return results
    
    async def test_evidence_api(self) -> Dict[str, Any]:
        """Test evidence API endpoints."""
        results = {}
        
        try:
            # Test list evidence
            async with self.session.get(f"{self.base_url}/api/v1/evidence/") as response:
                results["list_evidence_status"] = response.status
                if response.status == 200:
                    data = await response.json()
                    results["evidence_count"] = len(data.get("evidence", []))
                else:
                    error_text = await response.text()
                    results["list_evidence_error"] = error_text
        
        except Exception as e:
            print(f"Evidence API test failed: {e}")
            results["evidence_error"] = str(e)
        
        return results
    
    async def test_storyboards_api(self) -> Dict[str, Any]:
        """Test storyboards API endpoints."""
        results = {}
        
        try:
            # Test list storyboards
            async with self.session.get(f"{self.base_url}/api/v1/storyboards/") as response:
                results["list_storyboards_status"] = response.status
                if response.status == 200:
                    data = await response.json()
                    results["storyboards_count"] = len(data)
                else:
                    error_text = await response.text()
                    results["list_storyboards_error"] = error_text
        
        except Exception as e:
            print(f"Storyboards API test failed: {e}")
            results["storyboards_error"] = str(e)
        
        return results
    
    async def test_renders_api(self) -> Dict[str, Any]:
        """Test renders API endpoints."""
        results = {}
        
        try:
            # Test list renders
            async with self.session.get(f"{self.base_url}/api/v1/renders/") as response:
                results["list_renders_status"] = response.status
                if response.status == 200:
                    data = await response.json()
                    results["renders_count"] = len(data)
                else:
                    error_text = await response.text()
                    results["list_renders_error"] = error_text
        
        except Exception as e:
            print(f"Renders API test failed: {e}")
            results["renders_error"] = str(e)
        
        return results
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests."""
        print("🧪 Running Frontend-Backend Integration Tests")
        print("=" * 50)
        
        results = {}
        
        # Test health endpoints
        print("\n📊 Testing Health Endpoints...")
        health_results = await self.test_health_endpoints()
        results["health"] = health_results
        
        # Test API endpoints
        print("\n📋 Testing Cases API...")
        cases_results = await self.test_cases_api()
        results["cases"] = cases_results
        
        print("\n📁 Testing Evidence API...")
        evidence_results = await self.test_evidence_api()
        results["evidence"] = evidence_results
        
        print("\n🎬 Testing Storyboards API...")
        storyboards_results = await self.test_storyboards_api()
        results["storyboards"] = storyboards_results
        
        print("\n🎥 Testing Renders API...")
        renders_results = await self.test_renders_api()
        results["renders"] = renders_results
        
        return results
    
    def print_results(self, results: Dict[str, Any]):
        """Print test results in a readable format."""
        print("\n" + "=" * 50)
        print("📊 INTEGRATION TEST RESULTS")
        print("=" * 50)
        
        # Health results
        health = results.get("health", {})
        print(f"\n🏥 Health Endpoints:")
        print(f"  API Gateway Health: {'✅' if health.get('api_gateway_health') else '❌'}")
        print(f"  API Gateway Ready: {'✅' if health.get('api_gateway_ready') else '❌'}")
        
        if health.get("api_gateway_dependencies"):
            deps = health["api_gateway_dependencies"]
            print(f"  Dependencies:")
            for dep, status in deps.items():
                print(f"    {dep}: {'✅' if status == 'ok' else '❌'}")
        
        # API results
        for api_name, api_results in results.items():
            if api_name == "health":
                continue
            
            print(f"\n🔗 {api_name.title()} API:")
            if f"list_{api_name}_status" in api_results:
                status = api_results[f"list_{api_name}_status"]
                print(f"  List Endpoint: {'✅' if status == 200 else f'❌ ({status})'}")
                
                if f"{api_name}_count" in api_results:
                    count = api_results[f"{api_name}_count"]
                    print(f"  Items Count: {count}")
            
            # Show errors if any
            for key, value in api_results.items():
                if "error" in key:
                    print(f"  Error: {value}")
        
        # Overall assessment
        print(f"\n🎯 Overall Assessment:")
        all_health_ok = health.get("api_gateway_health") and health.get("api_gateway_ready")
        api_endpoints_ok = all(
            results.get(api, {}).get(f"list_{api}_status") == 200
            for api in ["cases", "evidence", "storyboards", "renders"]
        )
        
        if all_health_ok and api_endpoints_ok:
            print("  🎉 All tests passed! Frontend should be able to connect successfully.")
        else:
            print("  ⚠️  Some tests failed. Check the issues above before running the frontend.")
        
        return all_health_ok and api_endpoints_ok


async def main():
    """Main test function."""
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    
    async with FrontendIntegrationTester(base_url) as tester:
        results = await tester.run_all_tests()
        success = tester.print_results(results)
        
        # Exit with appropriate code
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())