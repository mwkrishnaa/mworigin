from tests.conftest import auth_headers, create_product, make_admin, register
from app.models import (
    CreatorMetricSnapshot,
    CreatorPost,
    CreatorProfile,
    CreatorSocialConnection,
    Notification,
    Seller,
)


def _creator_profile(client, headers, name="Creator One"):
    return client.put(
        "/api/v1/creator/profile",
        headers=headers,
        json={
            "display_name": name,
            "bio": "Home and toy reviewer",
            "category": "toys",
            "location": "Vijayawada",
            "portfolio_url": "https://example.com/portfolio",
            "platforms": [{
                "platform": "instagram",
                "url": "https://instagram.com/creator-one",
                "followers": 1200,
                "rates": [{"deliverable": "Reel", "rate_paise": 250000}],
            }],
        },
    )


def test_brand_creator_analytics_and_verified_follower_filter_require_consent_and_scope(client, db):
    brand = register(client, role="seller", business_name="Consent Brand", seller_type="manufacturer")
    creator = register(client, name="Shared Analytics Creator")
    brand_headers = auth_headers(brand["id"], "seller")
    creator_headers = auth_headers(creator["id"])
    profile_response = _creator_profile(client, creator_headers, name="Shared Analytics Creator")
    assert profile_response.status_code == 200
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == creator["id"]).one()
    connection = CreatorSocialConnection(
        id="brand-shared-analytics-connection",
        user_id=creator["id"],
        provider="instagram",
        external_user_id="ig-brand-shared",
        username="shared_creator",
        scopes=["instagram_business_basic", "instagram_business_manage_insights"],
        token_ciphertext="encrypted-only",
        status="connected",
    )
    db.add(connection)
    db.flush()
    db.add(CreatorMetricSnapshot(
        id="brand-shared-analytics-snapshot",
        creator_profile_id=profile.id,
        social_connection_id=connection.id,
        metric="instagram_followers",
        value=5200,
        source="meta_api",
    ))
    db.commit()
    analytics_url = f"/api/v1/brand/creators/{profile.id}/analytics"

    assert client.get(analytics_url, headers=brand_headers).status_code == 403
    not_shared = client.get(
        "/api/v1/brand/creators?min_verified_followers=5000",
        headers=brand_headers,
    )
    assert not_shared.status_code == 200
    assert not_shared.json()["total"] == 0

    consent = client.put(
        "/api/v1/creator/analytics-sharing",
        headers=creator_headers,
        json={"enabled": True},
    )
    assert consent.status_code == 200
    shared = client.get(analytics_url, headers=brand_headers)
    assert shared.status_code == 200
    assert shared.json()["metrics"][0]["value"] == 5200
    filtered = client.get(
        "/api/v1/brand/creators?min_verified_followers=5000",
        headers=brand_headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["items"][0]["verified_followers"] == 5200

    connection.scopes = ["instagram_business_basic"]
    db.commit()
    no_permission = client.get(analytics_url, headers=brand_headers)
    assert no_permission.status_code == 200
    assert no_permission.json()["available"] is False
    assert client.get(
        "/api/v1/brand/creators?min_verified_followers=5000",
        headers=brand_headers,
    ).json()["total"] == 0


def test_collaboration_campaign_review_and_promotion_flow(client, db):
    seller_user = register(
        client,
        role="seller",
        business_name="Toy Maker",
        seller_type="manufacturer",
        city="Vijayawada",
        phone="9000000301",
    )
    db.query(Seller).filter(Seller.user_id == seller_user["id"]).update(
        {"verification_status": "verified"}
    )
    db.commit()
    seller_headers = auth_headers(seller_user["id"], "seller")
    product = create_product(client, seller_headers, name="Wooden Toy")
    creator_user = register(client, name="Creator One")
    creator_headers = auth_headers(creator_user["id"])
    profile = _creator_profile(client, creator_headers)
    assert profile.status_code == 200, profile.text
    assert profile.json()["audience_source"] == "self_reported"
    db.add(CreatorPost(
        id="creator-search-approved-reel",
        creator_id=profile.json()["id"],
        content_type="reel",
        media_url="https://example.com/approved-reel.mp4",
        status="approved",
        visibility="public",
    ))
    db.commit()

    discovery = client.get("/api/v1/brand/creators?category=toy", headers=seller_headers)
    assert discovery.status_code == 200, discovery.text
    assert discovery.json()["items"][0]["id"] == profile.json()["id"]
    username_content_filter = client.get(
        "/api/v1/brand/creators?q=creator-one&content_type=reel",
        headers=seller_headers,
    )
    assert username_content_filter.status_code == 200
    assert username_content_filter.json()["total"] == 1
    shortlisted = client.post(
        f"/api/v1/brand/creators/{profile.json()['id']}/shortlist",
        headers=seller_headers,
    )
    assert shortlisted.status_code == 201
    assert client.get(
        "/api/v1/brand/creators",
        headers=seller_headers,
    ).json()["items"][0]["is_shortlisted"] is True
    assert client.get(
        "/api/v1/brand/creators/shortlist",
        headers=seller_headers,
    ).json()[0]["id"] == profile.json()["id"]
    assert client.delete(
        f"/api/v1/brand/creators/{profile.json()['id']}/shortlist",
        headers=seller_headers,
    ).json()["is_shortlisted"] is False

    campaign = client.post(
        "/api/v1/brand/campaigns",
        headers=seller_headers,
        json={
            "title": "Promote wooden toys",
            "brief": "Create a short product demonstration and review.",
            "product_id": product["id"],
            "placements": ["discover", "creator_content"],
            "target_city": "Vijayawada",
            "budget_paise": 500000,
            "creator_budget_paise": 125000,
            "affiliate_budget_paise": 50000,
        },
    )
    assert campaign.status_code == 201, campaign.text
    campaign_id = campaign.json()["id"]
    analytics_before = client.get("/api/v1/brand/analytics", headers=seller_headers)
    assert analytics_before.status_code == 200
    assert analytics_before.json()["campaigns_total"] == 1
    assert campaign.json()["status"] == "pending_review"
    assert campaign.json()["brand_account_id"]
    assert campaign.json()["creator_budget_paise"] == 125000
    assert campaign.json()["affiliate_budget_paise"] == 50000
    assert client.post(f"/api/v1/brand/campaigns/{campaign_id}/activate", headers=seller_headers).status_code == 422

    admin = make_admin(db)
    reviewed = client.post(
        f"/api/v1/admin/campaigns/{campaign_id}/review",
        headers=auth_headers(admin.id, "admin"),
        json={"action": "approve", "note": "Eligible"},
    )
    assert reviewed.status_code == 200, reviewed.text
    activated = client.post(
        f"/api/v1/brand/campaigns/{campaign_id}/activate", headers=seller_headers
    )
    assert activated.status_code == 200, activated.text

    applied = client.post(
        f"/api/v1/creator/campaigns/{campaign_id}/apply",
        headers=creator_headers,
        json={"message": "I can produce this video."},
    )
    assert applied.status_code == 201, applied.text
    collaboration_id = applied.json()["id"]
    application_notice = db.query(Notification).filter(
        Notification.user_id == seller_user["id"],
        Notification.type == "collaboration.application",
    ).one()
    assert application_notice.link == "/brand/campaigns"

    creator_response = client.post(
        f"/api/v1/brand/collaborations/{collaboration_id}/respond",
        headers=seller_headers,
        json={"action": "accept", "message": "Accepted"},
    )
    assert creator_response.status_code == 200, creator_response.text
    agreement = client.patch(
        f"/api/v1/brand/collaborations/{collaboration_id}/agreement",
        headers=seller_headers,
        json={"agreed_amount_paise": 250000, "payment_status": "pending"},
    )
    assert agreement.status_code == 200, agreement.text
    assert agreement.json()["status"] == "agreement_pending"
    confirmed = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/agreement",
        headers=creator_headers,
        json={"action": "accept", "message": "I agree to the fee and deadline."},
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["status"] == "active"
    changed_fee = client.patch(
        f"/api/v1/brand/collaborations/{collaboration_id}/agreement",
        headers=seller_headers,
        json={"agreed_amount_paise": 260000},
    )
    assert changed_fee.status_code == 422

    submission = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=creator_headers,
        json={
            "platform": "instagram",
            "content_url": "https://www.instagram.com/reel/abc123/",
            "evidence_note": "Published product demo",
        },
    )
    assert submission.status_code == 201, submission.text
    deliverable_id = submission.json()["id"]
    assert client.get(f"/api/v1/products/{product['id']}").json()["promotions"] == []

    requested_revision = client.post(
        f"/api/v1/brand/deliverables/{deliverable_id}/review",
        headers=seller_headers,
        json={"action": "request_revision", "note": "Please include a clearer product view."},
    )
    assert requested_revision.status_code == 200, requested_revision.text
    assert requested_revision.json()["status"] == "revision_requested"
    assert requested_revision.json()["review_note"] == "Please include a clearer product view."
    missing_revision_note = client.post(
        f"/api/v1/brand/deliverables/{deliverable_id}/review",
        headers=seller_headers,
        json={"action": "request_revision", "note": "   "},
    )
    assert missing_revision_note.status_code == 422
    promotion = client.post(
        f"/api/v1/brand/deliverables/{deliverable_id}/promote",
        headers=seller_headers,
        json={},
    )
    assert promotion.status_code == 404

    unrelated_creator = register(client, name="Unrelated Creator")
    unrelated_headers = auth_headers(unrelated_creator["id"])
    unrelated_profile = _creator_profile(client, unrelated_headers, name="Unrelated Creator")
    assert unrelated_profile.status_code == 200
    unauthorized_revision = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=unrelated_headers,
        json={
            "platform": "instagram",
            "content_url": "https://www.instagram.com/reel/unauthorized123/",
            "revision_of_id": deliverable_id,
        },
    )
    assert unauthorized_revision.status_code == 404

    resubmission = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=creator_headers,
        json={
            "platform": "instagram",
            "content_url": "https://www.instagram.com/reel/updated123/",
            "evidence_note": "Updated product close-up",
            "revision_of_id": deliverable_id,
        },
    )
    assert resubmission.status_code == 201, resubmission.text
    revised_deliverable_id = resubmission.json()["id"]
    assert revised_deliverable_id != deliverable_id
    assert resubmission.json()["revision_of_id"] == deliverable_id
    assert resubmission.json()["status"] == "pending"
    creator_collaborations = client.get(
        "/api/v1/creator/collaborations",
        headers=creator_headers,
    )
    assert creator_collaborations.status_code == 200, creator_collaborations.text
    deliverables_by_id = {
        item["id"]: item
        for item in creator_collaborations.json()[0]["deliverables"]
    }
    assert deliverables_by_id[deliverable_id]["status"] == "superseded"
    assert deliverables_by_id[revised_deliverable_id]["revision_of_id"] == deliverable_id
    stale_review = client.post(
        f"/api/v1/brand/deliverables/{deliverable_id}/review",
        headers=seller_headers,
        json={"action": "approve", "note": "Should not review replaced content"},
    )
    assert stale_review.status_code == 422

    second_revision_request = client.post(
        f"/api/v1/brand/deliverables/{revised_deliverable_id}/review",
        headers=seller_headers,
        json={"action": "request_revision", "note": "Please improve the product demonstration."},
    )
    assert second_revision_request.status_code == 200, second_revision_request.text
    final_submission = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=creator_headers,
        json={
            "platform": "instagram",
            "content_url": "https://www.instagram.com/reel/final123/",
            "evidence_note": "Final requested edit",
            "revision_of_id": revised_deliverable_id,
        },
    )
    assert final_submission.status_code == 201, final_submission.text
    final_deliverable_id = final_submission.json()["id"]
    assert final_submission.json()["revision_of_id"] == revised_deliverable_id
    assert final_submission.json()["status"] == "pending"
    creator_collaborations = client.get(
        "/api/v1/creator/collaborations",
        headers=creator_headers,
    )
    deliverables_by_id = {
        item["id"]: item
        for item in creator_collaborations.json()[0]["deliverables"]
    }
    assert deliverables_by_id[revised_deliverable_id]["status"] == "superseded"
    assert deliverables_by_id[final_deliverable_id]["revision_of_id"] == revised_deliverable_id

    reviewed_deliverable = client.post(
        f"/api/v1/brand/deliverables/{final_deliverable_id}/review",
        headers=seller_headers,
        json={"action": "approve", "note": "Approved"},
    )
    assert reviewed_deliverable.status_code == 200, reviewed_deliverable.text
    promotion = client.post(
        f"/api/v1/brand/deliverables/{final_deliverable_id}/promote",
        headers=seller_headers,
        json={},
    )
    assert promotion.status_code == 201, promotion.text
    assert promotion.json()["product_id"] == product["id"]
    public_product = client.get(f"/api/v1/products/{product['id']}")
    assert public_product.status_code == 200
    assert public_product.json()["promotions"][0]["creator_name"] == "Creator One"
    sponsored = client.get("/api/v1/public/promotions?city=Vijayawada&placement=discover")
    assert sponsored.status_code == 200
    assert sponsored.json()[0]["product_id"] == product["id"]
    creator_content = client.get("/api/v1/public/creator-promotions?city=Vijayawada")
    assert creator_content.status_code == 200
    assert creator_content.json()[0]["creator_name"] == "Creator One"

    second_submission = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=creator_headers,
        json={
            "platform": "instagram",
            "content_url": "https://www.instagram.com/reel/second123/",
        },
    )
    assert second_submission.status_code == 201, second_submission.text
    rejected = client.post(
        f"/api/v1/brand/deliverables/{second_submission.json()['id']}/review",
        headers=seller_headers,
        json={"action": "reject", "note": "The public link is not eligible for promotion."},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "rejected"


def test_collaboration_tenant_isolation_and_social_url_validation(client, db):
    seller_user = register(
        client,
        role="seller",
        business_name="First Shop",
        seller_type="retailer",
        phone="9000000302",
    )
    db.query(Seller).filter(Seller.user_id == seller_user["id"]).update(
        {"verification_status": "verified"}
    )
    db.commit()
    other_user = register(
        client,
        role="seller",
        business_name="Other Shop",
        seller_type="retailer",
        phone="9000000303",
    )
    db.query(Seller).filter(Seller.user_id == other_user["id"]).update(
        {"verification_status": "verified"}
    )
    db.commit()
    first_headers = auth_headers(seller_user["id"], "seller")
    other_headers = auth_headers(other_user["id"], "seller")
    campaign = client.post(
        "/api/v1/brand/campaigns",
        headers=first_headers,
        json={"title": "Find a creator", "brief": "Produce a video for the business."},
    )
    campaign_id = campaign.json()["id"]
    assert client.get("/api/v1/brand/campaigns", headers=other_headers).json() == []
    assert client.post(
        f"/api/v1/brand/campaigns/{campaign_id}/activate", headers=other_headers
    ).status_code == 404

    creator_user = register(client)
    creator_headers = auth_headers(creator_user["id"])
    invalid = client.put(
        "/api/v1/creator/profile",
        headers=creator_headers,
        json={
            "display_name": "Creator Two",
            "category": "food",
            "platforms": [{
                "platform": "instagram",
                "url": "https://instagram.com.attacker.example/profile",
            }],
        },
    )
    assert invalid.status_code == 422
    mismatched_platform = client.put(
        "/api/v1/creator/profile",
        headers=creator_headers,
        json={
            "display_name": "Creator Two",
            "category": "food",
            "platforms": [{
                "platform": "youtube",
                "url": "https://instagram.com/creator-two",
            }],
        },
    )
    assert mismatched_platform.status_code == 422


def test_external_brand_verification_and_campaign_without_seller(client, db):
    owner = register(client, name="External Brand Owner")
    headers = auth_headers(owner["id"])
    account_response = client.post(
        "/api/v1/brand/accounts",
        headers=headers,
        json={
            "name": "External Toys",
            "business_type": "brand",
            "website_url": "https://external-toys.com",
            "registration_reference": "REG-2026-001",
        },
    )
    assert account_response.status_code == 201, account_response.text
    account = account_response.json()
    assert account["seller_id"] is None
    assert account["verification_status"] == "pending"
    assert client.post(
        "/api/v1/brand/campaigns",
        headers=headers,
        json={"brand_account_id": account["id"], "title": "Brand launch", "brief": "Introduce the new toy range."},
    ).status_code == 403

    admin = make_admin(db)
    review = client.post(
        f"/api/v1/admin/brands/{account['id']}/review",
        headers=auth_headers(admin.id, "admin"),
        json={"action": "verify"},
    )
    assert review.status_code == 200, review.text
    campaign = client.post(
        "/api/v1/brand/campaigns",
        headers=headers,
        json={"brand_account_id": account["id"], "title": "Brand launch", "brief": "Introduce the new toy range."},
    )
    assert campaign.status_code == 201, campaign.text
    assert campaign.json()["seller_id"] is None
    assert campaign.json()["brand_account_id"] == account["id"]
    edited = client.put(
        f"/api/v1/brand/campaigns/{campaign.json()['id']}",
        headers=headers,
        json={
            "brand_account_id": account["id"],
            "title": "Brand launch revised",
            "brief": "Introduce the new toy range with a short video.",
        },
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["title"] == "Brand launch revised"
    assert edited.json()["status"] == "pending_review"
    assert client.get(
        "/api/v1/brand/campaigns",
        headers=auth_headers(register(client, role="customer")["id"]),
        params={"brand_account_id": account["id"]},
    ).status_code == 404


def test_collaboration_completion_requires_final_approved_deliverable(client, db):
    seller_user = register(
        client,
        role="seller",
        business_name="Completion Brand",
        seller_type="retailer",
        phone="9000000304",
    )
    db.query(Seller).filter(Seller.user_id == seller_user["id"]).update(
        {"verification_status": "verified"}
    )
    db.commit()
    brand_headers = auth_headers(seller_user["id"], "seller")
    campaign = client.post(
        "/api/v1/brand/campaigns",
        headers=brand_headers,
        json={"title": "Completion campaign", "brief": "Create a useful campaign video."},
    ).json()
    admin = make_admin(db)
    admin_headers = auth_headers(admin.id, "admin")
    assert client.post(
        f"/api/v1/admin/campaigns/{campaign['id']}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Approved"},
    ).status_code == 200
    assert client.post(
        f"/api/v1/brand/campaigns/{campaign['id']}/activate",
        headers=brand_headers,
    ).status_code == 200

    creator_user = register(client, name="Completion Creator")
    creator_headers = auth_headers(creator_user["id"])
    assert _creator_profile(client, creator_headers).status_code == 200
    collaboration = client.post(
        f"/api/v1/creator/campaigns/{campaign['id']}/apply",
        headers=creator_headers,
        json={"message": "I can produce the campaign video."},
    ).json()
    collaboration_id = collaboration["id"]
    assert client.post(
        f"/api/v1/brand/collaborations/{collaboration_id}/respond",
        headers=brand_headers,
        json={"action": "accept"},
    ).status_code == 200
    assert client.patch(
        f"/api/v1/brand/collaborations/{collaboration_id}/agreement",
        headers=brand_headers,
        json={"agreed_amount_paise": 10000},
    ).status_code == 200
    assert client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/agreement",
        headers=creator_headers,
        json={"action": "accept"},
    ).status_code == 200
    deliverable = client.post(
        f"/api/v1/creator/collaborations/{collaboration_id}/deliverables",
        headers=creator_headers,
        json={
            "platform": "youtube",
            "content_url": "https://youtube.com/watch?v=abc123",
        },
    ).json()
    premature = client.post(
        f"/api/v1/brand/collaborations/{collaboration_id}/complete",
        headers=brand_headers,
    )
    assert premature.status_code == 422
    approved = client.post(
        f"/api/v1/brand/deliverables/{deliverable['id']}/review",
        headers=brand_headers,
        json={"action": "approve"},
    )
    assert approved.status_code == 200
    completed = client.post(
        f"/api/v1/brand/collaborations/{collaboration_id}/complete",
        headers=brand_headers,
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    creator_notice = client.get(
        "/api/v1/workspace/notifications",
        headers=creator_headers,
    )
    assert creator_notice.status_code == 200
    assert any(item["type"] == "collaboration.completed" for item in creator_notice.json())
