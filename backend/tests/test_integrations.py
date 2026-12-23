import hashlib
import hmac
import json

from app.core.config import settings
from app.models import InstagramConnection
from tests.conftest import auth_headers, register


def seller_with_key(client):
    user = register(
        client, role="seller", business_name="Website Seller", city="Pune",
        seller_type="online_seller", phone="9000000100",
    )
    headers = auth_headers(user["id"], "seller")
    integration = client.post(
        "/api/v1/seller/integrations",
        json={"provider": "website", "name": "Own store", "base_url": "https://shop.example.com"},
        headers=headers,
    )
    assert integration.status_code == 201, integration.text
    key = client.post("/api/v1/seller/api-keys", json={"name": "Website sync"}, headers=headers)
    assert key.status_code == 201, key.text
    return headers, integration.json(), key.json()["key"]


def test_api_key_product_sync_is_idempotent(client):
    headers, integration, key = seller_with_key(client)
    api_headers = {"X-API-Key": key}
    payload = {
        "integration_id": integration["id"],
        "products": [
            {
                "external_id": "shop-101",
                "name": "Cotton Kurta",
                "sku": "KURTA-101",
                "category_slug": "apparel-textiles",
                "price_paise": 99900,
                "wholesale_price_paise": 85000,
                "moq": 10,
                "product_type": "both",
                "stock_status": "in_stock",
                "image_urls": ["https://shop.example.com/kurta.jpg"],
            }
        ],
    }
    first = client.post("/api/v1/integrations/v1/products/sync", json=payload, headers=api_headers)
    assert first.status_code == 200, first.text
    assert first.json()["created"] == 1
    product_id = first.json()["results"][0]["product_id"]

    payload["products"][0]["price_paise"] = 89900
    second = client.post("/api/v1/integrations/v1/products/sync", json=payload, headers=api_headers)
    assert second.status_code == 200, second.text
    assert second.json()["updated"] == 1
    assert second.json()["results"][0]["product_id"] == product_id

    public = client.get(f"/api/v1/products/{product_id}")
    assert public.status_code == 200
    assert public.json()["price_paise"] == 89900
    assert public.json()["category"]["slug"] == "apparel-textiles"

    connections = client.get("/api/v1/seller/integrations", headers=headers).json()
    assert connections[0]["sync_status"] == "success"


def test_grounded_ai_and_channel_capabilities(client):
    headers, _, _ = seller_with_key(client)
    ai = client.post(
        "/api/v1/seller/crm/ai/query",
        json={"question": "How many active products and open enquiries do I have?"},
        headers=headers,
    )
    assert ai.status_code == 200, ai.text
    assert ai.json()["actions_performed"] == []
    assert ai.json()["sources"]

    channels = client.get("/api/v1/seller/crm/channels", headers=headers)
    assert channels.status_code == 200, channels.text
    assert channels.json()["marketplace"]["enabled"] is True
    assert channels.json()["instagram"]["enabled"] is False
    assert channels.json()["facebook"]["enabled"] is False


