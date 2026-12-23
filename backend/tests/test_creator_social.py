from datetime import timedelta, timezone

import httpx

from tests.conftest import auth_headers, make_admin, register
from app.core.config import settings
from app.core.utils import utcnow
from app.models import (
    CreatorComment,
    CreatorMetricSnapshot,
    CreatorPost,
    CreatorProfile,
    CreatorSocialConnection,
)
from app.services import creator_social_oauth
from app.services.creator_social_oauth import consume_state, start_authorization


def _creator(client, role="customer", name="Creator One"):
    user = register(client, role=role, name=name)
    headers = auth_headers(user["id"], role)
    response = client.put(
        "/api/v1/creator/profile",
        headers=headers,
        json={
            "display_name": name,
            "bio": "Local craft and toy creator",
            "category": "handicrafts",
            "location": "Hyderabad",
            "portfolio_url": "https://example.com/portfolio",
            "platforms": [{
                "platform": "instagram",
                "url": "https://instagram.com/creator-one",
                "followers": 1200,
                "rates": [],
            }],
            "is_discoverable": True,
        },
    )
    assert response.status_code == 200, response.text
    return user, headers, response.json()


def test_creator_role_registration_and_moderated_social_post_flow(client, db):
    user, headers, profile = _creator(client)
    assert user["role"] == "customer"
    assert profile["audience_source"] == "self_reported"

    story = client.post(
        "/api/v1/creator/posts",
        headers=headers,
        json={
            "content_type": "story",
            "media_url": "https://example.com/story.jpg",
            "caption": "A new handmade toy",
        },
    )
    assert story.status_code == 201, story.text
    submitted = story.json()
    assert submitted["status"] == "pending_review"
    assert submitted["expires_at"] is None
    assert client.get("/api/v1/public/creator-posts").json() == []

    admin = make_admin(db)
    queue = client.get(
        "/api/v1/admin/creator-posts",
        headers=auth_headers(admin.id, "admin"),
    )
    assert queue.status_code == 200
    assert [row["id"] for row in queue.json()] == [submitted["id"]]
    reviewed = client.post(
        f"/api/v1/admin/creator-posts/{submitted['id']}/review",
        headers=auth_headers(admin.id, "admin"),
        json={"action": "approve", "note": "Reviewed"},
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "approved"
    assert db.get(CreatorPost, submitted["id"]).expires_at is not None
    feed = client.get("/api/v1/public/creator-posts")
    assert feed.status_code == 200
    assert feed.json()[0]["creator_id"] == profile["id"]
    assert feed.json()[0]["content_type"] == "story"

    db_post = db.get(CreatorPost, submitted["id"])
    db_post.expires_at = utcnow() - timedelta(seconds=1)
    db.commit()
    assert client.get("/api/v1/public/creator-posts").json() == []


def test_creator_post_ownership_discovery_privacy_and_url_validation(client):
    _owner, owner_headers, profile = _creator(client, name="Creator Owner")
    _other, other_headers, _ = _creator(client, name="Creator Other")
    post = client.post(
        "/api/v1/creator/posts",
        headers=owner_headers,
        json={"content_type": "reel", "media_url": "https://example.com/reel.mp4"},
    )
    post_id = post.json()["id"]
    assert client.delete(f"/api/v1/creator/posts/{post_id}", headers=other_headers).status_code == 404

    invalid = client.post(
        "/api/v1/creator/posts",
        headers=owner_headers,
        json={"content_type": "post", "media_url": "http://example.com/image.jpg"},
    )
    assert invalid.status_code == 422

    public = client.get("/api/v1/public/creator-profiles?q=Creator+Owner")
    assert [item["id"] for item in public.json()] == [profile["id"]]
    hidden = client.put(
        "/api/v1/creator/profile",
        headers=owner_headers,
        json={
            "display_name": "Creator Owner",
            "category": "handicrafts",
            "is_discoverable": False,
            "platforms": [],
        },
    )
    assert hidden.status_code == 200, hidden.text
    assert client.get("/api/v1/public/creator-profiles?q=Creator+Owner").json() == []


def test_creator_media_upload_is_private_until_approved_and_supports_ranges(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "creator_media_dir", str(tmp_path))
    owner, owner_headers, profile = _creator(client, name="Media Owner")
    _viewer, viewer_headers, _viewer_profile = _creator(client, name="Media Viewer")
    image = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
    upload = client.post(
        "/api/v1/creator/posts/upload",
        headers=owner_headers,
        data={"content_type": "post", "caption": "Uploaded craft photo", "visibility": "followers"},
        files={"file": ("craft.png", image, "image/png")},
    )
    assert upload.status_code == 201, upload.text
    post = upload.json()
    assert post["media_content_type"] == "image/png"
    assert post["status"] == "pending_review"
    assert client.get(post["media_url"], headers=viewer_headers).status_code == 404
    assert client.get(post["media_url"]).status_code == 404
    assert client.get(f"/api/v1/creator/posts/{post['id']}/media", headers=owner_headers).status_code == 200

    assert client.get(f"/api/v1/creator/posts/{post['id']}/media", headers=viewer_headers).status_code == 404

    admin = make_admin(db)
    admin_headers = auth_headers(admin.id, "admin")
    assert client.get(
        f"/api/v1/admin/creator-posts/{post['id']}/media",
        headers=viewer_headers,
    ).status_code == 403
    assert client.get(
        f"/api/v1/admin/creator-posts/{post['id']}/media",
        headers=admin_headers,
    ).status_code == 200

    queue = client.get("/api/v1/admin/creator-posts", headers=admin_headers)
    queued_post = next(item for item in queue.json() if item["id"] == post["id"])
    assert queued_post["media_url"] == f"/api/v1/admin/creator-posts/{post['id']}/media"
    review = client.post(
        f"/api/v1/admin/creator-posts/{post['id']}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Accepted"},
    )
    assert review.status_code == 200, review.text
    assert client.get(post["media_url"], headers=viewer_headers).status_code == 404
    assert client.post(
        f"/api/v1/creator/profiles/{profile['id']}/follow",
        headers=viewer_headers,
    ).status_code == 200
    media = client.get(post["media_url"], headers={**viewer_headers, "Range": "bytes=0-7"})
    assert media.status_code == 206
    assert media.content == image[:8]
    assert media.headers["content-range"] == f"bytes 0-7/{len(image)}"

    assert client.post(f"/api/v1/creator/profiles/{profile['id']}/block", headers=viewer_headers).status_code == 200
    assert client.get(post["media_url"], headers=viewer_headers).status_code == 404
    assert client.delete(
        f"/api/v1/creator/blocks/{owner['id']}",
        headers=viewer_headers,
    ).status_code == 200
    assert client.get(post["media_url"], headers=viewer_headers).status_code == 404
    assert client.post(
        f"/api/v1/creator/profiles/{profile['id']}/follow",
        headers=viewer_headers,
    ).status_code == 200
    assert client.get(post["media_url"], headers=viewer_headers).status_code == 200

    public_upload = client.post(
        "/api/v1/creator/posts/upload",
        headers=owner_headers,
        data={"content_type": "post", "caption": "Public craft photo", "visibility": "public"},
        files={"file": ("public.png", image, "image/png")},
    )
    assert public_upload.status_code == 201
    public_post = public_upload.json()
    assert client.post(
        f"/api/v1/admin/creator-posts/{public_post['id']}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Accepted"},
    ).status_code == 200
    assert client.get(public_post["media_url"]).status_code == 200

    corrupt = client.post(
        "/api/v1/creator/posts/upload",
        headers=owner_headers,
        data={"content_type": "reel", "caption": "Not a valid video"},
        files={"file": ("fake.mp4", b"not a movie", "video/mp4")},
    )
    assert corrupt.status_code == 422
    invalid_reel = client.post(
        "/api/v1/creator/posts/upload",
        headers=owner_headers,
        data={"content_type": "reel", "caption": "Reels need video media"},
        files={"file": ("craft.png", image, "image/png")},
    )
    assert invalid_reel.status_code == 422


