import hashlib
import hmac
import json
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.deps import CurrentSeller, CurrentUser
from app.core.errors import NotFound, ValidationError
from app.core.utils import utcnow
from app.models import (
    ChannelConversation,
    ChannelMessage,
    CrmChannelIdentity,
    CrmCustomer,
    InstagramConnection,
)
from app.schemas.models import (
    ChannelConversationOut,
    ChannelMessageOut,
    InstagramConnectionIn,
    InstagramConnectionOut,
    MessageIn,
)
from app.services import audit
from app.services.creator_social_oauth import decrypt_token, encrypt_token, SocialProviderError

seller_router = APIRouter(prefix="/seller/crm/instagram", tags=["Instagram inbox"])
public_router = APIRouter(prefix="/public/webhooks/instagram", tags=["Instagram webhooks"])


@seller_router.get("/connection", response_model=InstagramConnectionOut)
def instagram_connection(seller: CurrentSeller, db: Session = Depends(get_db)):
    row = db.query(InstagramConnection).filter(InstagramConnection.seller_id == seller.id).first()
    if not row:
        return InstagramConnectionOut(
            id="", instagram_account_id="", page_id="", username="", scopes=[],
            status="pending_credentials", expires_at=None, last_error="",
            connected_at=None, created_at=utcnow(),
        )
    return InstagramConnectionOut.model_validate(row)


