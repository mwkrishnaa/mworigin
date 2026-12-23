import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, time as datetime_time, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.v1.collaboration import _require_brand_permission, _resolve_brand_account
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import CurrentAdmin, CurrentUser
from app.core.errors import Conflict, Forbidden, NotFound, ValidationError
from app.core.utils import new_id, utcnow
from app.models import (
    AdBudgetEntry,
    AdCampaign,
    AdConversion,
    AdCreative,
    AdEvent,
    AdPlacement,
    BrandAccount,
    Category,
    Product,
    Seller,
)
from app.services import audit

router = APIRouter(tags=["advertising"])

SUPPORTED_PLACEMENTS = {
    "marketplace_home",
    "discover_products",
    "discover_sellers",
}


class AdCampaignIn(BaseModel):
    brand_account_id: str | None = Field(default=None, max_length=36)
    product_id: str | None = Field(default=None, max_length=36)
    title: str = Field(min_length=3, max_length=160)
    objective: Literal["awareness", "clicks", "enquiries"] = "enquiries"
    placements: list[str] = Field(min_length=1, max_length=3)
    target_city: str = Field(default="", max_length=100)
    target_category: str = Field(default="", max_length=120)
    billing_model: Literal["cpc", "cpm"] = "cpc"
    bid_paise: int = Field(gt=0, le=100_000_000)
    daily_budget_paise: int = Field(gt=0, le=1_000_000_000)
    budget_paise: int = Field(gt=0, le=10_000_000_000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class AdCreativeIn(BaseModel):
    headline: str = Field(min_length=3, max_length=120)
    body: str = Field(default="", max_length=500)
    cta_label: Literal["View", "Get quote", "Contact supplier"] = "View"


class AdReviewIn(BaseModel):
    action: Literal["approve", "reject"]
    note: str = Field(default="", max_length=1000)


class AdFundingIn(BaseModel):
    amount_paise: int = Field(gt=0, le=10_000_000_000)
    payment_reference: str = Field(min_length=4, max_length=160)

    @field_validator("payment_reference")
    @classmethod
    def valid_payment_reference(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 4:
            raise ValueError("Payment reference must contain at least four non-space characters")
        return value


class AdEventIn(BaseModel):
    token: str = Field(min_length=20, max_length=2000)
    event_type: Literal["impression", "viewable_impression", "click"]


class PlacementUpdateIn(BaseModel):
    enabled: bool
    max_ads: int = Field(ge=1, le=10)
    organic_gap: int = Field(ge=4, le=100)


def _placement_keys(db: Session, requested: list[str]) -> list[str]:
    unique = list(dict.fromkeys(requested))
    if any(key not in SUPPORTED_PLACEMENTS for key in unique):
        raise ValidationError("One or more ad placements are not supported")
    enabled = {
        row.key
        for row in db.query(AdPlacement).filter(
            AdPlacement.key.in_(unique), AdPlacement.enabled.is_(True)
        )
    }
    if set(unique) != enabled:
        raise ValidationError("One or more selected ad placements are disabled")
    return unique


def _seller_for_user(db: Session, user: CurrentUser) -> Seller:
    if user.role != "seller":
        raise Forbidden("Seller access is required")
    seller = db.query(Seller).filter(Seller.user_id == user.id).first()
    if not seller or seller.status != "active":
        raise Forbidden("An active seller profile is required")
    return seller


def _resolve_owner(
    db: Session, user: CurrentUser, brand_account_id: str | None
) -> tuple[Seller | None, BrandAccount | None, Seller]:
    if brand_account_id:
        account = _resolve_brand_account(db, user, brand_account_id)
        _require_brand_permission(db, user.id, account.id)
        seller = db.get(Seller, account.seller_id) if account.seller_id else None
        if not seller or seller.status != "active":
            raise ValidationError(
                "Marketplace advertising requires a Brand linked to an active MinuteWay seller"
            )
        return None, account, seller
    seller = _seller_for_user(db, user)
    return seller, None, seller


def _campaign_for_owner(
    db: Session,
    user: CurrentUser,
    campaign_id: str,
    brand_account_id: str | None,
) -> tuple[AdCampaign, Seller | None, BrandAccount | None]:
    if brand_account_id:
        account = _resolve_brand_account(db, user, brand_account_id)
        _require_brand_permission(db, user.id, account.id)
        campaign = db.query(AdCampaign).filter(
            AdCampaign.id == campaign_id,
            AdCampaign.brand_account_id == account.id,
        ).first()
        if not campaign:
            raise NotFound("Advertising campaign not found")
        return campaign, None, account
    seller = _seller_for_user(db, user)
    campaign = db.query(AdCampaign).filter(
        AdCampaign.id == campaign_id,
        AdCampaign.seller_id == seller.id,
    ).first()
    if not campaign:
        raise NotFound("Advertising campaign not found")
    return campaign, seller, None


def _campaign_seller(db: Session, campaign: AdCampaign) -> Seller | None:
    if campaign.seller_id:
        return db.get(Seller, campaign.seller_id)
    account = db.get(BrandAccount, campaign.brand_account_id)
    return db.get(Seller, account.seller_id) if account and account.seller_id else None


def _campaign_view(db: Session, campaign: AdCampaign) -> dict:
    seller = _campaign_seller(db, campaign)
    product = db.get(Product, campaign.product_id) if campaign.product_id else None
    creatives = db.query(AdCreative).filter(
        AdCreative.campaign_id == campaign.id
    ).order_by(AdCreative.created_at.desc()).all()
    return {
        "id": campaign.id,
        "seller_id": campaign.seller_id,
        "brand_account_id": campaign.brand_account_id,
        "advertiser_name": seller.business_name if seller else "",
        "product_id": campaign.product_id,
        "product_name": product.name if product else "",
        "title": campaign.title,
        "objective": campaign.objective,
        "placements": campaign.placements or [],
        "target_city": campaign.target_city,
        "target_category": campaign.target_category,
        "billing_model": campaign.billing_model,
        "bid_paise": campaign.bid_paise,
        "daily_budget_paise": campaign.daily_budget_paise,
        "budget_paise": campaign.budget_paise,
        "funded_paise": campaign.funded_paise,
        "spent_paise": campaign.spent_paise,
        "starts_at": campaign.starts_at,
        "ends_at": campaign.ends_at,
        "status": campaign.status,
        "review_note": campaign.review_note,
        "reviewed_at": campaign.reviewed_at,
        "created_at": campaign.created_at,
        "creatives": [
            {
                "id": creative.id,
                "format": creative.format,
                "headline": creative.headline,
                "body": creative.body,
                "cta_label": creative.cta_label,
                "status": creative.status,
                "review_note": creative.review_note,
            }
            for creative in creatives
        ],
    }


def _sign_payload(payload: dict) -> str:
    encoded = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    ).rstrip(b"=")
    signature = hmac.new(
        settings.secret_key.encode(), encoded, hashlib.sha256
    ).digest()
    return (
        encoded.decode()
        + "."
        + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    )


def _decode_token(token: str) -> dict:
    try:
        encoded_text, signature_text = token.split(".", 1)
        encoded = encoded_text.encode()
        expected = hmac.new(
            settings.secret_key.encode(), encoded, hashlib.sha256
        ).digest()
        signature = base64.urlsafe_b64decode(
            signature_text + "=" * (-len(signature_text) % 4)
        )
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid signature")
        payload = json.loads(
            base64.urlsafe_b64decode(encoded_text + "=" * (-len(encoded_text) % 4))
        )
        if not isinstance(payload, dict) or int(payload.get("expires", 0)) < int(time.time()):
            raise ValueError("Expired token")
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise ValidationError("Ad event token is invalid or expired") from exc


def _destination(db: Session, campaign: AdCampaign) -> str | None:
    if campaign.product_id:
        product = db.get(Product, campaign.product_id)
        if not product or product.status != "active":
            return None
        return f"/products/{product.id}"
    seller = _campaign_seller(db, campaign)
    if not seller or seller.status != "active":
        return None
    return f"/sellers/{seller.slug}"


def _record_event(
    db: Session,
    token: str,
    event_type: str,
    request: Request,
) -> tuple[AdEvent, str | None, bool]:
    payload = _decode_token(token)
    campaign_id = payload.get("campaign_id")
    creative_id = payload.get("creative_id")
    placement_key = payload.get("placement_key")
    nonce = payload.get("nonce")
    if not all(isinstance(value, str) and value for value in (campaign_id, creative_id, placement_key, nonce)):
        raise ValidationError("Ad event token is invalid")
    event_key = hashlib.sha256(f"{nonce}:{event_type}".encode()).hexdigest()
    existing = db.query(AdEvent).filter(AdEvent.event_key == event_key).first()
    campaign = db.query(AdCampaign).filter(
        AdCampaign.id == campaign_id
    ).with_for_update().first()
    creative = db.query(AdCreative).filter(
        AdCreative.id == creative_id,
        AdCreative.campaign_id == campaign_id,
        AdCreative.status == "approved",
    ).first()
    placement = db.query(AdPlacement).filter(
        AdPlacement.key == placement_key,
        AdPlacement.enabled.is_(True),
    ).first()
    if not campaign or not creative or not placement or placement_key not in (campaign.placements or []):
        raise NotFound("Ad placement is no longer available")
    if existing:
        return existing, _destination(db, campaign), True
    now = utcnow()
    if (
        campaign.status != "active"
        or (campaign.starts_at and campaign.starts_at > now)
        or (campaign.ends_at and campaign.ends_at < now)
    ):
        raise NotFound("Ad campaign is no longer active")

    cost_paise = 0
    if campaign.billing_model == "cpc" and event_type == "click":
        cost_paise = campaign.bid_paise
    elif campaign.billing_model == "cpm" and event_type == "viewable_impression":
        previous = db.query(func.count(AdEvent.id)).filter(
            AdEvent.campaign_id == campaign.id,
            AdEvent.event_type == "viewable_impression",
        ).scalar() or 0
        cost_paise = (
            ((previous + 1) * campaign.bid_paise) // 1000
            - (previous * campaign.bid_paise) // 1000
        )

    destination = _destination(db, campaign)
    if event_type == "click" and not destination:
        raise NotFound("Ad destination is no longer available")

    event = AdEvent(
        id=new_id(),
        campaign_id=campaign.id,
        creative_id=creative.id,
        placement_key=placement.key,
        event_type=event_type,
        event_key=event_key,
        visitor_hash="",
        created_at=now,
    )
    db.add(event)
    if cost_paise:
        day_start = datetime.combine(now.date(), datetime_time.min, tzinfo=timezone.utc)
        daily_spend = db.query(func.coalesce(func.sum(AdBudgetEntry.amount_paise), 0)).filter(
            AdBudgetEntry.campaign_id == campaign.id,
            AdBudgetEntry.entry_type == "spend",
            AdBudgetEntry.created_at >= day_start,
        ).scalar() or 0
        if (
            campaign.spent_paise + cost_paise <= campaign.budget_paise
            and campaign.spent_paise + cost_paise <= campaign.funded_paise
            and daily_spend + cost_paise <= campaign.daily_budget_paise
        ):
            campaign.spent_paise += cost_paise
            db.add(AdBudgetEntry(
                id=new_id(),
                campaign_id=campaign.id,
                entry_type="spend",
                amount_paise=cost_paise,
                payment_source="ad_delivery",
                created_at=now,
            ))
        else:
            campaign.status = "paused"
            campaign.review_note = "Paused automatically: campaign budget limit reached."
    db.commit()
    db.refresh(event)
    return event, destination, False


@router.get("/ads/placements")
def list_ad_placements(db: Session = Depends(get_db)):
    rows = db.query(AdPlacement).filter(AdPlacement.enabled.is_(True)).order_by(
        AdPlacement.key
    ).all()
    return [
        {
            "key": row.key,
            "label": row.label,
            "max_ads": row.max_ads,
            "organic_gap": row.organic_gap,
            "allowed_formats": row.allowed_formats or [],
        }
        for row in rows
    ]


@router.post("/ads/campaigns", status_code=201)
def create_ad_campaign(
    payload: AdCampaignIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    seller_owner, brand, seller = _resolve_owner(db, user, payload.brand_account_id)
    if seller.verification_status != "verified":
        raise Forbidden("Verified seller status is required to advertise")
    if brand and brand.verification_status != "verified":
        raise Forbidden("Verified Brand status is required to advertise")
    placements = _placement_keys(db, payload.placements)
    if payload.daily_budget_paise > payload.budget_paise:
        raise ValidationError("Daily budget cannot exceed the campaign budget")
    if payload.starts_at and payload.ends_at and payload.ends_at <= payload.starts_at:
        raise ValidationError("Campaign end must be after its start")
    if payload.ends_at and payload.ends_at <= utcnow():
        raise ValidationError("Campaign end must be in the future")
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not product or product.seller_id != seller.id or product.status != "active":
            raise NotFound("Active product not found for this advertiser")
    campaign = AdCampaign(
        id=new_id(),
        seller_id=seller_owner.id if seller_owner else None,
        brand_account_id=brand.id if brand else None,
        product_id=payload.product_id,
        title=payload.title.strip(),
        objective=payload.objective,
        placements=placements,
        target_city=payload.target_city.strip(),
        target_category=payload.target_category.strip(),
        billing_model=payload.billing_model,
        bid_paise=payload.bid_paise,
        daily_budget_paise=payload.daily_budget_paise,
        budget_paise=payload.budget_paise,
        currency="INR",
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        status="draft",
    )
    db.add(campaign)
    audit.record(db, user, "ad_campaign.created", "ad_campaign", campaign.id, {
        "placements": placements,
        "budget_paise": campaign.budget_paise,
        "billing_model": campaign.billing_model,
    })
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.get("/ads/campaigns")
def list_ad_campaigns(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    if brand_account_id:
        account = _resolve_brand_account(db, user, brand_account_id)
        _require_brand_permission(
            db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
        )
        rows = db.query(AdCampaign).filter(
            AdCampaign.brand_account_id == account.id
        ).order_by(AdCampaign.created_at.desc()).all()
    else:
        seller = _seller_for_user(db, user)
        rows = db.query(AdCampaign).filter(
            AdCampaign.seller_id == seller.id
        ).order_by(AdCampaign.created_at.desc()).all()
    return [_campaign_view(db, row) for row in rows]


@router.post("/ads/campaigns/{campaign_id}/creatives", status_code=201)
def create_ad_creative(
    campaign_id: str,
    payload: AdCreativeIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    campaign, _seller, _brand = _campaign_for_owner(db, user, campaign_id, brand_account_id)
    if campaign.status not in ("draft", "rejected", "paused"):
        raise ValidationError("Pause or return the campaign to draft before editing creatives")
    seller = _campaign_seller(db, campaign)
    if not seller or seller.status != "active":
        raise ValidationError("Campaign seller is not active")
    creative = AdCreative(
        id=new_id(),
        campaign_id=campaign.id,
        format="product" if campaign.product_id else "seller",
        headline=payload.headline.strip(),
        body=payload.body.strip(),
        cta_label=payload.cta_label,
        status="pending_review",
    )
    db.add(creative)
    campaign.status = "draft"
    audit.record(db, user, "ad_creative.created", "ad_creative", creative.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)["creatives"][0]


@router.post("/ads/campaigns/{campaign_id}/submit")
def submit_ad_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    campaign, _seller, _brand = _campaign_for_owner(db, user, campaign_id, brand_account_id)
    creatives = db.query(AdCreative).filter(
        AdCreative.campaign_id == campaign.id
    ).all()
    if campaign.status not in ("draft", "rejected") or not creatives:
        raise ValidationError("A draft campaign with at least one creative is required")
    campaign.status = "pending_review"
    campaign.review_note = ""
    for creative in creatives:
        creative.status = "pending_review"
        creative.review_note = ""
    audit.record(db, user, "ad_campaign.submitted", "ad_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.post("/ads/campaigns/{campaign_id}/activate")
def activate_ad_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    campaign, _seller, _brand = _campaign_for_owner(db, user, campaign_id, brand_account_id)
    approved_creative = db.query(AdCreative.id).filter(
        AdCreative.campaign_id == campaign.id,
        AdCreative.status == "approved",
    ).first()
    if campaign.status not in ("approved", "paused") or not approved_creative:
        raise ValidationError("Only an approved campaign with an approved creative can activate")
    if campaign.funded_paise <= campaign.spent_paise:
        raise ValidationError("Campaign must be funded before it can activate")
    campaign.status = "active"
    campaign.review_note = ""
    audit.record(db, user, "ad_campaign.activated", "ad_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.post("/ads/campaigns/{campaign_id}/pause")
def pause_ad_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    campaign, _seller, _brand = _campaign_for_owner(db, user, campaign_id, brand_account_id)
    if campaign.status not in ("active", "approved"):
        raise ValidationError("Only an approved or active campaign can be paused")
    campaign.status = "paused"
    audit.record(db, user, "ad_campaign.paused", "ad_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.post("/ads/campaigns/{campaign_id}/end")
def end_ad_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    campaign, _seller, _brand = _campaign_for_owner(db, user, campaign_id, brand_account_id)
    if campaign.status not in ("approved", "active", "paused"):
        raise ValidationError("Only reviewed campaigns can be ended")
    campaign.status = "ended"
    audit.record(db, user, "ad_campaign.ended", "ad_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.get("/public/ads")
def serve_ads(
    placement: str = Query(pattern="^(marketplace_home|discover_products|discover_sellers)$"),
    city: str = Query(default="", max_length=100),
    category: str = Query(default="", max_length=120),
    limit: int = Query(default=3, ge=1, le=10),
    db: Session = Depends(get_db),
):
    placement_row = db.get(AdPlacement, placement)
    if not placement_row or not placement_row.enabled:
        return []
    now = utcnow()
    campaigns = db.query(AdCampaign).filter(
        AdCampaign.status == "active",
        AdCampaign.starts_at.is_(None) | (AdCampaign.starts_at <= now),
        AdCampaign.ends_at.is_(None) | (AdCampaign.ends_at >= now),
        AdCampaign.funded_paise > AdCampaign.spent_paise,
        AdCampaign.budget_paise > AdCampaign.spent_paise,
    ).order_by(AdCampaign.created_at.desc()).limit(100).all()
    result = []
    day_start = datetime.combine(
        now.date(), datetime_time.min, tzinfo=timezone.utc
    )
    for campaign in campaigns:
        daily_spend = db.query(
            func.coalesce(func.sum(AdBudgetEntry.amount_paise), 0)
        ).filter(
            AdBudgetEntry.campaign_id == campaign.id,
            AdBudgetEntry.entry_type == "spend",
            AdBudgetEntry.created_at >= day_start,
        ).scalar() or 0
        if daily_spend >= campaign.daily_budget_paise:
            continue
        if placement not in (campaign.placements or []):
            continue
        if campaign.target_city and city and campaign.target_city.casefold() != city.strip().casefold():
            continue
        if campaign.target_city and not city:
            continue
        if campaign.target_category and not category:
            continue
        if campaign.product_id:
            product = db.get(Product, campaign.product_id)
            if not product or product.status != "active":
                continue
            seller = db.get(Seller, product.seller_id)
        else:
            product = None
            seller = _campaign_seller(db, campaign)
        if not seller or seller.status != "active" or seller.verification_status != "verified":
            continue
        if campaign.brand_account_id:
            brand = db.get(BrandAccount, campaign.brand_account_id)
            if not brand or brand.status != "active" or brand.verification_status != "verified":
                continue
        if category and campaign.target_category and product:
            product_category = db.get(Category, product.category_id) if product.category_id else None
            if not product_category or product_category.slug.casefold() != category.strip().casefold():
                continue
        elif campaign.target_category and not product:
            category_products = db.query(Product.id).join(
                Category, Category.id == Product.category_id
            ).filter(
                Product.seller_id == seller.id,
                Product.status == "active",
                Category.slug.ilike(campaign.target_category),
            ).first()
            if not category_products:
                continue
        creatives = db.query(AdCreative).filter(
            AdCreative.campaign_id == campaign.id,
            AdCreative.status == "approved",
        ).order_by(AdCreative.created_at.asc()).all()
        for creative in creatives:
            if len(result) >= min(limit, placement_row.max_ads):
                break
            destination = _destination(db, campaign)
            if not destination:
                continue
            token = _sign_payload({
                "campaign_id": campaign.id,
                "creative_id": creative.id,
                "placement_key": placement,
                "nonce": secrets.token_urlsafe(18),
                "expires": int(time.time()) + 3600,
            })
            result.append({
                "campaign_id": campaign.id,
                "creative_id": creative.id,
                "placement": placement,
                "label": "Sponsored",
                "format": creative.format,
                "headline": creative.headline,
                "body": creative.body,
                "cta_label": creative.cta_label,
                "business_name": seller.business_name,
                "business_slug": seller.slug,
                "product_id": product.id if product else None,
                "product_name": product.name if product else "",
                "destination_path": destination,
                "event_token": token,
            })
        if len(result) >= min(limit, placement_row.max_ads):
            break
    return result


@router.post("/public/ads/events")
def record_ad_impression(
    payload: AdEventIn,
    request: Request,
    db: Session = Depends(get_db),
):
    if payload.event_type == "click":
        raise ValidationError("Use the click event endpoint for click events")
    event, _destination_path, duplicate = _record_event(
        db, payload.token, payload.event_type, request
    )
    return {"event_id": event.id, "recorded": not duplicate}


@router.post("/public/ads/click")
def record_ad_click(
    payload: AdEventIn,
    request: Request,
    db: Session = Depends(get_db),
):
    if payload.event_type != "click":
        raise ValidationError("Click event type is required")
    event, destination_path, duplicate = _record_event(
        db, payload.token, "click", request
    )
    if not destination_path:
        raise NotFound("Ad destination is no longer available")
    separator = "&" if "?" in destination_path else "?"
    return {
        "event_id": event.id,
        "recorded": not duplicate,
        "destination_path": f"{destination_path}{separator}mw_ad_click_id={event.id}",
    }


@router.get("/ads/analytics")
def advertiser_ad_analytics(
    user: CurrentUser,
    db: Session = Depends(get_db),
    campaign_id: str | None = Query(default=None, max_length=36),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    if brand_account_id:
        account = _resolve_brand_account(db, user, brand_account_id)
        _require_brand_permission(
            db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
        )
        owner_filter = AdCampaign.brand_account_id == account.id
    else:
        seller = _seller_for_user(db, user)
        owner_filter = AdCampaign.seller_id == seller.id
    campaigns_query = db.query(AdCampaign).filter(owner_filter)
    if campaign_id:
        campaigns_query = campaigns_query.filter(AdCampaign.id == campaign_id)
    campaigns = campaigns_query.all()
    if campaign_id and not campaigns:
        raise NotFound("Advertising campaign not found")
    ids = [campaign.id for campaign in campaigns]
    metrics = {kind: 0 for kind in ("impressions", "viewable_impressions", "clicks")}
    if ids:
        for kind, count in db.query(AdEvent.event_type, func.count(AdEvent.id)).filter(
            AdEvent.campaign_id.in_(ids)
        ).group_by(AdEvent.event_type):
            if kind == "impression":
                metrics["impressions"] = count
            elif kind == "viewable_impression":
                metrics["viewable_impressions"] = count
            elif kind == "click":
                metrics["clicks"] = count
    spend_paise = sum(campaign.spent_paise for campaign in campaigns)
    conversions = {
        kind: 0 for kind in (
            "enquiries",
            "referrals",
            "orders",
            "verified_orders",
            "supplier_reported_orders",
            "platform_recorded_orders",
            "unverified_orders",
        )
    }
    if ids:
        for kind, count, evidence in db.query(
            AdConversion.conversion_type,
            func.count(AdConversion.id),
            AdConversion.evidence_status,
        ).filter(AdConversion.campaign_id.in_(ids)).group_by(
            AdConversion.conversion_type, AdConversion.evidence_status
        ):
            key = {"enquiry": "enquiries", "referral": "referrals", "order": "orders"}.get(kind)
            if key:
                conversions[key] += count
                if kind == "order":
                    if evidence == "provider_verified":
                        conversions["verified_orders"] += count
                    elif evidence == "supplier_reported":
                        conversions["supplier_reported_orders"] += count
                    elif evidence == "platform_order_created":
                        conversions["platform_recorded_orders"] += count
                    else:
                        conversions["unverified_orders"] += count
    impressions = metrics["impressions"]
    return {
        **metrics,
        **conversions,
        "ctr_percent": round(metrics["clicks"] * 100 / impressions, 2) if impressions else 0,
        "spend_paise": spend_paise,
        "cpc_paise": round(spend_paise / metrics["clicks"]) if metrics["clicks"] else None,
        "cpm_paise": round(spend_paise * 1000 / metrics["viewable_impressions"])
        if metrics["viewable_impressions"] else None,
        "roas": None,
        "roas_status": "unavailable_until_verified_revenue_attribution",
    }


@router.get("/admin/ads/campaigns")
def admin_list_ad_campaigns(
    _admin: CurrentAdmin,
    db: Session = Depends(get_db),
    status: str | None = Query(default=None, max_length=30),
):
    query = db.query(AdCampaign)
    if status:
        query = query.filter(AdCampaign.status == status)
    return [_campaign_view(db, row) for row in query.order_by(AdCampaign.created_at.desc()).all()]


@router.post("/admin/ads/campaigns/{campaign_id}/review")
def admin_review_ad_campaign(
    campaign_id: str,
    payload: AdReviewIn,
    admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    campaign = db.get(AdCampaign, campaign_id)
    if not campaign:
        raise NotFound("Advertising campaign not found")
    if campaign.status != "pending_review":
        raise ValidationError("Only pending campaigns can be reviewed")
    if payload.action == "reject" and not payload.note.strip():
        raise ValidationError("A rejection reason is required")
    campaign.status = "approved" if payload.action == "approve" else "rejected"
    campaign.review_note = payload.note.strip()
    campaign.reviewed_by = admin.id
    campaign.reviewed_at = utcnow()
    action_name = "approved" if payload.action == "approve" else "rejected"
    audit.record(db, admin, f"ad_campaign.{action_name}", "ad_campaign", campaign.id, {
        "note": payload.note.strip(),
    })
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.post("/admin/ads/creatives/{creative_id}/review")
def admin_review_ad_creative(
    creative_id: str,
    payload: AdReviewIn,
    admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    creative = db.get(AdCreative, creative_id)
    if not creative:
        raise NotFound("Ad creative not found")
    campaign = db.get(AdCampaign, creative.campaign_id)
    if not campaign or campaign.status not in ("approved", "pending_review"):
        raise ValidationError("Campaign must be pending or approved before creative review")
    if creative.status != "pending_review":
        raise ValidationError("Only pending creatives can be reviewed")
    if payload.action == "reject" and not payload.note.strip():
        raise ValidationError("A rejection reason is required")
    creative.status = "approved" if payload.action == "approve" else "rejected"
    creative.review_note = payload.note.strip()
    creative.reviewed_by = admin.id
    creative.reviewed_at = utcnow()
    action_name = "approved" if payload.action == "approve" else "rejected"
    audit.record(db, admin, f"ad_creative.{action_name}", "ad_creative", creative.id, {
        "campaign_id": campaign.id,
        "note": payload.note.strip(),
    })
    db.commit()
    db.refresh(creative)
    return {
        "id": creative.id,
        "campaign_id": creative.campaign_id,
        "status": creative.status,
        "review_note": creative.review_note,
    }


@router.post("/admin/ads/campaigns/{campaign_id}/suspend")
def admin_suspend_ad_campaign(
    campaign_id: str,
    payload: AdReviewIn,
    admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    campaign = db.get(AdCampaign, campaign_id)
    if not campaign:
        raise NotFound("Advertising campaign not found")
    if campaign.status not in ("approved", "active", "paused"):
        raise ValidationError("Only reviewed campaigns can be suspended")
    if not payload.note.strip():
        raise ValidationError("A suspension reason is required")
    campaign.status = "paused"
    campaign.review_note = payload.note.strip()
    campaign.reviewed_by = admin.id
    campaign.reviewed_at = utcnow()
    audit.record(db, admin, "ad_campaign.suspended", "ad_campaign", campaign.id, {
        "note": payload.note.strip(),
    })
    db.commit()
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.post("/admin/ads/campaigns/{campaign_id}/fund")
def admin_record_ad_funding(
    campaign_id: str,
    payload: AdFundingIn,
    admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    campaign = db.query(AdCampaign).filter(
        AdCampaign.id == campaign_id
    ).with_for_update().first()
    if not campaign:
        raise NotFound("Advertising campaign not found")
    if campaign.status not in ("approved", "active", "paused"):
        raise ValidationError("Only reviewed campaigns can be funded")
    if campaign.funded_paise + payload.amount_paise > campaign.budget_paise:
        raise ValidationError("Funding cannot exceed the approved campaign budget")
    if db.query(AdBudgetEntry.id).filter(
        AdBudgetEntry.payment_source == "manual",
        AdBudgetEntry.entry_type == "funding",
        AdBudgetEntry.payment_reference == payload.payment_reference,
    ).first():
        raise Conflict("This payment reference has already been reconciled")
    campaign.funded_paise += payload.amount_paise
    db.add(AdBudgetEntry(
        id=new_id(),
        campaign_id=campaign.id,
        entry_type="funding",
        amount_paise=payload.amount_paise,
        payment_reference=payload.payment_reference,
        payment_source="manual",
        created_by=admin.id,
    ))
    audit.record(db, admin, "ad_campaign.funding_reconciled", "ad_campaign", campaign.id, {
        "amount_paise": payload.amount_paise,
        "payment_reference": payload.payment_reference,
        "source": "manual_reconciliation",
    })
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        duplicate = db.query(AdBudgetEntry.id).filter(
            AdBudgetEntry.payment_source == "manual",
            AdBudgetEntry.entry_type == "funding",
            AdBudgetEntry.payment_reference == payload.payment_reference,
        ).first()
        if duplicate:
            raise Conflict("This payment reference has already been reconciled") from exc
        raise
    db.refresh(campaign)
    return _campaign_view(db, campaign)


@router.get("/admin/ads/placements")
def admin_list_ad_placements(
    _admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    return [
        {
            "key": row.key,
            "label": row.label,
            "enabled": row.enabled,
            "max_ads": row.max_ads,
            "organic_gap": row.organic_gap,
            "allowed_formats": row.allowed_formats or [],
        }
        for row in db.query(AdPlacement).order_by(AdPlacement.key).all()
    ]


@router.patch("/admin/ads/placements/{placement_key}")
def admin_update_ad_placement(
    placement_key: str,
    payload: PlacementUpdateIn,
    admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    placement = db.get(AdPlacement, placement_key)
    if not placement:
        raise NotFound("Ad placement not found")
    placement.enabled = payload.enabled
    placement.max_ads = payload.max_ads
    placement.organic_gap = payload.organic_gap
    audit.record(db, admin, "ad_placement.updated", "ad_placement", placement.key, {
        "enabled": placement.enabled,
        "max_ads": placement.max_ads,
        "organic_gap": placement.organic_gap,
    })
    db.commit()
    return {
        "key": placement.key,
        "label": placement.label,
        "enabled": placement.enabled,
        "max_ads": placement.max_ads,
        "organic_gap": placement.organic_gap,
    }