def test_creator_follow_like_comment_report_block_and_appeal_lifecycle(client, db):
    owner, owner_headers, owner_profile = _creator(client, name="Social Creator")
    viewer, viewer_headers, _viewer_profile = _creator(client, name="Social Viewer")
    post = client.post(
        "/api/v1/creator/posts",
        headers=owner_headers,
        json={
            "content_type": "reel",
            "media_url": "https://example.com/reel.mp4",
            "visibility": "followers",
            "caption": "Behind the scenes",
        },
    )
    post_id = post.json()["id"]
    admin = make_admin(db)
    admin_headers = auth_headers(admin.id, "admin")
    assert client.post(
        f"/api/v1/admin/creator-posts/{post_id}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Approved"},
    ).status_code == 200
    assert client.get("/api/v1/public/creator-posts").json() == []

    followed = client.post(f"/api/v1/creator/profiles/{owner_profile['id']}/follow", headers=viewer_headers)
    assert followed.status_code == 200
    assert client.post(f"/api/v1/creator/profiles/{owner_profile['id']}/follow", headers=viewer_headers).json()["following"] is True
    portfolio = client.get(f"/api/v1/public/creator-profiles/{owner_profile['id']}", headers=viewer_headers)
    assert portfolio.json()["following"] is True
    assert portfolio.json()["is_owner"] is False
    assert client.post(f"/api/v1/creator/posts/{post_id}/like", headers=viewer_headers).json()["like_count"] == 1
    assert client.post(f"/api/v1/creator/posts/{post_id}/like", headers=viewer_headers).json()["like_count"] == 1
    assert client.get("/api/v1/public/creator-posts", headers=viewer_headers).json()[0]["liked"] is True

    comment = client.post(
        f"/api/v1/creator/posts/{post_id}/comments",
        headers=viewer_headers,
        json={"body": "Great work"},
    )
    assert comment.status_code == 201, comment.text
    assert client.get(f"/api/v1/creator/posts/{post_id}/comments", headers=viewer_headers).json() == []
    assert client.post(
        f"/api/v1/admin/creator-comments/{comment.json()['id']}/review",
        headers=admin_headers,
        json={"action": "approve", "note": "Allowed"},
    ).status_code == 200
    assert len(client.get(f"/api/v1/creator/posts/{post_id}/comments", headers=viewer_headers).json()) == 1

    report = client.post(
        f"/api/v1/creator/posts/{post_id}/report",
        headers=viewer_headers,
        json={"reason": "other", "details": "Please review this content"},
    )
    assert report.status_code == 201
    queue = client.get("/api/v1/admin/creator-reports", headers=admin_headers)
    assert queue.status_code == 200
    assert queue.json()[0]["id"] == report.json()["id"]
    decision = client.post(
        f"/api/v1/admin/creator-reports/{report.json()['id']}/review",
        headers=admin_headers,
        json={"action": "uphold", "note": "Policy violation confirmed"},
    )
    assert decision.status_code == 200
    assert client.get("/api/v1/public/creator-posts", headers=viewer_headers).json() == []

    appeal = client.post(
        f"/api/v1/creator/posts/{post_id}/appeals",
        headers=owner_headers,
        json={"message": "Please reconsider this review with the missing context."},
    )
    assert appeal.status_code == 201
    restore = client.post(
        f"/api/v1/admin/creator-appeals/{appeal.json()['id']}/review",
        headers=admin_headers,
        json={"action": "restore", "note": "Appeal accepted"},
    )
    assert restore.status_code == 200
    assert client.get("/api/v1/public/creator-posts", headers=viewer_headers).json()[0]["id"] == post_id

    blocked = client.post(f"/api/v1/creator/profiles/{owner_profile['id']}/block", headers=viewer_headers)
    assert blocked.status_code == 200
    assert client.get("/api/v1/creator/blocks", headers=viewer_headers).json() == [
        {"user_id": owner["id"], "name": "Social Creator"}
    ]
    assert client.get(f"/api/v1/public/creator-profiles/{owner_profile['id']}", headers=viewer_headers).status_code == 404
    assert client.post(f"/api/v1/creator/posts/{post_id}/like", headers=viewer_headers).status_code == 404
    assert client.post(
        f"/api/v1/creator/posts/{post_id}/comments",
        headers=viewer_headers,
        json={"body": "Blocked interaction"},
    ).status_code == 404
    assert client.post(
        f"/api/v1/creator/profiles/{owner_profile['id']}/follow",
        headers=viewer_headers,
    ).status_code == 404
    assert client.delete(f"/api/v1/creator/blocks/{owner['id']}", headers=viewer_headers).status_code == 200
    assert client.delete(f"/api/v1/creator/posts/{post_id}/like", headers=viewer_headers).json()["liked"] is False
    assert client.delete(f"/api/v1/creator/posts/{post_id}/like", headers=viewer_headers).json()["liked"] is False
    assert client.delete(f"/api/v1/creator/profiles/{owner_profile['id']}/follow", headers=viewer_headers).json()["following"] is False
    assert db.query(CreatorComment).filter(CreatorComment.id == comment.json()["id"]).one().status == "approved"
    assert owner["id"] != viewer["id"]


