import urllib.request
import json
import sys

BASE_URL = "http://127.0.0.1:5000/api/admin/inventory/import"
TOKEN = "fixflow-restock-secret-token-2026"

def run_post_request(payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-API-Key"] = token
        
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BASE_URL, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as res:
            return res.status, json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err_body = json.loads(e.read().decode("utf-8"))
        except:
            err_body = e.reason
        return e.code, err_body
    except Exception as e:
        return 500, str(e)

def test_suite():
    print("🚀 Starting Webhook Import Verification Test Suite...")

    # Payload representing a wholesale purchase invoice uploader
    invoice_payload = {
        "supplier_name": "Skyline Electronics Ltd",
        "invoice_number": "INV-2026-TEST-998",
        "total_cost": 85000.00,
        "items": [
            { "part_name": "iPhone 11 Screen", "qty": 5, "unit_cost": 12000.00 },   # Existing screen (will restock)
            { "part_name": "Galaxy S22 Battery", "qty": 10, "unit_cost": 2500.00 }   # New item (will create)
        ]
    }

    # ── Test Case 1: Missing Token Check ──
    print("\n🔍 Test Case 1: Submitting request with missing X-API-Key header...")
    status, res = run_post_request(invoice_payload)
    print(f"Response Status: {status}")
    print(f"Response Body: {res}")
    assert status == 401, f"Expected 401, got {status}"
    print("✅ Test Case 1 Passed: Unauthorized block successful.")

    # ── Test Case 2: Invalid Token Check ──
    print("\n🔍 Test Case 2: Submitting request with invalid X-API-Key...")
    status, res = run_post_request(invoice_payload, token="wrong-token-abc")
    print(f"Response Status: {status}")
    print(f"Response Body: {res}")
    assert status == 401, f"Expected 401, got {status}"
    print("✅ Test Case 2 Passed: Invalid token block successful.")

    # ── Test Case 3: Successful Import ──
    print("\n🔍 Test Case 3: Submitting valid invoice import...")
    status, res = run_post_request(invoice_payload, token=TOKEN)
    print(f"Response Status: {status}")
    print(f"Response Body: {res}")
    assert status == 200, f"Expected 200, got {status}"
    assert res["status"] == "success", "Expected success status in response"
    print("✅ Test Case 3 Passed: Invoice imported and database committed successfully.")

    # ── Test Case 4: Duplicate Invoice Check ──
    print("\n🔍 Test Case 4: Re-submitting the same invoice to test duplicate check...")
    status, res = run_post_request(invoice_payload, token=TOKEN)
    print(f"Response Status: {status}")
    print(f"Response Body: {res}")
    assert status == 409, f"Expected 409 Conflict, got {status}"
    print("✅ Test Case 4 Passed: Duplicate invoice rejected successfully.")

    print("\n🎉 All Verification Test Cases Passed Successfully!")

if __name__ == "__main__":
    test_suite()
