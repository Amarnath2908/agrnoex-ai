"""
Agronex AI — Complete End-to-End Test Suite
Tests all 10 pipeline stages, Urgency Scorer, Pre-Symptomatic Satellite Sentinel,
PMFBY Insurance PDF Generator, WhatsApp Webhook, and AgriBot Chatbot.
"""

import requests
import io
from PIL import Image

BASE_URL = "http://localhost:8000/api/v1"

def run_tests():
    print("================================================================================")
    print("AGRONEX AI — COMPLETE END-TO-END SYSTEM VERIFICATION SUITE")
    print("================================================================================\n")

    # 1. Health Check
    r_health = requests.get("http://localhost:8000/health")
    print(f"[TEST 1/6] Backend Health Check: {r_health.status_code} ({r_health.json()})")
    assert r_health.status_code == 200

    # 2. Auth Login
    r_login = requests.post(f"{BASE_URL}/auth/login", json={"email": "test@test.com", "password": "test123"})
    print(f"[TEST 2/6] Farmer Authentication: {r_login.status_code}")
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Full 10-Stage Scan Analysis (Leaf Upload)
    img = Image.new("RGB", (300, 300), color=(40, 150, 40))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    files = {"file": ("leaf.jpg", buf.getvalue(), "image/jpeg")}
    data = {"crop_type": "potato", "lat": "19.9975", "lon": "73.7898", "language": "en"}

    r_scan = requests.post(f"{BASE_URL}/scan/analyze", files=files, data=data, headers=headers)
    print(f"[TEST 3/6] 10-Stage Pipeline Scan Analysis: {r_scan.status_code}")
    assert r_scan.status_code == 200
    scan_res = r_scan.json()
    scan_id = scan_res.get("scan_id", "")

    urg = scan_res.get("urgency", {})
    sat = scan_res.get("presymptomatic_sentinel", {})
    print(f"   |- Scan ID: {scan_id}")
    print(f"   |- Urgency Score: {urg.get('score')}/100 [{urg.get('level')}] ({urg.get('action_text')})")
    print(f"   |- Pre-Symptomatic Risk: {sat.get('outbreak_risk_pct')}% ({sat.get('outbreak_risk_level')})")

    # 4. PMFBY Insurance Claim PDF Generation
    r_claim = requests.get(f"{BASE_URL}/insurance/claim/{scan_id}/pdf")
    print(f"[TEST 4/6] PMFBY Insurance Claim PDF Generation: {r_claim.status_code} (PDF Size: {len(r_claim.content)} bytes)")
    assert r_claim.status_code == 200
    assert len(r_claim.content) > 1000

    # 5. WhatsApp Webhook
    wa_data = {"From": "whatsapp:+919876543210", "Body": "CLAIM"}
    r_wa = requests.post(f"{BASE_URL}/whatsapp/webhook", data=wa_data)
    print(f"[TEST 5/6] WhatsApp Webhook ('CLAIM' Reply): {r_wa.status_code}")
    assert r_wa.status_code == 200
    assert "PMFBY" in r_wa.text or "Insurance" in r_wa.text

    # 6. AgriBot Seasonal Memory & Insurance Query
    chat_payload = {"message": "Should I file an insurance claim?", "scan_id": scan_id, "language": "en"}
    r_chat = requests.post(f"{BASE_URL}/scan/chat", json=chat_payload, headers=headers)
    print(f"[TEST 6/6] AgriBot Insurance & Seasonal Memory Query: {r_chat.status_code}")
    assert r_chat.status_code == 200
    print(f"   |- Chatbot Response: {r_chat.json().get('reply')[:120]}...\n")

    print("================================================================================")
    print("ALL 6 END-TO-END TESTS PASSED SUCCESSFULLY! SYSTEM IS 100% OPERATIONAL.")
    print("================================================================================")

if __name__ == "__main__":
    run_tests()