def test_creator_oauth_state_is_bound_single_use_and_expiring(client, db, monkeypatch):
    user = register(client, name="OAuth State Creator")
    monkeypatch.setattr(settings, "meta_redirect_uri", "https://api.example.test/api/v1/creator/social/instagram/callback")
    authorization_url = start_authorization(db, user["id"])
    from urllib.parse import parse_qs, urlparse

    state = parse_qs(urlparse(authorization_url).query)["state"][0]
    assert consume_state(db, state) == user["id"]
    assert consume_state(db, state) is None

    expired_url = start_authorization(db, user["id"])
    expired_state = parse_qs(urlparse(expired_url).query)["state"][0]
    state_hash = __import__("hashlib").sha256(expired_state.encode()).hexdigest()
    from app.models import CreatorOAuthState

    db.get(CreatorOAuthState, state_hash).expires_at = utcnow() - timedelta(seconds=1)
    db.commit()
    assert consume_state(db, expired_state) is None


def test_social_accounts_report_expiry_and_oauth_disabled_without_configuration(client, db, monkeypatch):
    user, headers, profile = _creator(client, name="No OAuth Creator")
    connection = CreatorSocialConnection(
        id="expired-social-connection",
        user_id=user["id"],
        provider="instagram",
        external_user_id="local-test-account",
        username="local-test",
        scopes=[],
        token_ciphertext="",
        status="connected",
        last_error_code="",
        expires_at=utcnow() - timedelta(seconds=1),
    )
    db.add(connection)
    db.commit()
    accounts = client.get("/api/v1/creator/social/accounts", headers=headers)
    assert accounts.status_code == 200
    assert accounts.json()[0]["status"] == "expired"
    assert profile["id"]

    monkeypatch.setattr(settings, "meta_app_id", "")
    monkeypatch.setattr(settings, "meta_app_secret", "")
    monkeypatch.setattr(settings, "meta_redirect_uri", "")
    monkeypatch.setattr(settings, "meta_graph_version", "")
    monkeypatch.setattr(settings, "meta_token_kms_key_id", "")
    unavailable = client.post("/api/v1/creator/social/instagram/start", headers=headers)
    assert unavailable.status_code == 503


