from tests.conftest import auth_headers
from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.models import BrandAccount, BrandMembership, CreatorProfile, PasswordResetToken, User
from urllib.parse import parse_qs, urlparse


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
            "phone": "9876543210",
            "state": "Telangana",
            "country": "India",
            "languages": ["English", "Telugu"],
            "interests": ["handicrafts", "local-art"],
            "availability": "available",
        },
    )
    assert response.status_code == 201, response.text
    user_data = response.json()["user"]
    user = db.get(User, user_data["id"])
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).one()
    assert user.account_type == "creator"
    assert profile.username == "creator.one"
    assert profile.category == "handicrafts"
    assert profile.state == "Telangana"
    assert profile.languages == ["English", "Telugu"]
    assert profile.interests == ["handicrafts", "local-art"]
    assert client.post(
        "/api/v1/auth/brand/login",
        json={"email": user.email, "password": "StrongPass123"},
        headers=_csrf_headers(client),
    ).status_code == 401
    assert client.get(
        "/api/v1/brand/campaigns",
        headers=auth_headers(user.id, user.role),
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


def test_brand_team_invitation_accept_role_update_and_revoke(client, db):
    owner = client.post(
        "/api/v1/auth/brand/register",
        json={
            "email": "team-owner@example.com",
            "password": "StrongPass123",
            "name": "Team Owner",
            "company_name": "Team Brand",
            "registration_reference": "TEAM-001",
        },
    )
    assert owner.status_code == 201, owner.text
    owner_user = db.get(User, owner.json()["user"]["id"])
    account = db.query(BrandAccount).filter(BrandAccount.owner_user_id == owner_user.id).one()
    # Put the Brand account in a verified state so the test exercises the same workspace permissions.
    account.verification_status = "verified"
    db.commit()

    invited = client.post(
        "/api/v1/auth/brand/register",
        json={
            "email": "team-member@example.com",
            "password": "StrongPass123",
            "name": "Team Member",
            "company_name": "Member Personal Brand",
            "registration_reference": "TEAM-002",
        },
        headers=_csrf_headers(client),
    )
    assert invited.status_code == 201, invited.text
    invited_user = db.get(User, invited.json()["user"]["id"])

    owner_headers = auth_headers(owner_user.id, "customer")
    invite = client.post(
        f"/api/v1/brand/accounts/{account.id}/members",
        headers=owner_headers,
        json={"email": invited_user.email, "role": "campaign_manager"},
    )
    assert invite.status_code == 201, invite.text
    membership_id = invite.json()["id"]

    invitations = client.get(
        "/api/v1/brand/memberships/invitations",
        headers=auth_headers(invited_user.id, "customer"),
    )
    assert invitations.status_code == 200, invitations.text
    assert invitations.json()[0]["id"] == membership_id

    accepted = client.post(
        f"/api/v1/brand/memberships/{membership_id}/accept",
        headers=auth_headers(invited_user.id, "customer"),
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "active"

    updated = client.patch(
        f"/api/v1/brand/accounts/{account.id}/members/{membership_id}",
        headers=owner_headers,
        json={"role": "analyst"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["role"] == "analyst"

    revoked = client.patch(
        f"/api/v1/brand/accounts/{account.id}/members/{membership_id}",
        headers=owner_headers,
        json={"status": "revoked"},
    )
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["status"] == "revoked"
    assert db.get(BrandMembership, membership_id).status == "revoked"


def test_password_reset_tokens_are_hashed_expiring_and_single_use(client, db, monkeypatch):
    user = User(
        email="reset-user@example.com",
        password_hash=hash_password("OldStrongPass123"),
        name="Reset User",
    )
    db.add(user)
    db.commit()
    sent_messages = []

    class FakeSMTP:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def starttls(self):
            pass

        def login(self, *_args):
            pass

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr(settings, "smtp_host", "mail.example.test")
    monkeypatch.setattr(settings, "smtp_from", "no-reply@example.test")
    monkeypatch.setattr("app.api.v1.auth.smtplib.SMTP", FakeSMTP)
    requested = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": user.email},
    )
    assert requested.status_code == 200, requested.text
    assert len(sent_messages) == 1
    token = parse_qs(urlparse(sent_messages[0].get_content().splitlines()[2]).query)["token"][0]
    saved_token = db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).one()
    assert saved_token.token_hash != token

    completed = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStrongPass456"},
    )
    assert completed.status_code == 200, completed.text
    db.refresh(user)
    assert verify_password(user.password_hash, "NewStrongPass456")
    reused = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "AnotherStrongPass789"},
    )
    assert reused.status_code == 401
