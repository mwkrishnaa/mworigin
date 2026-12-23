from tests.conftest import auth_headers, create_product, make_admin, register
from app.models import AdBudgetEntry, AdCampaign, AdConversion, AdEvent, Seller


def _campaign_payload(product_id: str) -> dict:
    return {
        "product_id": product_id,
        "title": "Promote the product",
        "objective": "enquiries",
        "placements": ["discover_products"],
        "billing_model": "cpc",
        "bid_paise": 1000,
        "daily_budget_paise": 5000,
        "budget_paise": 10000,
    }


def _csrf_headers(client) -> dict:
    token = client.cookies.get("mw_csrf")
    return {"X-CSRF-Token": token} if token else {}


def _prepare_campaign(client, db, seller_headers, product_id):
    created = client.post(
        "/api/v1/ads/campaigns",
        headers=seller_headers,
        json=_campaign_payload(product_id),
    )
    assert created.status_code == 201, created.text
    campaign_id = created.json()["id"]
    creative = client.post(
        f"/api/v1/ads/campaigns/{campaign_id}/creatives",
        headers=seller_headers,
        json={"headline": "A useful product", "body": "See specifications and ask for a quote."},
    )
    assert creative.status_code == 201, creative.text
    submitted = client.post(
        f"/api/v1/ads/campaigns/{campaign_id}/submit",
        headers=seller_headers,
    )
    assert submitted.status_code == 200, submitted.text

    admin = make_admin(db)
    admin_headers = auth_headers(admin.id, "admin")
    reviewed = client.post(
        f"/api/v1/admin/ads/campaigns/{campaign_id}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Reviewed"},
    )
    assert reviewed.status_code == 200, reviewed.text
    creative_review = client.post(
        f"/api/v1/admin/ads/creatives/{creative.json()['id']}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Reviewed"},
    )
    assert creative_review.status_code == 200, creative_review.text
    funding = client.post(
        f"/api/v1/admin/ads/campaigns/{campaign_id}/fund",
        headers=admin_headers,
        json={"amount_paise": 5000, "payment_reference": "MANUAL-RECEIPT-01"},
    )
    assert funding.status_code == 200, funding.text
    activated = client.post(
        f"/api/v1/ads/campaigns/{campaign_id}/activate",
        headers=seller_headers,
    )
    assert activated.status_code == 200, activated.text
    duplicate_funding = client.post(
        f"/api/v1/admin/ads/campaigns/{campaign_id}/fund",
        headers=auth_headers(admin.id, "admin"),
        json={"amount_paise": 500, "payment_reference": "MANUAL-RECEIPT-01"},
    )
    assert duplicate_funding.status_code == 409
    return campaign_id


def test_sponsored_ads_require_review_funding_and_active_canonical_product(client, db):
    seller_user = register(
        client,
        role="seller",
        business_name="Verified Advertiser",
        city="Hyderabad",
    )
    seller = db.query(Seller).filter(Seller.user_id == seller_user["id"]).one()
    seller.verification_status = "verified"
    db.commit()
    seller_headers = auth_headers(seller_user["id"], "seller")
    product = create_product(client, seller_headers, name="Sponsored Product")

    campaign_id = _prepare_campaign(client, db, seller_headers, product["id"])
    campaign = db.get(AdCampaign, campaign_id)
    assert campaign is not None
    assert campaign.status == "active"
    assert campaign.funded_paise == 5000

    served = client.get(
        "/api/v1/public/ads",
        params={"placement": "discover_products", "city": "Hyderabad"},
    )
    assert served.status_code == 200, served.text
    assert len(served.json()) == 1
    ad = served.json()[0]
    assert ad["label"] == "Sponsored"
    assert ad["product_id"] == product["id"]
    assert ad["destination_path"] == f"/products/{product['id']}"

    impression = client.post(
        "/api/v1/public/ads/events",
        headers=_csrf_headers(client),
        json={"token": ad["event_token"], "event_type": "viewable_impression"},
    )
    assert impression.status_code == 200, impression.text
    assert impression.json()["recorded"] is True
    repeated = client.post(
        "/api/v1/public/ads/events",
        headers=_csrf_headers(client),
        json={"token": ad["event_token"], "event_type": "viewable_impression"},
    )
    assert repeated.status_code == 200
    assert repeated.json()["recorded"] is False

    click = client.post(
        "/api/v1/public/ads/click",
        headers=_csrf_headers(client),
        json={"token": ad["event_token"], "event_type": "click"},
    )
    assert click.status_code == 200, click.text
    assert click.json()["destination_path"].startswith(f"/products/{product['id']}?")
    repeated_click = client.post(
        "/api/v1/public/ads/click",
        headers=_csrf_headers(client),
        json={"token": ad["event_token"], "event_type": "click"},
    )
    assert repeated_click.status_code == 200
    assert repeated_click.json()["recorded"] is False

    metrics = client.get(
        "/api/v1/ads/analytics",
        headers=seller_headers,
        params={"campaign_id": campaign_id},
    )
    assert metrics.status_code == 200, metrics.text
    assert metrics.json()["viewable_impressions"] == 1
    assert metrics.json()["clicks"] == 1
    assert metrics.json()["spend_paise"] == 1000
    assert metrics.json()["roas"] is None
    assert db.query(AdBudgetEntry).filter(
        AdBudgetEntry.campaign_id == campaign_id,
        AdBudgetEntry.entry_type == "spend",
    ).count() == 1
    assert db.query(AdEvent).filter(
        AdEvent.campaign_id == campaign_id,
        AdEvent.event_type == "click",
    ).count() == 1