def test_crm_customer_and_followup_from_ingested_lead(client):
    headers, integration, key = seller_with_key(client)
    ingested = client.post(
        "/api/v1/integrations/v1/leads",
        json={
            "integration_id": integration["id"],
            "external_id": "lead-crm-001",
            "name": "CRM Buyer",
            "email": "crm-buyer@example.com",
            "phone": "9876500011",
            "company": "CRM Buyer Co",
            "product_name": "Cotton Kurta",
        },
        headers={"X-API-Key": key},
    )
    assert ingested.status_code == 201, ingested.text

    customers = client.get("/api/v1/seller/crm/customers", headers=headers)
    assert customers.status_code == 200, customers.text
    assert len(customers.json()) == 1
    customer = customers.json()[0]
    assert customer["email"] == "crm-buyer@example.com"
    assert customer["source_lead_id"] == ingested.json()["id"]

    detail = client.get(f"/api/v1/seller/crm/customers/{customer['id']}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["enquiry_count"] == 0
    assert detail.json()["order_count"] == 0

    due_at = "2030-01-15T10:30:00Z"
    created = client.post(
        "/api/v1/seller/crm/follow-ups",
        json={"customer_id": customer["id"], "title": "Call about sample", "due_at": due_at},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "pending"

    completed = client.post(
        f"/api/v1/seller/crm/follow-ups/{created.json()['id']}/complete",
        headers=headers,
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"


def test_api_key_lead_ingestion_is_idempotent(client):
    headers, integration, key = seller_with_key(client)
    payload = {
        "integration_id": integration["id"],
        "external_id": "lead-9001",
        "name": "Asha",
        "email": "asha@example.com",
        "phone": "9999999999",
        "company": "Asha Retail",
        "product_external_id": "shop-101",
        "product_name": "Cotton Kurta",
        "message": "Need 50 pieces",
    }
    first = client.post("/api/v1/integrations/v1/leads", json=payload, headers={"X-API-Key": key})
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/integrations/v1/leads", json=payload, headers={"X-API-Key": key})
    assert second.status_code == 201
    assert second.json()["id"] == first.json()["id"]

    leads = client.get("/api/v1/seller/integration-leads", headers=headers)
    assert leads.status_code == 200
    assert len(leads.json()) == 1
    updated = client.patch(
        f"/api/v1/seller/integration-leads/{first.json()['id']}",
        json={"status": "contacted"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"


def test_instagram_webhook_inbox_is_signature_verified_and_idempotent(client, db):
    user = register(client, role="seller", business_name="Instagram Seller", city="Mumbai")
    headers = auth_headers(user["id"], "seller")
    from app.models import Seller

    seller = db.query(Seller).filter(Seller.user_id == user["id"]).first()
    connection = InstagramConnection(
        seller_id=seller.id,
        instagram_account_id="178000000001",
        page_id="900000001",
        username="instagram_seller",
        status="connected",
        token_ciphertext="test",
    )
    db.add(connection)
    db.commit()

    settings.meta_app_secret = "test-instagram-app-secret"
    settings.meta_webhook_verify_token = "test-instagram-verify"

    verification = client.get(
        "/api/v1/public/webhooks/instagram",
        params={"hub.mode": "subscribe", "hub.verify_token": "test-instagram-verify", "hub.challenge": "accepted"},
    )
    assert verification.status_code == 200
    assert verification.text == "accepted"

    payload = {
        "entry": [{
            "id": "178000000001",
            "messaging": [{
                "sender": {"id": "customer-instagram-123"},
                "recipient": {"id": "178000000001"},
                "timestamp": 1730000000000,
                "message": {"mid": "mid-instagram-001", "text": "Need pricing for 20 units"},
            }],
        }],
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    signature = "sha256=" + hmac.new(b"test-instagram-app-secret", raw, hashlib.sha256).hexdigest()
    response = client.post(
        "/api/v1/public/webhooks/instagram",
        content=raw,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": signature},
    )
    assert response.status_code == 200, response.text
    assert response.json()["received"] == 1

    repeated = client.post(
        "/api/v1/public/webhooks/instagram",
        content=raw,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": signature},
    )
    assert repeated.status_code == 200
    assert repeated.json()["received"] == 0

    conversations = client.get("/api/v1/seller/crm/instagram/conversations", headers=headers)
    assert conversations.status_code == 200, conversations.text
    assert len(conversations.json()) == 1
    assert conversations.json()[0]["messages"][0]["body"] == "Need pricing for 20 units"


def test_api_key_requires_valid_key_and_scopes_seller_data(client):
    headers, _, key = seller_with_key(client)
    client.cookies.clear()
    denied = client.post("/api/v1/integrations/v1/products/sync", json={"products": []})
    assert denied.status_code == 401
    invalid = client.post(
        "/api/v1/integrations/v1/products/sync",
        json={"products": []},
        headers={"X-API-Key": "mw_live_invalid"},
    )
    assert invalid.status_code == 401
    me = client.get("/api/v1/integrations/v1/me", headers={"X-API-Key": key})
    assert me.status_code == 200
    assert me.json()["business_name"] == "Website Seller"
