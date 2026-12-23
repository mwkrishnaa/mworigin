from tests.conftest import auth_headers
from app.models import BrandAccount, CreatorProfile, User


def _csrf_headers(client):
    return {"X-CSRF-Token": client.cookies.get("mw_csrf", "")}


def test_brand_registration_persists_identity_and_restricts_creator_access(client, db):
    response = client.post(
        "/api/v1/auth/brand/register",
        json={
            "email": "brand-owner@example.com",
            "password": "StrongPass123",
            "name": "Brand Owner",
            "company_name": "Northstar Brands",
            "business_type": "brand",
            "description": "Consumer products",
            "website_url": "https://northstar.example",
            "city": "Pune",
            "registration_reference": "REG-001",
        },
    )
    assert response.status_code == 201, response.text
    user_data = response.json()["user"]
    user = db.get(User, user_data["id"])
    account = db.query(BrandAccount).filter(BrandAccount.owner_user_id == user.id).one()
    assert user.account_type == "brand"
    assert account.name == "Northstar Brands"
    assert account.verification_status == "pending"
    assert client.post(
        "/api/v1/auth/creator/login",
        json={"email": user.email, "password": "StrongPass123"},
        headers=_csrf_headers(client),
    ).status_code == 401
    assert client.get(
        "/api/v1/creator/profile", headers=auth_headers(user.id, user.role)
    ).status_code == 403


def test_creator_registration_persists_profile_username_and_restricts_brand_access(client, db):
    response = client.post(
        "/api/v1/auth/creator/register",
        json={
            "email": "creator-one@example.com",
            "password": "StrongPass123",
            "name": "Creator One",
            "username": "creator.one",
            "category": "handicrafts",
            "location": "Hyderabad",
            "portfolio_url": "https://example.com/portfolio",
            "bio": "Local craft creator",
            "platforms": [],
        },
    )
    assert response.status_code == 201, response.text
    user_data = response.json()["user"]
    user = db.get(User, user_data["id"])
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).one()
    assert user.account_type == "creator"
    assert profile.username == "creator.one"
    assert profile.category == "handicrafts"
    assert client.post(
        "/api/v1/auth/brand/login",
        json={"email": user.email, "password": "StrongPass123"},
        headers=_csrf_headers(client),
    ).status_code == 401
    assert client.post(
        "/api/v1/brand/accounts",
        headers=auth_headers(user.id, user.role),
        json={"name": "Unauthorized Brand"},
    ).status_code == 403


def test_workspace_username_conflicts_and_customer_enquiry_isolation(client):
    payload = {
        "password": "StrongPass123",
        "name": "First Creator",
        "username": "same.creator",
        "category": "food",
    }
    first = client.post(
        "/api/v1/auth/creator/register",
        json={"email": "creator-a@example.com", **payload},
    )
    assert first.status_code == 201, first.text
    duplicate = client.post(
        "/api/v1/auth/creator/register",
        json={"email": "creator-b@example.com", **payload},
        headers=_csrf_headers(client),
    )
    assert duplicate.status_code == 409
    brand = client.post(
        "/api/v1/auth/brand/register",
        json={
            "email": "brand-buyer@example.com",
            "password": "StrongPass123",
            "name": "Brand Buyer",
            "company_name": "Brand Buyer Company",
            "registration_reference": "REG-002",
        },
        headers=_csrf_headers(client),
    )
    assert brand.status_code == 201, brand.text
    headers = auth_headers(brand.json()["user"]["id"], "customer")
    assert client.get("/api/v1/enquiries", headers=headers).status_code == 403
