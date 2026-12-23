import base64
import hashlib
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import boto3
import httpx
from botocore.exceptions import BotoCoreError, ClientError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ValidationError
from app.core.utils import utcnow
from app.models import CreatorMetricSnapshot, CreatorOAuthState, CreatorProfile, CreatorSocialConnection

PROVIDER = "instagram"
REQUIRED_SCOPES = {"instagram_business_basic"}
INSIGHTS_SCOPE = "instagram_business_manage_insights"


def _utc(value):
    return value.replace(tzinfo=utcnow().tzinfo) if value.tzinfo is None else value


class SocialProviderError(Exception):
    pass


def configured() -> bool:
    return all((
        settings.meta_app_id,
        settings.meta_app_secret,
        settings.meta_redirect_uri,
        settings.meta_graph_version,
        settings.meta_token_kms_key_id,
    ))


def _validate_redirect_uri() -> None:
    redirect_uri = settings.meta_redirect_uri.strip()
    if not redirect_uri.startswith("https://") and settings.environment == "production":
        raise ValidationError("Instagram OAuth requires a configured HTTPS callback in production")
    if not redirect_uri:
        raise ValidationError("Instagram OAuth callback is not configured")


def start_authorization(db: Session, user_id: str) -> str:
    _validate_redirect_uri()
    raw_state = secrets.token_urlsafe(32)
    db.add(CreatorOAuthState(
        state_hash=hashlib.sha256(raw_state.encode()).hexdigest(),
        user_id=user_id,
        created_at=utcnow(),
        expires_at=utcnow() + timedelta(minutes=10),
    ))
    db.commit()
    query = urlencode({
        "client_id": settings.meta_app_id,
        "redirect_uri": settings.meta_redirect_uri,
        "response_type": "code",
        "scope": settings.meta_oauth_scopes,
        "state": raw_state,
    })
    return f"https://www.instagram.com/oauth/authorize?{query}"


def consume_state(db: Session, raw_state: str) -> str | None:
    state_hash = hashlib.sha256(raw_state.encode()).hexdigest()
    row = db.get(CreatorOAuthState, state_hash)
    if not row:
        return None
    user_id = row.user_id if _utc(row.expires_at) > utcnow() else None
    db.delete(row)
    db.commit()
    return user_id


def _json_response(response: httpx.Response) -> dict:
    try:
        body = response.json()
    except ValueError as exc:
        raise SocialProviderError("invalid_provider_response") from exc
    if response.is_error or not isinstance(body, dict):
        raise SocialProviderError("provider_request_failed")
    if body.get("error"):
        raise SocialProviderError("provider_rejected_request")
    return body


def exchange_code(code: str) -> tuple[str, str, str, set[str], int | None]:
    if not configured():
        raise SocialProviderError("provider_not_configured")
    _validate_redirect_uri()
    with httpx.Client(timeout=15.0, follow_redirects=False) as client:
        response = client.post(
            "https://api.instagram.com/oauth/access_token",
            data={
                "client_id": settings.meta_app_id,
                "client_secret": settings.meta_app_secret,
                "grant_type": "authorization_code",
                "redirect_uri": settings.meta_redirect_uri,
                "code": code,
            },
        )
        short = _json_response(response)
        short_token = short.get("access_token")
        if not isinstance(short_token, str) or not short_token:
            raise SocialProviderError("provider_token_missing")

        graph_base = f"https://graph.instagram.com/{settings.meta_graph_version}"
        long_response = client.get(
            f"{graph_base}/access_token",
            params={
                "grant_type": "ig_exchange_token",
                "client_secret": settings.meta_app_secret,
                "access_token": short_token,
            },
        )
        long_lived = _json_response(long_response)
        token = long_lived.get("access_token")
        if not isinstance(token, str) or not token:
            raise SocialProviderError("provider_token_missing")

        profile_response = client.get(
            f"{graph_base}/me",
            params={"fields": "user_id,username"},
            headers={"Authorization": f"Bearer {token}"},
        )
        profile = _json_response(profile_response)

    external_user_id = profile.get("user_id") or profile.get("id")
    username = profile.get("username", "")
    raw_scopes = short.get("permissions") or []
    if isinstance(raw_scopes, str):
        scopes = set(filter(None, raw_scopes.split(",")))
    elif isinstance(raw_scopes, list):
        scopes = {str(scope) for scope in raw_scopes if isinstance(scope, str)}
    else:
        scopes = set()
    expires_in = long_lived.get("expires_in")
    if not isinstance(external_user_id, (str, int)) or not str(external_user_id):
        raise SocialProviderError("provider_profile_missing")
    if not isinstance(username, str):
        username = ""
    if not isinstance(expires_in, int) or expires_in < 1:
        expires_in = None
    return token, str(external_user_id), username[:100], scopes, expires_in


def encrypt_token(token: str, user_id: str) -> str:
    if not settings.meta_token_kms_key_id:
        raise SocialProviderError("token_encryption_not_configured")
    try:
        result = boto3.client("kms", region_name=settings.s3_region).encrypt(
            KeyId=settings.meta_token_kms_key_id,
            Plaintext=token.encode(),
            EncryptionContext={"user_id": user_id, "provider": PROVIDER},
        )
    except (BotoCoreError, ClientError) as exc:
        raise SocialProviderError("token_encryption_failed") from exc
    return base64.b64encode(result["CiphertextBlob"]).decode("ascii")