@seller_router.post("/connection", response_model=InstagramConnectionOut)
def save_instagram_connection(
    payload: InstagramConnectionIn,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    if not settings.meta_app_id or not settings.meta_app_secret or not settings.meta_token_kms_key_id:
        raise HTTPException(status_code=503, detail="Instagram App credentials or token encryption are not configured")
    if not settings.meta_graph_version:
        raise HTTPException(status_code=503, detail="Instagram Graph API version is not configured")
    try:
        with httpx.Client(timeout=15) as client:
            verification = client.get(
                f"https://graph.instagram.com/{settings.meta_graph_version}/me",
                params={"fields": "user_id,username", "access_token": payload.access_token.strip()},
            )
        verification_body = verification.json() if verification.content else {}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Could not verify Instagram access token") from exc
    if verification.is_error:
        message = str(verification_body.get("error", {}).get("message", "Instagram rejected the access token"))
        raise HTTPException(status_code=400, detail=message)
    verified_id = str(
        verification_body.get("user_id")
        or verification_body.get("id")
        or ""
    )
    if verified_id and verified_id != payload.instagram_account_id.strip():
        raise ValidationError("Instagram account ID does not match the access token")
    try:
        ciphertext = encrypt_token(payload.access_token.strip(), seller.user_id)
    except SocialProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    row = db.query(InstagramConnection).filter(InstagramConnection.seller_id == seller.id).first()
    if not row:
        row = InstagramConnection(seller_id=seller.id)
        db.add(row)
    row.instagram_account_id = payload.instagram_account_id.strip()
    row.page_id = payload.page_id.strip()
    row.username = payload.username.strip()
    row.scopes = ["instagram_business_basic", "instagram_business_manage_messages"]
    row.token_ciphertext = ciphertext
    row.status = "connected"
    row.last_error = ""
    row.connected_at = utcnow()
    db.commit()
    db.refresh(row)
    audit.record(db, user, "instagram.connection_saved", "instagram_connection", row.id, {
        "instagram_account_id": row.instagram_account_id,
        "page_id": row.page_id,
    })
    db.commit()
    return InstagramConnectionOut.model_validate(row)


@seller_router.get("/conversations", response_model=list[ChannelConversationOut])
def instagram_conversations(seller: CurrentSeller, db: Session = Depends(get_db)):
    rows = (
        db.query(ChannelConversation)
        .filter(ChannelConversation.seller_id == seller.id, ChannelConversation.provider == "instagram")
        .order_by(ChannelConversation.last_message_at.desc().nullslast())
        .all()
    )
    result = []
    for row in rows:
        messages = (
            db.query(ChannelMessage)
            .filter(ChannelMessage.conversation_id == row.id)
            .order_by(ChannelMessage.created_at.asc())
            .all()
        )
        result.append(ChannelConversationOut(
            id=row.id,
            customer_id=row.customer_id,
            provider=row.provider,
            external_thread_id=row.external_thread_id,
            participant_external_id=row.participant_external_id,
            participant_name=row.participant_name,
            status=row.status,
            unread_count=row.unread_count,
            last_message_at=row.last_message_at,
            messages=[ChannelMessageOut.model_validate(message) for message in messages],
        ))
    return result


@seller_router.post("/conversations/{conversation_id}/messages", response_model=ChannelMessageOut)
def send_instagram_message(
    conversation_id: str,
    payload: MessageIn,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    conversation = db.get(ChannelConversation, conversation_id)
    if not conversation or conversation.seller_id != seller.id or conversation.provider != "instagram":
        raise NotFound("Instagram conversation not found")
    connection = db.query(InstagramConnection).filter(InstagramConnection.seller_id == seller.id).first()
    if not connection or connection.status != "connected" or not connection.token_ciphertext:
        raise ValidationError("Instagram inbox credentials are not connected")
    if not settings.meta_graph_version:
        raise ValidationError("Instagram Graph API version is not configured")
    try:
        token = decrypt_token(connection.token_ciphertext, seller.user_id)
    except (SocialProviderError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Instagram access token could not be decrypted") from exc

    base = f"https://graph.instagram.com/{settings.meta_graph_version}"
    try:
        with httpx.Client(timeout=15) as client:
            response = client.post(
                f"{base}/{connection.instagram_account_id}/messages",
                params={"access_token": token},
                json={
                    "recipient": {"id": conversation.participant_external_id},
                    "message": {"text": payload.body.strip()},
                },
            )
        provider = response.json() if response.content else {}
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Instagram message service unavailable") from exc
    if response.is_error:
        connection.last_error = str(provider.get("error", {}).get("message", "Instagram rejected the message"))[:500]
        db.commit()
        raise HTTPException(status_code=502, detail=connection.last_error)

    provider_message_id = str(provider.get("message_id") or provider.get("id") or "")
    if not provider_message_id:
        raise HTTPException(status_code=502, detail="Instagram did not return a message id")
    row = ChannelMessage(
        conversation_id=conversation.id,
        provider_message_id=provider_message_id,
        direction="outbound",
        sender_external_id=connection.instagram_account_id,
        recipient_external_id=conversation.participant_external_id,
        body=payload.body.strip(),
        status="sent",
    )
    db.add(row)
    conversation.last_message_at = utcnow()
    conversation.unread_count = 0
    db.commit()
    db.refresh(row)
    audit.record(db, user, "instagram.message_sent", "channel_conversation", conversation.id, {
        "provider_message_id": provider_message_id,
    })
    db.commit()
    return ChannelMessageOut.model_validate(row)


@public_router.get("")
def verify_instagram_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if (
        hub_mode == "subscribe"
        and settings.meta_webhook_verify_token
        and hmac.compare_digest(hub_verify_token or "", settings.meta_webhook_verify_token)
    ):
        return PlainTextResponse(hub_challenge or "")
    raise HTTPException(status_code=403, detail="Instagram webhook verification failed")


@public_router.post("")
async def receive_instagram_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    if not settings.meta_app_secret:
        raise HTTPException(status_code=503, detail="Instagram App Secret is not configured")
    signature = request.headers.get("X-Hub-Signature-256", "")
    expected = "sha256=" + hmac.new(settings.meta_app_secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=403, detail="Invalid Instagram webhook signature")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook JSON") from exc

    received = 0
    for entry in payload.get("entry", []):
        recipient_id = str(entry.get("id") or entry.get("recipient") or "")
        for messaging in entry.get("messaging", []):
            sender_id = str(messaging.get("sender", {}).get("id") or "")
            recipient = str(messaging.get("recipient", {}).get("id") or "")
            if not sender_id:
                continue
            account_id = recipient_id or recipient
            connection = (
                db.query(InstagramConnection)
                .filter(
                    InstagramConnection.status == "connected",
                    (InstagramConnection.instagram_account_id == account_id)
                    | (InstagramConnection.page_id == account_id),
                )
                .first()
            )
            if not connection:
                continue
            if sender_id == connection.instagram_account_id or sender_id == connection.page_id:
                continue

            identity = (
                db.query(CrmChannelIdentity)
                .filter(
                    CrmChannelIdentity.seller_id == connection.seller_id,
                    CrmChannelIdentity.provider == "instagram",
                    CrmChannelIdentity.external_user_id == sender_id,
                )
                .first()
            )
            if identity:
                customer = db.get(CrmCustomer, identity.customer_id)
            else:
                customer = CrmCustomer(
                    seller_id=connection.seller_id,
                    name="",
                    channel="instagram",
                    lead_status="new",
                )
                db.add(customer)
                db.flush()
                identity = CrmChannelIdentity(
                    seller_id=connection.seller_id,
                    customer_id=customer.id,
                    provider="instagram",
                    external_user_id=sender_id,
                )
                db.add(identity)

            thread_id = sender_id
            conversation = (
                db.query(ChannelConversation)
                .filter(
                    ChannelConversation.seller_id == connection.seller_id,
                    ChannelConversation.provider == "instagram",
                    ChannelConversation.external_thread_id == thread_id,
                )
                .first()
            )
            if not conversation:
                conversation = ChannelConversation(
                    seller_id=connection.seller_id,
                    customer_id=customer.id,
                    provider="instagram",
                    external_thread_id=thread_id,
                    participant_external_id=sender_id,
                    status="open",
                )
                db.add(conversation)
                db.flush()

            message_id = str(messaging.get("message", {}).get("mid") or "")
            if not message_id:
                continue
            existing = db.query(ChannelMessage).filter(ChannelMessage.provider_message_id == message_id).first()
            if existing:
                continue
            message_data = messaging.get("message", {})
            attachments = message_data.get("attachments") or []
            timestamp_ms = messaging.get("timestamp")
            provider_timestamp = None
            if isinstance(timestamp_ms, int):
                provider_timestamp = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
            row = ChannelMessage(
                conversation_id=conversation.id,
                provider_message_id=message_id,
                direction="inbound",
                sender_external_id=sender_id,
                recipient_external_id=recipient,
                body=str(message_data.get("text") or ""),
                media=attachments,
                status="received",
                raw_event=messaging,
                provider_timestamp=provider_timestamp,
            )
            db.add(row)
            conversation.customer_id = customer.id
            conversation.last_message_at = provider_timestamp or utcnow()
            conversation.unread_count += 1
            received += 1
    db.commit()
    return {"received": received}