def test_advertiser_tenant_isolation_and_unfunded_ads_not_served(client, db):
    seller_user = register(client, role="seller", business_name="First Advertiser")
    seller = db.query(Seller).filter(Seller.user_id == seller_user["id"]).one()
    seller.verification_status = "verified"
    db.commit()
    seller_headers = auth_headers(seller_user["id"], "seller")
    product = create_product(client, seller_headers, name="Private Campaign Product")
    campaign = client.post(
        "/api/v1/ads/campaigns",
        headers=seller_headers,
        json=_campaign_payload(product["id"]),
    )
    assert campaign.status_code == 201, campaign.text

    other_user = register(client, role="seller", business_name="Other Advertiser")
    other_headers = auth_headers(other_user["id"], "seller")
    assert client.get("/api/v1/ads/campaigns", headers=other_headers).json() == []
    assert client.post(
        f"/api/v1/ads/campaigns/{campaign.json()['id']}/submit",
        headers=other_headers,
    ).status_code == 404
    assert client.get(
        "/api/v1/public/ads",
        params={"placement": "discover_products"},
    ).json() == []


def test_ad_click_attribution_reaches_enquiry_referral_and_supplier_reported_order(client, db):
    seller_user = register(
        client,
        role="seller",
        business_name="Attribution Advertiser",
        city="Hyderabad",
    )
    seller = db.query(Seller).filter(Seller.user_id == seller_user["id"]).one()
    seller.verification_status = "verified"
    seller.website_url = "https://supplier.example.com/checkout"
    db.commit()
    seller_headers = auth_headers(seller_user["id"], "seller")
    product = create_product(client, seller_headers, name="Attributed Product")
    campaign_id = _prepare_campaign(client, db, seller_headers, product["id"])
    served = client.get(
        "/api/v1/public/ads",
        params={"placement": "discover_products", "city": "Hyderabad"},
    )
    ad = served.json()[0]
    click = client.post(
        "/api/v1/public/ads/click",
        headers=_csrf_headers(client),
        json={"token": ad["event_token"], "event_type": "click"},
    )
    click_id = click.json()["event_id"]

    customer = register(client, role="customer")
    customer_headers = {
        **auth_headers(customer["id"], "customer"),
        **_csrf_headers(client),
    }
    enquiry = client.post(
        "/api/v1/enquiries",
        headers=customer_headers,
        json={
            "items": [{"product_id": product["id"], "quantity": 1}],
            "contact_name": customer["name"],
            "contact_email": customer["email"],
            "contact_phone": "9876543210",
            "idempotency_key": "ad-conversion-enquiry-1",
            "ad_click_id": click_id,
        },
    )
    assert enquiry.status_code == 201, enquiry.text
    enquiry_id = enquiry.json()["enquiries"][0]["id"]
    assert db.query(AdConversion).filter(
        AdConversion.enquiry_id == enquiry_id
    ).one().campaign_id == campaign_id

    referral = client.post(
        f"/api/v1/public/products/{product['id']}/external-checkout",
        headers=customer_headers,
        json={"quantity": 1, "ad_click_id": click_id},
    )
    assert referral.status_code == 200, referral.text
    referral_id = referral.json()["referral_code"]
    assert db.query(AdConversion).filter(
        AdConversion.referral_id.is_not(None),
        AdConversion.campaign_id == campaign_id,
    ).count() == 1

    key_response = client.post(
        "/api/v1/seller/api-keys",
        headers={**seller_headers, **_csrf_headers(client)},
        json={"name": "Ad conversion test"},
    )
    assert key_response.status_code == 201, key_response.text
    supplier_event = client.post(
        "/api/v1/external-orders/events",
        headers={"X-API-Key": key_response.json()["key"]},
        json={
            "referral_id": referral_id,
            "supplier_order_id": "SUP-ATTRIBUTED-1",
            "event": "order_confirmed",
            "event_id": "attributed-order-confirmed-1",
            "amount_paise": product["price_paise"],
        },
    )
    assert supplier_event.status_code == 200, supplier_event.text
    order_id = supplier_event.json()["order_id"]
    order_conversion = db.query(AdConversion).filter(
        AdConversion.order_id == order_id
    ).one()
    assert order_conversion.evidence_status == "supplier_reported"

    metrics = client.get(
        "/api/v1/ads/analytics",
        headers=seller_headers,
        params={"campaign_id": campaign_id},
    )
    assert metrics.status_code == 200, metrics.text
    assert metrics.json()["enquiries"] == 1
    assert metrics.json()["referrals"] == 1
    assert metrics.json()["supplier_reported_orders"] == 1
    assert metrics.json()["verified_orders"] == 0