def decrypt_token(ciphertext: str, user_id: str) -> str:
    try:
        result = boto3.client("kms", region_name=settings.s3_region).decrypt(
            CiphertextBlob=base64.b64decode(ciphertext, validate=True),
            EncryptionContext={"user_id": user_id, "provider": PROVIDER},
        )
    except (BotoCoreError, ClientError, ValueError) as exc:
        raise SocialProviderError("token_decryption_failed") from exc
    return result["Plaintext"].decode()


def save_connection(
    db: Session,
    user_id: str,
    token: str,
    external_user_id: str,
    username: str,
    scopes: set[str],
    expires_in: int | None,
) -> CreatorSocialConnection:
    ciphertext = encrypt_token(token, user_id)
    connection = db.query(CreatorSocialConnection).filter(
        CreatorSocialConnection.user_id == user_id,
        CreatorSocialConnection.provider == PROVIDER,
        CreatorSocialConnection.external_user_id == external_user_id,
    ).first()
    if not connection:
        connection = CreatorSocialConnection(
            user_id=user_id,
            provider=PROVIDER,
            external_user_id=external_user_id,
            username=username,
            scopes=sorted(scopes),
            token_ciphertext=ciphertext,
            status="connected" if REQUIRED_SCOPES.issubset(scopes) else "limited_permissions",
            last_error_code="",
            expires_at=utcnow() + timedelta(seconds=expires_in) if expires_in else None,
            connected_at=utcnow(),
        )
        db.add(connection)
    else:
        connection.username = username
        connection.scopes = sorted(scopes)
        connection.token_ciphertext = ciphertext
        connection.status = "connected" if REQUIRED_SCOPES.issubset(scopes) else "limited_permissions"
        connection.last_error_code = ""
        connection.expires_at = utcnow() + timedelta(seconds=expires_in) if expires_in else None
        connection.connected_at = utcnow()
    db.commit()
    db.refresh(connection)
    return connection


def refresh_connection(db: Session, connection: CreatorSocialConnection) -> None:
    if not connection.token_ciphertext:
        raise SocialProviderError("reconnect_required")
    token = decrypt_token(connection.token_ciphertext, connection.user_id)
    with httpx.Client(timeout=15.0, follow_redirects=False) as client:
        response = client.get(
            f"https://graph.instagram.com/{settings.meta_graph_version}/refresh_access_token",
            params={"grant_type": "ig_refresh_token"},
            headers={"Authorization": f"Bearer {token}"},
        )
        body = _json_response(response)
    refreshed = body.get("access_token")
    expires_in = body.get("expires_in")
    if not isinstance(refreshed, str) or not refreshed:
        raise SocialProviderError("provider_token_missing")
    connection.token_ciphertext = encrypt_token(refreshed, connection.user_id)
    connection.expires_at = utcnow() + timedelta(seconds=expires_in) if isinstance(expires_in, int) else None
    connection.status = "connected"
    connection.last_error_code = ""
    db.commit()


def sync_creator_insights(
    db: Session,
    connection: CreatorSocialConnection,
    profile: CreatorProfile,
) -> tuple[int, datetime]:
    if INSIGHTS_SCOPE not in (connection.scopes or []):
        raise SocialProviderError("insights_permission_not_granted")
    if connection.status != "connected" or not connection.token_ciphertext:
        raise SocialProviderError("connection_not_active")
    if not configured():
        raise SocialProviderError("provider_not_configured")
    if connection.expires_at and _utc(connection.expires_at) <= utcnow():
        raise SocialProviderError("reconnect_required")

    token = decrypt_token(connection.token_ciphertext, connection.user_id)
    graph_base = f"https://graph.instagram.com/{settings.meta_graph_version.strip()}"
    try:
        with httpx.Client(timeout=15.0, follow_redirects=False) as client:
            profile_response = client.get(
                f"{graph_base}/me",
                params={"fields": "user_id,username,followers_count,media_count"},
                headers={"Authorization": f"Bearer {token}"},
            )
            account = _json_response(profile_response)
            insights_response = client.get(
                f"{graph_base}/me/insights",
                params={"metric": "reach,profile_views", "period": "day"},
                headers={"Authorization": f"Bearer {token}"},
            )
            insights = _json_response(insights_response)
    except httpx.HTTPError as exc:
        raise SocialProviderError("provider_request_failed") from exc

    values: dict[str, int | float] = {}
    for api_name, metric_name in (
        ("followers_count", "instagram_followers"),
        ("media_count", "instagram_media_count"),
    ):
        value = account.get(api_name)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values[metric_name] = value
    metric_names = {"reach": "instagram_reach", "profile_views": "instagram_profile_views"}
    for item in insights.get("data", []):
        if not isinstance(item, dict):
            continue
        metric_name = metric_names.get(item.get("name"))
        points = item.get("values")
        if not metric_name or not isinstance(points, list) or not points:
            continue
        value = points[-1].get("value") if isinstance(points[-1], dict) else None
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values[metric_name] = value

    captured_at = utcnow()
    db.add_all([
        CreatorMetricSnapshot(
            creator_profile_id=profile.id,
            social_connection_id=connection.id,
            metric=metric,
            value=float(value),
            source="meta_api",
            captured_at=captured_at,
        )
        for metric, value in values.items()
    ])
    db.commit()
    return len(values), captured_at
