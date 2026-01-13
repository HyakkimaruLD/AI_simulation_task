"""Script to test API endpoints"""
import time
import requests
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8000"
INTERNAL_TOKEN = "dev-internal-token-123456"
ADMIN_TOKEN = "dev-admin-token-123456"


def print_response(title: str, response: requests.Response):
    print(f"\n{'='*60}")
    print(title)
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")

    print("\nResponse:")
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print(response.text if response.text else "<empty response>")



def test_health():
    """Test health endpoint"""
    response = requests.get(f"{BASE_URL}/health")
    print_response("Health Check", response)


def test_internal_check_credits():
    """Test internal check credits endpoint"""
    user_id = "user_test_1"
    headers = {"X-Service-Token": INTERNAL_TOKEN}
    response = requests.get(
        f"{BASE_URL}/api/internal/credits/check/{user_id}",
        headers=headers
    )
    print_response(f"Check Credits for {user_id}", response)


def test_internal_calculate():
    """Test internal calculate credits endpoint"""
    headers = {"X-Service-Token": INTERNAL_TOKEN}
    data = {
        "user_id": "user_test_1",
        "cost_usd": 0.5412
    }
    response = requests.post(
        f"{BASE_URL}/api/internal/credits/calculate",
        headers=headers,
        json=data
    )
    print_response("Calculate Credits", response)


def test_internal_charge():
    """Test internal charge credits endpoint"""
    headers = {"X-Service-Token": INTERNAL_TOKEN}
    data = {
        "user_id": "user_test_1",
        "cost_usd": 0.5412,
        "operation_id": "op_test_001",
        "description": "Test AI generation"
    }
    response = requests.post(
        f"{BASE_URL}/api/internal/credits/charge",
        headers=headers,
        json=data
    )
    print_response("Charge Credits", response)


def test_internal_add():
    """Test internal add credits endpoint"""
    headers = {"X-Service-Token": INTERNAL_TOKEN}
    data = {
        "user_id": "user_test_1",
        "amount_usd": 5.0,
        "source": "purchase",
        "operation_id": "op_purchase_001",
        "description": "Test credit purchase"
    }
    response = requests.post(
        f"{BASE_URL}/api/internal/credits/add",
        headers=headers,
        json=data
    )
    print_response("Add Credits", response)

def test_internal_subscription_update():
    """Test internal subscription update endpoint"""
    headers = {"X-Service-Token": INTERNAL_TOKEN}

    unique_op_id = f"op_sub_test_{int(time.time())}"
    
    data = {
        "user_id": "user_test_1",
        "subscription_tier": "premium",
        "credits_to_add": 240000, 
        "operation_id": unique_op_id
    }
    
    response = requests.post(
        f"{BASE_URL}/api/internal/credits/subscription/update",
        headers=headers,
        json=data
    )
    
    print_response("Subscription Update (basic → premium)", response)
    
    if response.status_code == 200:
        try:
            json_data = response.json()
            print("  → Success:          ", json_data.get("success"))
            print("  → New tier:         ", json_data.get("new_tier"))
            print("  → Credits added:    ", json_data.get("credits_added"))
            print("  → New balance:      ", json_data.get("new_balance"))
            print("  → Operation ID:     ", json_data.get("operation_id"))
        except Exception as e:
            print("  → Не вдалося розпарсити JSON:", e)

def test_internal_balance():
    """Test internal get balance endpoint"""
    user_id = "user_test_2"
    headers = {"X-Service-Token": INTERNAL_TOKEN}
    response = requests.get(
        f"{BASE_URL}/api/internal/credits/balance/{user_id}",
        headers=headers
    )
    print_response(f"Get Balance for {user_id}", response)


def test_public_subscription():
    """Test public get subscription endpoint"""
    headers = {"Authorization": "Bearer user_test_3"}
    response = requests.get(
        f"{BASE_URL}/api/v1/subscription",
        headers=headers
    )
    print_response("Get User Subscription (Premium)", response)


def test_public_plans():
    """Test public get subscription plans endpoint"""
    response = requests.get(f"{BASE_URL}/api/v1/subscription/plans")
    print_response("Get Available Subscription Plans", response)


def test_public_transactions():
    """Test public get transactions endpoint"""
    headers = {"Authorization": "Bearer user_test_1"}
    response = requests.get(
        f"{BASE_URL}/api/v1/transactions?limit=5",
        headers=headers
    )
    print_response("Get User Transactions", response)


def test_admin_plans():
    """Test admin get all plans endpoint"""
    headers = {"X-Admin-Token": ADMIN_TOKEN}
    response = requests.get(
        f"{BASE_URL}/api/admin/subscription-plans",
        headers=headers
    )
    print_response("Get All Subscription Plans (Admin)", response)


def main():
    print("\n" + "="*60)
    print("🚀 Starting API Tests")
    print("="*60)
    
    try:
        test_health()
        
        print("\n\n" + "🔒 INTERNAL API TESTS".center(60, "="))
        test_internal_check_credits()
        test_internal_calculate()
        test_internal_balance()
        test_internal_charge()
        test_internal_add()
        test_internal_subscription_update()
        
        print("\n\n" + "🌐 PUBLIC API TESTS".center(60, "="))
        test_public_subscription()
        test_public_plans()
        test_public_transactions()
        
        print("\n\n" + "👑 ADMIN API TESTS".center(60, "="))
        test_admin_plans()
        
        print("\n\n" + "="*60)
        print("✅ All tests completed!")
        print("="*60)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Cannot connect to API server")
        print("Please make sure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()