def test_creator_analytics_sharing_is_explicit_and_insights_scope_is_required(client, db):
    user, headers, profile_data = _creator(client, name="Consent Creator")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user["id"]).one()
    connection = CreatorSocialConnection(
        id="consent-connection",
        user_id=user["id"],
        provider="instagram",
        external_user_id="consent-account",
        username="consent_creator",
        scopes=["instagram_business_basic"],
        token_ciphertext="encrypted-token",
        status="connected",
    )
    db.add(connection)
    db.commit()

    before = client.get("/api/v1/creator/analytics", headers=headers)
    assert before.status_code == 200
    assert before.json()["sharing_enabled"] is False
    consent = client.put(
        "/api/v1/creator/analytics-sharing",
        headers=headers,
        json={"enabled": True},
    )
    assert consent.status_code == 200
    assert consent.json()["sharing_enabled"] is True
    denied = client.post(
        f"/api/v1/creator/social/accounts/{connection.id}/sync",
        headers=headers,
    )
    assert denied.status_code == 403
    assert db.get(CreatorSocialConnection, connection.id).last_sync_status == "never"
    assert profile_data["id"] == profile.id


def test_meta_insights_sync_persists_only_returned_numeric_metrics(client, db, monkeypatch):
    user, _headers, profile_data = _creator(client, name="Sync Creator")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user["id"]).one()
    connection = CreatorSocialConnection(
        id="sync-social-connection",
        user_id=profile.user_id,
        provider="instagram",
        external_user_id="sync-ig-account",
        username="sync_creator",
        scopes=["instagram_business_basic", "instagram_business_manage_insights"],
        token_ciphertext="encrypted-token",
        status="connected",
    )
    db.add(connection)
    db.commit()

    for key, value in {
        "meta_app_id": "test-app",
        "meta_app_secret": "test-secret",
        "meta_redirect_uri": "https://example.test/callback",
        "meta_graph_version": "v99.0",
        "meta_token_kms_key_id": "test-kms-key",
    }.items():
        monkeypatch.setattr(settings, key, value)
    monkeypatch.setattr(creator_social_oauth, "decrypt_token", lambda _ciphertext, _user_id: "test-token")

    original_client = httpx.Client

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-token"
        if request.url.path.endswith("/me/insights"):
            return httpx.Response(200, json={"data": [
                {"name": "reach", "values": [{"value": 812}]},
                {"name": "profile_views", "values": [{"value": 93}]},
                {"name": "unrequested_metric", "values": [{"value": 999}]},
            ]})
        return httpx.Response(200, json={
            "user_id": "sync-ig-account",
            "username": "sync_creator",
            "followers_count": 2200,
            "media_count": 120,
        })

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(
        creator_social_oauth.httpx,
        "Client",
        lambda *args, **kwargs: original_client(transport=transport, *args, **kwargs),
    )
    updated, captured_at = creator_social_oauth.sync_creator_insights(db, connection, profile)
    rows = db.query(CreatorMetricSnapshot).filter(
        CreatorMetricSnapshot.creator_profile_id == profile.id,
    ).all()
    assert updated == 4
    assert {row.metric: row.value for row in rows} == {
        "instagram_followers": 2200,
        "instagram_media_count": 120,
        "instagram_reach": 812,
        "instagram_profile_views": 93,
    }
    assert all(
        row.source == "meta_api"
        and row.captured_at.replace(tzinfo=timezone.utc) == captured_at
        for row in rows
    )
