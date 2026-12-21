import math
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser
from app.core.errors import Conflict, Forbidden, NotFound, ValidationError
from app.core.utils import new_id, paginate, slugify, unique_slug, utcnow
from app.models import (
    ApprovedPromotion,
    BrandAccount,
    BrandCampaign,
    BrandCreatorShortlist,
    BrandMembership,
    Collaboration,
    CollaborationDeliverable,
    CreatorPost,
    CreatorProfile,
    Notification,
    Product,
    Seller,
    SellerWebsite,
    User,
)
from app.schemas.models import (
    BrandAccountCreateIn,
    BrandAccountOut,
    BrandCampaignIn,
    BrandMembershipInviteIn,
    BrandMembershipOut,
    BrandMembershipUpdateIn,
    CollaborationAgreementIn,
    CollaborationApplyIn,
    CollaborationRespondIn,
    CreatorProfileIn,
    DeliverableIn,
    DeliverableReviewIn,
    Page,
    PromotionAttachIn,
    SponsoredCampaignOut,
)
from app.services import audit
from app.services.notifications import notify

router = APIRouter(tags=["brand collaboration"])


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _creator_profile(db: Session, user: User) -> CreatorProfile:
    if user.role in ("admin", "developer"):
        raise Forbidden("Creator collaboration access is not available to this account")
    if user.account_type == "brand" and user.role != "seller":
        raise Forbidden("Brand accounts cannot access Creator collaboration")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).first()
    if not profile:
        raise NotFound("Create a creator profile first")
    return profile


def _require_brand_workspace(user: User) -> None:
    if user.role != "seller" and user.account_type != "brand":
        raise Forbidden("This action requires a Brand account")


def _brand_account_data(db: Session, account: BrandAccount, user_id: str) -> dict:
    membership = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == account.id,
        BrandMembership.user_id == user_id,
        BrandMembership.status == "active",
    ).first()
    return BrandAccountOut(
        id=account.id,
        name=account.name,
        slug=account.slug,
        business_type=account.business_type,
        description=account.description,
        website_url=account.website_url,
        city=account.city,
        state=account.state,
        country=account.country,
        phone=account.phone,
        category=account.category,
        logo_path=account.logo_path,
        onboarding_completed=account.onboarding_completed,
        seller_id=account.seller_id,
        verification_status=account.verification_status,
        verification_note=account.verification_note,
        membership_role=membership.role if membership else "",
    ).model_dump()


def _ensure_seller_brand(db: Session, seller: Seller, user: User) -> BrandAccount:
    account = db.query(BrandAccount).filter(BrandAccount.seller_id == seller.id).first()
    if not account:
        account = BrandAccount(
            id=new_id(),
            owner_user_id=user.id,
            seller_id=seller.id,
            name=seller.business_name,
            slug=unique_slug(db, BrandAccount, seller.slug, max_tries=50),
            business_type="seller_linked",
            description=seller.description,
            website_url=seller.website_url if seller.website_url.startswith("https://") else "",
            city=seller.city,
            verification_status=seller.verification_status,
            status="active",
        )
        db.add(account)
        db.flush()
    account.verification_status = seller.verification_status
    membership = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == account.id,
        BrandMembership.user_id == user.id,
    ).first()
    if not membership:
        db.add(BrandMembership(
            id=new_id(), brand_account_id=account.id, user_id=user.id,
            role="owner", status="active",
        ))
    db.flush()
    return account


def _resolve_brand_account(
    db: Session, user: User, brand_account_id: str | None = None
) -> BrandAccount:
    if user.account_type == "creator" and user.role != "seller":
        raise Forbidden("Creator accounts cannot access the Brand workspace")
    if brand_account_id:
        membership = db.query(BrandMembership).filter(
            BrandMembership.brand_account_id == brand_account_id,
            BrandMembership.user_id == user.id,
            BrandMembership.status == "active",
        ).first()
        account = db.get(BrandAccount, brand_account_id) if membership else None
        if not account or account.status != "active":
            raise NotFound("Brand account not found")
        return account
    seller = db.query(Seller).filter(Seller.user_id == user.id).first()
    if seller:
        return _ensure_seller_brand(db, seller, user)
    accounts = (
        db.query(BrandAccount)
        .join(BrandMembership, BrandMembership.brand_account_id == BrandAccount.id)
        .filter(
            BrandMembership.user_id == user.id,
            BrandMembership.status == "active",
            BrandAccount.status == "active",
        ).all()
    )
    if len(accounts) == 1:
        return accounts[0]
    if not accounts:
        raise NotFound("Create or join a Brand account first")
    raise ValidationError("Select a Brand account")


def _require_brand_permission(
    db: Session, user_id: str, brand_account_id: str, roles: tuple[str, ...] = ("owner", "admin", "campaign_manager")
) -> BrandAccount:
    membership = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == brand_account_id,
        BrandMembership.user_id == user_id,
        BrandMembership.status == "active",
        BrandMembership.role.in_(roles),
    ).first()
    account = db.get(BrandAccount, brand_account_id) if membership else None
    if not account or account.status != "active":
        raise NotFound("Brand account not found")
    return account


def _owned_campaign(db: Session, brand_account_id: str, campaign_id: str) -> BrandCampaign:
    campaign = db.get(BrandCampaign, campaign_id)
    if not campaign or campaign.brand_account_id != brand_account_id:
        raise NotFound("Campaign not found")
    return campaign


def _brand_collaboration(db: Session, brand_account_id: str, collaboration_id: str) -> Collaboration:
    row = (
        db.query(Collaboration)
        .join(BrandCampaign, Collaboration.campaign_id == BrandCampaign.id)
        .filter(Collaboration.id == collaboration_id, BrandCampaign.brand_account_id == brand_account_id)
        .first()
    )
    if not row:
        raise NotFound("Collaboration not found")
    return row


def _notify_brand(db: Session, account: BrandAccount, event_type: str, title: str, body: str, link: str) -> None:
    members = db.query(BrandMembership.user_id).filter(
        BrandMembership.brand_account_id == account.id,
        BrandMembership.status == "active",
    ).all()
    for (user_id,) in members:
        notify(db, user_id, event_type, title, body, link)


def _campaign_data(db: Session, campaign: BrandCampaign) -> dict:
    seller = db.get(Seller, campaign.seller_id) if campaign.seller_id else None
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign.brand_account_id else None
    product = db.get(Product, campaign.product_id) if campaign.product_id else None
    return {
        **{key: getattr(campaign, key) for key in (
            "id", "brand_account_id", "seller_id", "website_id", "product_id", "title", "brief",
            "objective", "placements", "target_city", "target_category", "target_interests",
            "creator_required", "budget_paise", "creator_budget_paise", "affiliate_budget_paise",
            "currency", "starts_at",
            "ends_at", "status", "review_note", "reviewed_at", "created_at",
            "target_state", "target_country", "target_languages", "target_age_groups", "deliverables",
        )},
        "business_name": seller.business_name if seller else (brand.name if brand else ""),
        "business_slug": seller.slug if seller else (brand.slug if brand else ""),
        "product_name": product.name if product else "",
        "application_count": db.query(Collaboration).filter(
            Collaboration.campaign_id == campaign.id
        ).count(),
    }


def _collaboration_data(db: Session, row: Collaboration) -> dict:
    campaign = db.get(BrandCampaign, row.campaign_id)
    creator = db.get(CreatorProfile, row.creator_id)
    seller = db.get(Seller, campaign.seller_id) if campaign and campaign.seller_id else None
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign and campaign.brand_account_id else None
    creator_user = db.get(User, creator.user_id) if creator else None
    deliverables = db.query(CollaborationDeliverable).filter(
        CollaborationDeliverable.collaboration_id == row.id
    ).order_by(CollaborationDeliverable.created_at.desc()).all()
    return {
        **{key: getattr(row, key) for key in (
            "id", "campaign_id", "creator_id", "request_type", "status", "message",
            "proposed_amount_paise", "agreed_amount_paise", "payment_status",
            "payment_reference", "payment_note", "due_at", "created_at",
        )},
        "campaign_title": campaign.title if campaign else "",
        "business_name": seller.business_name if seller else (brand.name if brand else ""),
        "creator_name": creator.display_name if creator else "",
        "creator_user_id": creator_user.id if creator_user else "",
        "deliverables": [
            {
                "id": item.id,
                "revision_of_id": item.revision_of_id,
                "platform": item.platform,
                "content_url": item.content_url,
                "evidence_note": item.evidence_note,
                "status": item.status,
                "review_note": item.review_note,
                "created_at": item.created_at,
            }
            for item in deliverables
        ],
    }


def _promotion_data(db: Session, promotion: ApprovedPromotion) -> dict:
    deliverable = db.get(CollaborationDeliverable, promotion.deliverable_id)
    collaboration = db.get(Collaboration, deliverable.collaboration_id) if deliverable else None
    creator = db.get(CreatorProfile, collaboration.creator_id) if collaboration else None
    return {
        "id": promotion.id,
        "brand_account_id": promotion.brand_account_id,
        "seller_id": promotion.seller_id,
        "product_id": promotion.product_id,
        "deliverable_id": promotion.deliverable_id,
        "creator_name": creator.display_name if creator else "",
        "platform": deliverable.platform if deliverable else "",
        "content_url": deliverable.content_url if deliverable else "",
        "status": promotion.status,
    }


@router.get("/creator/profile")
def get_creator_profile(user: CurrentUser, db: Session = Depends(get_db)):
    if user.account_type == "brand" and user.role != "seller":
        raise Forbidden("Brand accounts cannot access Creator profiles")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).first()
    if not profile:
        return None
    return {
        "id": profile.id,
        "display_name": profile.display_name,
        "username": profile.username,
        "bio": profile.bio,
        "category": profile.category,
        "location": profile.location,
        "state": profile.state,
        "country": profile.country,
        "phone": profile.phone,
        "languages": profile.languages or [],
        "interests": profile.interests or [],
        "profile_image_path": profile.profile_image_path,
        "website_url": profile.website_url,
        "availability": profile.availability,
        "onboarding_completed": profile.onboarding_completed,
        "portfolio_url": profile.portfolio_url,
        "platforms": profile.platforms or [],
        "audience_data": profile.audience_data or {},
        "audience_source": profile.audience_source,
        "is_discoverable": profile.is_discoverable,
    }


@router.put("/creator/profile")
def save_creator_profile(
    payload: CreatorProfileIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    if user.role in ("admin", "developer"):
        raise Forbidden("Creator profiles require a customer, seller or creator account")
    if user.account_type == "brand" and user.role != "seller":
        raise Forbidden("Brand accounts cannot create a Creator profile")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).first()
    if not profile:
        profile = CreatorProfile(id=new_id(), user_id=user.id)
        db.add(profile)
    if payload.username is not None:
        username = payload.username.strip().lower()
    elif profile.username:
        username = profile.username
    else:
        username = unique_slug(
            db, CreatorProfile, slugify(payload.display_name)[:24], column_name="username"
        )
    existing_username = db.query(CreatorProfile).filter(
        CreatorProfile.username == username,
        CreatorProfile.id != profile.id,
    ).first()
    if existing_username:
        raise Conflict("This creator username is already taken")
    platforms = [item.model_dump() for item in payload.platforms]
    profile.display_name = payload.display_name.strip()
    profile.username = username
    profile.bio = payload.bio.strip()
    profile.category = payload.category.strip()
    profile.location = payload.location.strip()
    profile.state = payload.state.strip()
    profile.country = payload.country.strip() or "India"
    profile.phone = payload.phone.strip()
    profile.languages = [item.strip() for item in payload.languages if item.strip()]
    profile.interests = [item.strip() for item in payload.interests if item.strip()]
    profile.profile_image_path = payload.profile_image_path.strip()
    profile.website_url = payload.website_url.strip()
    profile.availability = payload.availability
    profile.onboarding_completed = payload.onboarding_completed
    profile.portfolio_url = payload.portfolio_url
    profile.platforms = platforms
    profile.audience_data = {
        item["platform"]: {"followers": item["followers"], "source": "self_reported"}
        for item in platforms if item.get("followers") is not None
    }
    profile.audience_source = "self_reported"
    profile.is_discoverable = payload.is_discoverable
    profile.status = "active"
    if user.role != "seller":
        user.account_type = "creator"
    audit.record(db, user, "creator.profile_saved", "creator_profile", profile.id)
    db.commit()
    db.refresh(profile)
    return get_creator_profile(user, db)


@router.get("/brand/accounts")
def list_brand_accounts(user: CurrentUser, db: Session = Depends(get_db)):
    _require_brand_workspace(user)
    seller = db.query(Seller).filter(Seller.user_id == user.id).first()
    if seller:
        _ensure_seller_brand(db, seller, user)
        db.commit()
    accounts = (
        db.query(BrandAccount)
        .join(BrandMembership, BrandMembership.brand_account_id == BrandAccount.id)
        .filter(
            BrandMembership.user_id == user.id,
            BrandMembership.status == "active",
            BrandAccount.status == "active",
        )
        .order_by(BrandAccount.created_at.asc())
        .all()
    )
    return [_brand_account_data(db, account, user.id) for account in accounts]


@router.post("/brand/accounts", status_code=201)
def create_brand_account(payload: BrandAccountCreateIn, user: CurrentUser, db: Session = Depends(get_db)):
    if user.account_type == "creator" and user.role != "seller":
        raise Forbidden("Creator accounts cannot create Brand workspaces")
    slug = slugify(payload.name)
    if not slug:
        raise ValidationError("Enter a valid brand name")
    account = BrandAccount(
        id=new_id(),
        owner_user_id=user.id,
        name=payload.name.strip(),
        slug=unique_slug(db, BrandAccount, slug, max_tries=50),
        business_type=payload.business_type.strip(),
        description=payload.description.strip(),
        website_url=str(payload.website_url) if payload.website_url else "",
        city=payload.city.strip(),
        state=payload.state.strip(),
        country=payload.country.strip() or "India",
        phone=payload.phone.strip(),
        category=payload.category.strip(),
        logo_path=payload.logo_path.strip(),
        onboarding_completed=payload.onboarding_completed,
        registration_reference=payload.registration_reference.strip(),
        verification_status="pending",
        status="active",
    )
    db.add(account)
    db.flush()
    db.add(BrandMembership(
        id=new_id(), brand_account_id=account.id, user_id=user.id,
        role="owner", status="active",
    ))
    if user.role != "seller":
        user.account_type = "brand"
    audit.record(db, user, "brand.account_created", "brand_account", account.id)
    db.commit()
    db.refresh(account)
    return _brand_account_data(db, account, user.id)


@router.post("/brand/accounts/link-seller", status_code=200)
def link_seller_brand_account(user: CurrentUser, db: Session = Depends(get_db)):
    seller = db.query(Seller).filter(Seller.user_id == user.id).first()
    if not seller:
        raise Forbidden("A Seller account is required to link existing commerce records")
    account = _ensure_seller_brand(db, seller, user)
    audit.record(db, user, "brand.seller_linked", "brand_account", account.id)
    db.commit()
    db.refresh(account)
    return _brand_account_data(db, account, user.id)


@router.get("/brand/accounts/{brand_account_id}")
def get_brand_account(brand_account_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    _require_brand_workspace(user)
    account = _require_brand_permission(
        db, user.id, brand_account_id, ("owner", "admin", "campaign_manager", "analyst")
    )
    return _brand_account_data(db, account, user.id)


@router.patch("/brand/accounts/{brand_account_id}")
def update_brand_account(
    brand_account_id: str,
    payload: BrandAccountCreateIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    account = _require_brand_permission(db, user.id, brand_account_id, ("owner", "admin"))
    account.name = payload.name.strip()
    account.slug = unique_slug(
        db, BrandAccount, slugify(payload.name), exclude_id=account.id, max_tries=50
    )
    account.business_type = payload.business_type
    account.description = payload.description.strip()
    account.website_url = payload.website_url
    account.city = payload.city.strip()
    account.state = payload.state.strip()
    account.country = payload.country.strip() or "India"
    account.phone = payload.phone.strip()
    account.category = payload.category.strip()
    account.logo_path = payload.logo_path.strip()
    account.registration_reference = payload.registration_reference.strip()
    account.onboarding_completed = payload.onboarding_completed
    audit.record(db, user, "brand.account_updated", "brand_account", account.id)
    db.commit()
    db.refresh(account)
    return _brand_account_data(db, account, user.id)


def _membership_out(db: Session, membership: BrandMembership) -> dict:
    member = db.get(User, membership.user_id)
    return BrandMembershipOut(
        id=membership.id,
        user_id=membership.user_id,
        name=member.name if member else "",
        email=member.email if member else "",
        role=membership.role,
        status=membership.status,
        created_at=membership.created_at,
    ).model_dump()


@router.get("/brand/accounts/{brand_account_id}/members")
def list_brand_members(
    brand_account_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    account = _require_brand_permission(
        db, user.id, brand_account_id, ("owner", "admin", "campaign_manager", "analyst")
    )
    rows = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == account.id,
        BrandMembership.status.in_(("active", "invited")),
    ).order_by(BrandMembership.created_at.asc()).all()
    return [_membership_out(db, row) for row in rows]


@router.post("/brand/accounts/{brand_account_id}/members", status_code=201)
def invite_brand_member(
    brand_account_id: str,
    payload: BrandMembershipInviteIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    account = _require_brand_permission(db, user.id, brand_account_id, ("owner", "admin"))
    invited = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not invited:
        raise NotFound("No MinuteWay account exists for this email")
    if invited.account_type not in ("brand", "customer") and invited.role not in ("seller", "admin"):
        raise ValidationError("The invited account is not eligible for a Brand workspace")
    existing = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == account.id,
        BrandMembership.user_id == invited.id,
    ).first()
    if existing and existing.status in ("active", "invited"):
        raise Conflict("This account is already a member or has a pending invitation")
    if existing:
        existing.role = payload.role
        existing.status = "invited"
        membership = existing
    else:
        membership = BrandMembership(
            id=new_id(),
            brand_account_id=account.id,
            user_id=invited.id,
            role=payload.role,
            status="invited",
        )
        db.add(membership)
    audit.record(db, user, "brand.member_invited", "brand_membership", membership.id, {
        "brand_account_id": account.id,
        "invited_user_id": invited.id,
        "role": payload.role,
    })
    notify(
        db, invited.id, "brand.membership_invitation",
        "Brand workspace invitation",
        f"{account.name} invited you to join their Brand workspace.",
        "/brand/team",
    )
    db.commit()
    db.refresh(membership)
    return _membership_out(db, membership)


@router.patch("/brand/accounts/{brand_account_id}/members/{membership_id}")
def update_brand_member(
    brand_account_id: str,
    membership_id: str,
    payload: BrandMembershipUpdateIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    account = _require_brand_permission(db, user.id, brand_account_id, ("owner", "admin"))
    membership = db.get(BrandMembership, membership_id)
    if not membership or membership.brand_account_id != account.id:
        raise NotFound("Membership not found")
    if membership.role == "owner" or membership.user_id == account.owner_user_id:
        raise Forbidden("The Brand owner membership cannot be changed")
    if payload.role is not None:
        membership.role = payload.role
    if payload.status is not None:
        membership.status = payload.status
    audit.record(db, user, "brand.member_updated", "brand_membership", membership.id, {
        "role": membership.role,
        "status": membership.status,
    })
    db.commit()
    db.refresh(membership)
    return _membership_out(db, membership)


@router.get("/brand/memberships/invitations")
def list_brand_invitations(user: CurrentUser, db: Session = Depends(get_db)):
    rows = (
        db.query(BrandMembership)
        .join(BrandAccount, BrandAccount.id == BrandMembership.brand_account_id)
        .filter(
            BrandMembership.user_id == user.id,
            BrandMembership.status == "invited",
            BrandAccount.status == "active",
        )
        .order_by(BrandMembership.created_at.desc())
        .all()
    )
    return [
        {
            "id": row.id,
            "brand_account_id": row.brand_account_id,
            "brand_name": db.get(BrandAccount, row.brand_account_id).name if db.get(BrandAccount, row.brand_account_id) else "",
            "role": row.role,
            "status": row.status,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.post("/brand/memberships/{membership_id}/accept")
def accept_brand_invitation(membership_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    membership = db.get(BrandMembership, membership_id)
    if not membership or membership.user_id != user.id or membership.status != "invited":
        raise NotFound("Invitation not found")
    account = db.get(BrandAccount, membership.brand_account_id)
    if not account or account.status != "active":
        raise NotFound("Brand account not found")
    membership.status = "active"
    if user.account_type == "customer":
        user.account_type = "brand"
    audit.record(db, user, "brand.member_accepted", "brand_membership", membership.id)
    db.commit()
    db.refresh(membership)
    return _membership_out(db, membership)


@router.post("/brand/memberships/{membership_id}/decline")
def decline_brand_invitation(membership_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    membership = db.get(BrandMembership, membership_id)
    if not membership or membership.user_id != user.id or membership.status != "invited":
        raise NotFound("Invitation not found")
    membership.status = "declined"
    audit.record(db, user, "brand.member_declined", "brand_membership", membership.id)
    db.commit()
    db.refresh(membership)
    return _membership_out(db, membership)


@router.get("/brand/products")
def brand_products(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(
        db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
    )
    if not account.seller_id:
        return Page[dict](items=[], total=0, page=page, page_size=page_size, pages=1)
    query = db.query(Product).filter(
        Product.seller_id == account.seller_id,
        Product.status == "active",
    ).order_by(Product.updated_at.desc())
    rows, total = paginate(query, page, page_size)
    return Page[dict](
        items=[{"id": item.id, "name": item.name, "price_paise": item.price_paise} for item in rows],
        total=total, page=page, page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/brand/stores")
def brand_stores(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(
        db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
    )
    if not account.seller_id:
        return []
    return [
        {"id": store.id, "name": store.name, "slug": store.slug, "status": store.status}
        for store in db.query(SellerWebsite).filter(
            SellerWebsite.seller_id == account.seller_id
        ).order_by(SellerWebsite.created_at.asc()).all()
    ]


@router.get("/brand/creators")
def discover_creators(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=120),
    location: str | None = Query(default=None, max_length=100),
    state: str | None = Query(default=None, max_length=100),
    country: str | None = Query(default=None, max_length=100),
    language: str | None = Query(default=None, max_length=100),
    audience_location: str | None = Query(default=None, max_length=100),
    availability: str | None = Query(default=None, pattern="^(available|limited|unavailable)$"),
    min_followers: int | None = Query(default=None, ge=0),
    max_followers: int | None = Query(default=None, ge=0),
    platform: str | None = Query(default=None, pattern="^(instagram|youtube|tiktok|facebook|other)$"),
    content_type: str | None = Query(default=None, pattern="^(post|reel|story)$"),
    max_rate_paise: int | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst"))
    query = db.query(CreatorProfile).filter(
        CreatorProfile.status == "active",
        CreatorProfile.is_discoverable.is_(True),
    )
    if category:
        query = query.filter(CreatorProfile.category.ilike(f"%{category.strip()}%"))
    if location:
        query = query.filter(CreatorProfile.location.ilike(f"%{location.strip()}%"))
    if state:
        query = query.filter(CreatorProfile.state.ilike(f"%{state.strip()}%"))
    if country:
        query = query.filter(CreatorProfile.country.ilike(f"%{country.strip()}%"))
    if availability:
        query = query.filter(CreatorProfile.availability == availability)
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(or_(
            CreatorProfile.display_name.ilike(term),
            CreatorProfile.username.ilike(term),
            CreatorProfile.bio.ilike(term),
        ))
    if content_type:
        query = query.filter(
            db.query(CreatorPost.id).filter(
                CreatorPost.creator_id == CreatorProfile.id,
                CreatorPost.content_type == content_type,
                CreatorPost.status == "approved",
                CreatorPost.visibility == "public",
            ).exists()
        )
    rows = query.order_by(CreatorProfile.updated_at.desc()).all()
    selected = []
    for profile in rows:
        platforms = profile.platforms or []
        if platform and not any(item.get("platform") == platform for item in platforms):
            continue
        if language and not any(
            language.lower() in str(value).lower()
            for value in (profile.languages or [])
        ):
            continue
        if audience_location and not any(
            audience_location.lower() in str(item.get("audience_location", "")).lower()
            for item in platforms
        ):
            continue
        if min_followers is not None:
            followers = [item.get("followers") for item in platforms if item.get("followers") is not None]
            if not followers or max(followers) < min_followers:
                continue
        if max_followers is not None:
            followers = [item.get("followers") for item in platforms if item.get("followers") is not None]
            if not followers or min(followers) > max_followers:
                continue
        rates = [rate.get("rate_paise") for item in platforms for rate in item.get("rates", [])]
        if max_rate_paise is not None and (not rates or min(rates) > max_rate_paise):
            continue
        selected.append(profile)
    total = len(selected)
    items = selected[(page - 1) * page_size:page * page_size]
    pages = max(1, math.ceil(total / page_size))
    shortlisted_ids = {
        row[0] for row in db.query(BrandCreatorShortlist.creator_id).filter(
            BrandCreatorShortlist.brand_account_id == account.id
        ).all()
    }
    return Page[dict](
        items=[{
            "id": item.id,
            "display_name": item.display_name,
            "username": item.username,
            "bio": item.bio,
            "category": item.category,
            "location": item.location,
            "state": item.state,
            "country": item.country,
            "languages": item.languages or [],
            "interests": item.interests or [],
            "profile_image_path": item.profile_image_path,
            "website_url": item.website_url,
            "availability": item.availability,
            "state": item.state,
            "country": item.country,
            "phone": item.phone,
            "languages": item.languages or [],
            "interests": item.interests or [],
            "profile_image_path": item.profile_image_path,
            "website_url": item.website_url,
            "availability": item.availability,
            "onboarding_completed": item.onboarding_completed,
            "portfolio_url": item.portfolio_url,
            "platforms": item.platforms or [],
            "audience_data": item.audience_data or {},
            "audience_source": item.audience_source,
            "is_shortlisted": item.id in shortlisted_ids,
        } for item in items],
        total=total, page=page, page_size=page_size, pages=pages,
    )


@router.get("/brand/creators/shortlist")
def list_shortlisted_creators(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst"))
    rows = (
        db.query(CreatorProfile)
        .join(BrandCreatorShortlist, BrandCreatorShortlist.creator_id == CreatorProfile.id)
        .filter(
            BrandCreatorShortlist.brand_account_id == account.id,
            CreatorProfile.status == "active",
            CreatorProfile.is_discoverable.is_(True),
        )
        .order_by(BrandCreatorShortlist.created_at.desc())
        .all()
    )
    return [{
        "id": item.id,
        "display_name": item.display_name,
        "username": item.username,
        "category": item.category,
        "location": item.location,
        "portfolio_url": item.portfolio_url,
        "platforms": item.platforms or [],
        "audience_source": item.audience_source,
        "is_shortlisted": True,
    } for item in rows]


@router.post("/brand/creators/{creator_id}/shortlist", status_code=201)
def shortlist_creator(
    creator_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    creator = db.get(CreatorProfile, creator_id)
    if not creator or creator.status != "active" or not creator.is_discoverable:
        raise NotFound("Creator not found")
    existing = db.query(BrandCreatorShortlist).filter(
        BrandCreatorShortlist.brand_account_id == account.id,
        BrandCreatorShortlist.creator_id == creator.id,
    ).first()
    if not existing:
        db.add(BrandCreatorShortlist(
            id=new_id(), brand_account_id=account.id, creator_id=creator.id
        ))
        audit.record(db, user, "creator.shortlisted", "creator_profile", creator.id)
        db.commit()
    return {"creator_id": creator.id, "is_shortlisted": True}


@router.delete("/brand/creators/{creator_id}/shortlist")
def remove_shortlisted_creator(
    creator_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    existing = db.query(BrandCreatorShortlist).filter(
        BrandCreatorShortlist.brand_account_id == account.id,
        BrandCreatorShortlist.creator_id == creator_id,
    ).first()
    if not existing:
        raise NotFound("Shortlisted creator not found")
    db.delete(existing)
    audit.record(db, user, "creator.removed_from_shortlist", "creator_profile", creator_id)
    db.commit()
    return {"creator_id": creator_id, "is_shortlisted": False}


@router.post("/brand/campaigns", status_code=201)
def create_campaign(
    payload: BrandCampaignIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    account = _resolve_brand_account(db, user, payload.brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    if account.verification_status != "verified":
        raise Forbidden("Brand verification is required before creating campaigns")
    seller_id = account.seller_id
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not seller_id or not product or product.seller_id != seller_id:
            raise NotFound("Product not found")
        if product.status != "active":
            raise ValidationError("Select an active product")
    if payload.website_id:
        website = db.get(SellerWebsite, payload.website_id)
        if not seller_id or not website or website.seller_id != seller_id:
            raise NotFound("Store not found")
    if payload.starts_at and payload.ends_at and payload.ends_at <= payload.starts_at:
        raise ValidationError("Campaign end must be after its start")
    campaign = BrandCampaign(
        id=new_id(),
        brand_account_id=account.id,
        seller_id=seller_id,
        website_id=payload.website_id,
        product_id=payload.product_id,
        title=payload.title.strip(),
        brief=payload.brief.strip(),
        objective=payload.objective,
        placements=list(dict.fromkeys(payload.placements)),
        target_city=payload.target_city.strip(),
        target_category=payload.target_category.strip(),
        target_interests=[item.strip() for item in payload.target_interests],
        target_state=payload.target_state.strip(),
        target_country=payload.target_country.strip() or "India",
        target_languages=[item.strip() for item in payload.target_languages if item.strip()],
        target_age_groups=[item.strip() for item in payload.target_age_groups if item.strip()],
        deliverables=[item.strip() for item in payload.deliverables if item.strip()],
        creator_required=payload.creator_required,
        budget_paise=payload.budget_paise,
        creator_budget_paise=payload.creator_budget_paise,
        affiliate_budget_paise=payload.affiliate_budget_paise,
        currency="INR",
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        status="pending_review",
    )
    db.add(campaign)
    audit.record(db, user, "campaign.created", "brand_campaign", campaign.id, {
        "placements": campaign.placements, "budget_paise": campaign.budget_paise,
    })
    db.commit()
    db.refresh(campaign)
    return _campaign_data(db, campaign)


@router.get("/brand/campaigns")
def list_brand_campaigns(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(
        db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
    )
    rows = db.query(BrandCampaign).filter(
        BrandCampaign.brand_account_id == account.id
    ).order_by(BrandCampaign.created_at.desc()).all()
    return [_campaign_data(db, row) for row in rows]


@router.put("/brand/campaigns/{campaign_id}")
def update_campaign(
    campaign_id: str,
    payload: BrandCampaignIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id or payload.brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    campaign = _owned_campaign(db, account.id, campaign_id)
    if campaign.status in ("active", "completed"):
        raise ValidationError("Pause an active campaign before editing it")
    if payload.brand_account_id and payload.brand_account_id != account.id:
        raise NotFound("Brand account not found")
    if account.verification_status != "verified":
        raise Forbidden("Brand verification is required to edit campaigns")
    seller_id = account.seller_id
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not seller_id or not product or product.seller_id != seller_id:
            raise NotFound("Product not found")
        if product.status != "active":
            raise ValidationError("Select an active product")
    if payload.website_id:
        website = db.get(SellerWebsite, payload.website_id)
        if not seller_id or not website or website.seller_id != seller_id:
            raise NotFound("Store not found")
    if payload.starts_at and payload.ends_at and payload.ends_at <= payload.starts_at:
        raise ValidationError("Campaign end must be after its start")
    for field in (
        "title", "brief", "objective", "target_city", "target_category",
        "creator_required", "budget_paise", "creator_budget_paise",
        "affiliate_budget_paise", "starts_at", "ends_at",
    ):
        value = getattr(payload, field)
        setattr(campaign, field, value.strip() if isinstance(value, str) else value)
    campaign.product_id = payload.product_id
    campaign.website_id = payload.website_id
    campaign.placements = list(dict.fromkeys(payload.placements))
    campaign.target_interests = [item.strip() for item in payload.target_interests]
    campaign.target_state = payload.target_state.strip()
    campaign.target_country = payload.target_country.strip() or "India"
    campaign.target_languages = [item.strip() for item in payload.target_languages if item.strip()]
    campaign.target_age_groups = [item.strip() for item in payload.target_age_groups if item.strip()]
    campaign.deliverables = [item.strip() for item in payload.deliverables if item.strip()]
    campaign.status = "pending_review"
    campaign.review_note = ""
    campaign.reviewed_by = None
    campaign.reviewed_at = None
    audit.record(db, user, "campaign.updated", "brand_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_data(db, campaign)


@router.get("/brand/analytics")
def brand_analytics(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(
        db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst")
    )
    campaign_ids = select(BrandCampaign.id).where(
        BrandCampaign.brand_account_id == account.id
    )
    collaboration_query = db.query(Collaboration).filter(
        Collaboration.campaign_id.in_(campaign_ids)
    )
    deliverable_query = (
        db.query(CollaborationDeliverable)
        .join(Collaboration, Collaboration.id == CollaborationDeliverable.collaboration_id)
        .filter(Collaboration.campaign_id.in_(campaign_ids))
    )
    return {
        "campaigns_total": db.query(BrandCampaign.id).filter(
            BrandCampaign.brand_account_id == account.id
        ).count(),
        "active_campaigns": db.query(BrandCampaign.id).filter(
            BrandCampaign.brand_account_id == account.id,
            BrandCampaign.status == "active",
        ).count(),
        "applications_total": collaboration_query.filter(
            Collaboration.request_type == "application"
        ).count(),
        "invitations_total": collaboration_query.filter(
            Collaboration.request_type == "invitation"
        ).count(),
        "active_collaborations": collaboration_query.filter(
            Collaboration.status == "active"
        ).count(),
        "completed_collaborations": collaboration_query.filter(
            Collaboration.status == "completed"
        ).count(),
        "pending_deliverables": deliverable_query.filter(
            CollaborationDeliverable.status == "pending"
        ).count(),
        "approved_deliverables": deliverable_query.filter(
            CollaborationDeliverable.status == "approved"
        ).count(),
    }


@router.post("/brand/campaigns/{campaign_id}/activate")
def activate_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    campaign = _owned_campaign(db, account.id, campaign_id)
    if account.verification_status != "verified":
        raise Forbidden("Verified Brand access is required to activate campaigns")
    if campaign.status not in ("approved", "paused"):
        raise ValidationError("Only admin-approved campaigns can be activated")
    campaign.status = "active"
    audit.record(db, user, "campaign.activated", "brand_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_data(db, campaign)


@router.post("/brand/campaigns/{campaign_id}/pause")
def pause_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    campaign = _owned_campaign(db, account.id, campaign_id)
    if campaign.status != "active":
        raise ValidationError("Only active campaigns can be paused")
    campaign.status = "paused"
    audit.record(db, user, "campaign.paused", "brand_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_data(db, campaign)


@router.post("/brand/campaigns/{campaign_id}/cancel")
def cancel_campaign(
    campaign_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    campaign = _owned_campaign(db, account.id, campaign_id)
    if campaign.status in ("completed", "cancelled"):
        raise ValidationError("This campaign can no longer be cancelled")
    campaign.status = "cancelled"
    audit.record(db, user, "campaign.cancelled", "brand_campaign", campaign.id)
    db.commit()
    db.refresh(campaign)
    return _campaign_data(db, campaign)


@router.get("/creator/campaigns")
def open_campaigns(
    user: CurrentUser,
    db: Session = Depends(get_db),
    location: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=120),
):
    _creator_profile(db, user)
    now = utcnow()
    query = (
        db.query(BrandCampaign)
        .join(BrandAccount, BrandAccount.id == BrandCampaign.brand_account_id)
        .outerjoin(Seller, Seller.id == BrandCampaign.seller_id)
        .filter(
            BrandCampaign.status == "active",
            BrandAccount.status == "active",
            BrandAccount.verification_status == "verified",
            or_(
                Seller.id.is_(None),
                and_(Seller.status == "active", Seller.verification_status == "verified"),
            ),
        )
    )
    query = query.filter(or_(BrandCampaign.starts_at.is_(None), BrandCampaign.starts_at <= now))
    query = query.filter(or_(BrandCampaign.ends_at.is_(None), BrandCampaign.ends_at >= now))
    if location:
        query = query.filter(or_(BrandCampaign.target_city == "", BrandCampaign.target_city.ilike(location.strip())))
    rows = query.order_by(BrandCampaign.created_at.desc()).all()
    if category:
        rows = [
            row for row in rows
            if not row.target_category or row.target_category.lower() in category.lower()
            or category.lower() in row.target_category.lower()
        ]
    return [_campaign_data(db, row) for row in rows]


@router.post("/creator/campaigns/{campaign_id}/apply", status_code=201)
def apply_to_campaign(
    campaign_id: str,
    payload: CollaborationApplyIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    campaign = db.get(BrandCampaign, campaign_id)
    now = utcnow()
    if not campaign or campaign.status != "active":
        raise NotFound("Campaign not found")
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign.brand_account_id else None
    if not brand or brand.status != "active" or brand.verification_status != "verified":
        raise NotFound("Campaign not found")
    if campaign.starts_at and _as_utc(campaign.starts_at) > now or campaign.ends_at and _as_utc(campaign.ends_at) < now:
        raise ValidationError("This campaign is not accepting applications")
    seller = db.get(Seller, campaign.seller_id)
    if seller and seller.user_id == user.id:
        raise Forbidden("You cannot apply to your own business campaign")
    own_membership = db.query(BrandMembership).filter(
        BrandMembership.brand_account_id == brand.id,
        BrandMembership.user_id == user.id,
        BrandMembership.status == "active",
    ).first()
    if own_membership:
        raise Forbidden("You cannot apply to your own business campaign")
    existing = db.query(Collaboration).filter(
        Collaboration.campaign_id == campaign.id, Collaboration.creator_id == profile.id
    ).first()
    if existing:
        raise Conflict("You already applied or received an invitation for this campaign")
    row = Collaboration(
        id=new_id(), campaign_id=campaign.id, creator_id=profile.id,
        request_type="application", status="applied", message=payload.message.strip(),
    )
    db.add(row)
    audit.record(db, user, "collaboration.applied", "collaboration", row.id)
    _notify_brand(
        db, brand, "collaboration.application", "New creator application",
        f"{profile.display_name} applied to {campaign.title}.", "/brand/campaigns",
    )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.post("/brand/campaigns/{campaign_id}/invite/{creator_id}", status_code=201)
def invite_creator(
    campaign_id: str,
    creator_id: str,
    payload: CollaborationApplyIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    campaign = _owned_campaign(db, account.id, campaign_id)
    if campaign.status not in ("approved", "active"):
        raise ValidationError("Approve the campaign before inviting creators")
    creator = db.get(CreatorProfile, creator_id)
    if not creator or creator.status != "active":
        raise NotFound("Creator not found")
    if creator.user_id == user.id:
        raise Forbidden("You cannot invite your own creator profile")
    existing = db.query(Collaboration).filter(
        Collaboration.campaign_id == campaign.id, Collaboration.creator_id == creator.id
    ).first()
    if existing:
        raise Conflict("This creator already has a collaboration request for the campaign")
    row = Collaboration(
        id=new_id(), campaign_id=campaign.id, creator_id=creator.id,
        request_type="invitation", status="invited", message=payload.message.strip(),
    )
    db.add(row)
    audit.record(db, user, "collaboration.invited", "collaboration", row.id)
    creator_user = db.get(User, creator.user_id)
    if creator_user:
        notify(
            db, creator_user.id, "collaboration.invitation", "Brand invitation",
            f"{account.name} invited you to {campaign.title}.", "/creator/collaborations",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.get("/creator/collaborations")
def creator_collaborations(user: CurrentUser, db: Session = Depends(get_db)):
    profile = _creator_profile(db, user)
    rows = db.query(Collaboration).filter(
        Collaboration.creator_id == profile.id
    ).order_by(Collaboration.updated_at.desc()).all()
    return [_collaboration_data(db, row) for row in rows]


@router.post("/creator/collaborations/{collaboration_id}/respond")
def respond_to_collaboration(
    collaboration_id: str,
    payload: CollaborationRespondIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    row = db.get(Collaboration, collaboration_id)
    if not row or row.creator_id != profile.id:
        raise NotFound("Collaboration not found")
    if row.status not in ("invited", "negotiating"):
        raise ValidationError("This collaboration is not waiting for your response")
    if payload.action == "accept":
        row.status = "accepted"
    elif payload.action == "reject":
        row.status = "rejected"
    else:
        if payload.proposed_amount_paise is None:
            raise ValidationError("Add a proposed amount to counter")
        row.status = "negotiating"
        row.proposed_amount_paise = payload.proposed_amount_paise
    row.message = payload.message.strip()
    audit.record(db, user, f"collaboration.{payload.action}", "collaboration", row.id)
    campaign = db.get(BrandCampaign, row.campaign_id)
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign and campaign.brand_account_id else None
    if brand:
        response_word = {"accept": "accepted", "reject": "rejected", "counter": "countered"}[payload.action]
        _notify_brand(
            db, brand, f"collaboration.creator_{payload.action}", "Creator responded",
            f"{profile.display_name} {response_word} the invitation for {campaign.title}.", "/brand/campaigns",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.post("/creator/collaborations/{collaboration_id}/agreement")
def respond_to_agreement(
    collaboration_id: str,
    payload: CollaborationRespondIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    row = db.get(Collaboration, collaboration_id)
    if not row or row.creator_id != profile.id:
        raise NotFound("Collaboration not found")
    if row.status != "agreement_pending":
        raise ValidationError("There is no agreement awaiting your response")
    if payload.action == "accept":
        row.status = "active"
    elif payload.action == "reject":
        row.status = "rejected"
    else:
        if payload.proposed_amount_paise is None:
            raise ValidationError("Add a proposed amount to counter")
        row.proposed_amount_paise = payload.proposed_amount_paise
        row.status = "negotiating"
    row.message = payload.message.strip()
    audit.record(db, user, f"agreement.creator_{payload.action}", "collaboration", row.id)
    campaign = db.get(BrandCampaign, row.campaign_id)
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign and campaign.brand_account_id else None
    if brand and campaign:
        response_word = {"accept": "accepted", "reject": "rejected", "counter": "countered"}[payload.action]
        _notify_brand(
            db, brand, "collaboration.agreement_response", "Creator responded to agreement",
            f"{profile.display_name} {response_word} the agreement for {campaign.title}.", "/brand/campaigns",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.get("/brand/collaborations")
def brand_collaborations(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst"))
    rows = (
        db.query(Collaboration)
        .join(BrandCampaign, Collaboration.campaign_id == BrandCampaign.id)
        .filter(BrandCampaign.brand_account_id == account.id)
        .order_by(Collaboration.updated_at.desc()).all()
    )
    return [_collaboration_data(db, row) for row in rows]


@router.post("/brand/collaborations/{collaboration_id}/respond")
def brand_respond(
    collaboration_id: str,
    payload: CollaborationRespondIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    row = _brand_collaboration(db, account.id, collaboration_id)
    if row.status not in ("applied", "negotiating"):
        raise ValidationError("This collaboration is not awaiting a brand decision")
    if payload.action == "accept":
        row.status = "accepted"
    elif payload.action == "reject":
        row.status = "rejected"
    else:
        if payload.proposed_amount_paise is None:
            raise ValidationError("Add a proposed amount to counter")
        row.status = "negotiating"
        row.proposed_amount_paise = payload.proposed_amount_paise
    row.message = payload.message.strip()
    audit.record(db, user, f"collaboration.brand_{payload.action}", "collaboration", row.id)
    creator = db.get(CreatorProfile, row.creator_id)
    if creator:
        response_word = {"accept": "accepted", "reject": "rejected", "counter": "countered"}[payload.action]
        notify(
            db, creator.user_id, f"collaboration.brand_{payload.action}", "Brand reviewed your application",
            f"{account.name} {response_word} your application for {row.campaign_id}.",
            "/creator/collaborations",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.patch("/brand/collaborations/{collaboration_id}/agreement")
def save_agreement(
    collaboration_id: str,
    payload: CollaborationAgreementIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    row = _brand_collaboration(db, account.id, collaboration_id)
    if row.status not in ("accepted", "negotiating", "agreement_pending", "active"):
        raise ValidationError("The creator must accept before an agreement is recorded")
    if row.status == "active" and payload.agreed_amount_paise != row.agreed_amount_paise:
        raise ValidationError("The agreed fee cannot change after creator confirmation; renegotiate first")
    if payload.due_at and _as_utc(payload.due_at) < utcnow():
        raise ValidationError("Deliverable deadline must be in the future")
    row.agreed_amount_paise = payload.agreed_amount_paise
    row.payment_status = payload.payment_status
    row.payment_reference = payload.payment_reference.strip()
    row.payment_note = payload.payment_note.strip()
    if row.status != "active":
        row.due_at = payload.due_at
    if row.status != "active":
        row.status = "agreement_pending"
    audit.record(db, user, "collaboration.agreement_saved", "collaboration", row.id, {
        "agreed_amount_paise": row.agreed_amount_paise,
        "payment_status": row.payment_status,
    })
    creator = db.get(CreatorProfile, row.creator_id)
    if creator:
        notify(
            db, creator.user_id, "collaboration.agreement", "Agreement ready to review",
            f"{account.name} proposed an agreement for {row.campaign_id}.", "/creator/collaborations",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.post("/creator/collaborations/{collaboration_id}/deliverables", status_code=201)
def submit_deliverable(
    collaboration_id: str,
    payload: DeliverableIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    row = db.get(Collaboration, collaboration_id)
    if not row or row.creator_id != profile.id:
        raise NotFound("Collaboration not found")
    if row.status != "active":
        raise ValidationError("An active agreed collaboration is required to submit content")
    previous = None
    if payload.revision_of_id:
        previous = db.get(CollaborationDeliverable, payload.revision_of_id)
        if not previous or previous.collaboration_id != row.id:
            raise NotFound("Deliverable not found")
        if previous.status != "revision_requested":
            raise ValidationError("Only a deliverable awaiting revision can be resubmitted")
        previous.status = "superseded"
    deliverable = CollaborationDeliverable(
        id=new_id(), collaboration_id=row.id, revision_of_id=payload.revision_of_id,
        platform=payload.platform,
        content_url=payload.content_url, evidence_note=payload.evidence_note.strip(),
        status="pending",
    )
    db.add(deliverable)
    audit.record(db, user, "deliverable.resubmitted" if previous else "deliverable.submitted", "collaboration_deliverable", deliverable.id, {
        "revision_of_id": payload.revision_of_id,
    })
    campaign = db.get(BrandCampaign, row.campaign_id)
    brand = db.get(BrandAccount, campaign.brand_account_id) if campaign and campaign.brand_account_id else None
    if brand and campaign:
        _notify_brand(
            db, brand, "deliverable.submitted", "Creator submitted content",
            f"{profile.display_name} submitted content for {campaign.title}.", "/brand/campaigns",
        )
    db.commit()
    db.refresh(deliverable)
    return {
        "id": deliverable.id, "collaboration_id": row.id, "platform": deliverable.platform,
        "revision_of_id": deliverable.revision_of_id,
        "content_url": deliverable.content_url, "evidence_note": deliverable.evidence_note,
        "status": deliverable.status, "created_at": deliverable.created_at,
    }


@router.post("/brand/collaborations/{collaboration_id}/complete")
def complete_collaboration(
    collaboration_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    row = _brand_collaboration(db, account.id, collaboration_id)
    if row.status != "active":
        raise ValidationError("Only active collaborations can be completed")
    deliverables = db.query(CollaborationDeliverable).filter(
        CollaborationDeliverable.collaboration_id == row.id
    ).all()
    latest = [
        item for item in deliverables
        if not any(child.revision_of_id == item.id for child in deliverables)
    ]
    if not latest or any(item.status != "approved" for item in latest):
        raise ValidationError("Approve every latest deliverable before completing this collaboration")
    row.status = "completed"
    audit.record(db, user, "collaboration.completed", "collaboration", row.id)
    creator = db.get(CreatorProfile, row.creator_id)
    if creator:
        notify(
            db, creator.user_id, "collaboration.completed", "Collaboration completed",
            f"{account.name} marked your collaboration complete.", "/creator/collaborations",
        )
    db.commit()
    db.refresh(row)
    return _collaboration_data(db, row)


@router.get("/workspace/notifications")
def workspace_notifications(
    user: CurrentUser,
    db: Session = Depends(get_db),
    unread_only: bool = False,
    limit: int = Query(default=30, ge=1, le=100),
):
    query = db.query(Notification).filter(Notification.user_id == user.id)
    if unread_only:
        query = query.filter(Notification.read_at.is_(None))
    return query.order_by(Notification.created_at.desc()).limit(limit).all()


@router.post("/workspace/notifications/{notification_id}/read")
def mark_workspace_notification_read(
    notification_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    notification = db.get(Notification, notification_id)
    if not notification or notification.user_id != user.id:
        raise NotFound("Notification not found")
    if notification.read_at is None:
        notification.read_at = utcnow()
        db.commit()
    return {"message": "Marked read"}


@router.post("/brand/deliverables/{deliverable_id}/review")
def review_deliverable(
    deliverable_id: str,
    payload: DeliverableReviewIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    deliverable = db.get(CollaborationDeliverable, deliverable_id)
    if not deliverable:
        raise NotFound("Deliverable not found")
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    collaboration = _brand_collaboration(db, account.id, deliverable.collaboration_id)
    if deliverable.status != "pending":
        raise ValidationError("Only pending submissions can be reviewed")
    if payload.action in ("reject", "request_revision") and not payload.note.strip():
        raise ValidationError("A reason is required")
    deliverable.status = {
        "approve": "approved",
        "request_revision": "revision_requested",
        "reject": "rejected",
    }[payload.action]
    deliverable.review_note = payload.note.strip()
    deliverable.reviewed_by = user.id
    deliverable.reviewed_at = utcnow()
    audit.record(db, user, {
        "approve": "deliverable.approved",
        "request_revision": "deliverable.revision_requested",
        "reject": "deliverable.rejected",
    }[payload.action], "collaboration_deliverable", deliverable.id, {
        "collaboration_id": collaboration.id,
        "note": payload.note.strip(),
    })
    collaboration = db.get(Collaboration, deliverable.collaboration_id)
    creator = db.get(CreatorProfile, collaboration.creator_id) if collaboration else None
    if creator:
        notify(
            db, creator.user_id, f"deliverable.{deliverable.status}", "Deliverable reviewed",
            f"Your submission was {deliverable.status.replace('_', ' ')}: {deliverable.review_note}",
            "/creator/collaborations",
        )
    db.commit()
    db.refresh(deliverable)
    return {
        "id": deliverable.id, "collaboration_id": collaboration.id,
        "revision_of_id": deliverable.revision_of_id,
        "platform": deliverable.platform, "content_url": deliverable.content_url,
        "status": deliverable.status, "review_note": deliverable.review_note,
    }


@router.post("/brand/deliverables/{deliverable_id}/promote", status_code=201)
def promote_deliverable(
    deliverable_id: str,
    payload: PromotionAttachIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    deliverable = db.get(CollaborationDeliverable, deliverable_id)
    if not deliverable or deliverable.status != "approved":
        raise NotFound("Approved deliverable not found")
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    collaboration = _brand_collaboration(db, account.id, deliverable.collaboration_id)
    campaign = db.get(BrandCampaign, collaboration.campaign_id)
    if not campaign or campaign.status != "active":
        raise ValidationError("Only active campaign content can be promoted")
    product_id = payload.product_id or campaign.product_id
    if product_id:
        product = db.get(Product, product_id)
        if not account.seller_id or not product or product.seller_id != account.seller_id or product.status != "active":
            raise NotFound("Product not found")
        if campaign.product_id and campaign.product_id != product.id:
            raise ValidationError("Promotion product must match the campaign product")
    existing = db.query(ApprovedPromotion).filter(
        ApprovedPromotion.deliverable_id == deliverable.id
    ).first()
    if existing:
        raise Conflict("This deliverable is already attached as a promotion")
    promotion = ApprovedPromotion(
        id=new_id(), brand_account_id=account.id, seller_id=account.seller_id, product_id=product_id,
        deliverable_id=deliverable.id, status="active",
    )
    db.add(promotion)
    audit.record(db, user, "promotion.attached", "approved_promotion", promotion.id, {
        "product_id": product_id,
    })
    db.commit()
    db.refresh(promotion)
    return _promotion_data(db, promotion)


@router.get("/brand/promotions")
def brand_promotions(
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id, ("owner", "admin", "campaign_manager", "analyst"))
    rows = db.query(ApprovedPromotion).filter(
        ApprovedPromotion.brand_account_id == account.id
    ).order_by(ApprovedPromotion.created_at.desc()).all()
    return [_promotion_data(db, row) for row in rows]


@router.delete("/brand/promotions/{promotion_id}")
def unpublish_promotion(
    promotion_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
    brand_account_id: str | None = Query(default=None, max_length=36),
):
    promotion = db.get(ApprovedPromotion, promotion_id)
    account = _resolve_brand_account(db, user, brand_account_id)
    _require_brand_permission(db, user.id, account.id)
    if not promotion or promotion.brand_account_id != account.id:
        raise NotFound("Promotion not found")
    promotion.status = "unpublished"
    audit.record(db, user, "promotion.unpublished", "approved_promotion", promotion.id)
    db.commit()
    return {"message": "Promotion unpublished"}


@router.get("/public/promotions", response_model=list[SponsoredCampaignOut])
def public_promotions(
    db: Session = Depends(get_db),
    city: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=120),
    placement: str = Query(default="discover", pattern="^(discover|offers|products)$"),
    limit: int = Query(default=12, ge=1, le=30),
):
    now = utcnow()
    query = (
        db.query(BrandCampaign, BrandAccount, Seller, Product)
        .join(BrandAccount, BrandAccount.id == BrandCampaign.brand_account_id)
        .outerjoin(Seller, Seller.id == BrandCampaign.seller_id)
        .outerjoin(Product, Product.id == BrandCampaign.product_id)
        .filter(
            BrandCampaign.status == "active",
            BrandAccount.status == "active",
            BrandAccount.verification_status == "verified",
            or_(
                Seller.id.is_(None),
                and_(Seller.status == "active", Seller.verification_status == "verified"),
            ),
        )
        .filter(or_(BrandCampaign.starts_at.is_(None), BrandCampaign.starts_at <= now))
        .filter(or_(BrandCampaign.ends_at.is_(None), BrandCampaign.ends_at >= now))
    )
    if city:
        query = query.filter(or_(BrandCampaign.target_city == "", BrandCampaign.target_city.ilike(city.strip())))
    if category:
        query = query.filter(or_(
            BrandCampaign.target_category == "",
            BrandCampaign.target_category.ilike(f"%{category.strip()}%"),
        ))
    rows = [
        row for row in query.order_by(BrandCampaign.created_at.desc()).all()
        if placement in (row[0].placements or [])
    ][:limit]
    return [
        SponsoredCampaignOut(
            id=campaign.id, brand_account_id=brand.id, title=campaign.title, brief=campaign.brief,
            objective=campaign.objective, placements=campaign.placements or [],
            target_city=campaign.target_city, target_category=campaign.target_category,
            business_name=seller.business_name if seller else brand.name,
            business_slug=seller.slug if seller else brand.slug,
            business_website_url=seller.website_url if seller else brand.website_url,
            product_id=product.id if product and product.status == "active" else None,
            product_name=product.name if product and product.status == "active" else "",
        )
        for campaign, brand, seller, product in rows
        if not campaign.product_id or (product and product.status == "active")
    ]


@router.get("/public/creator-promotions")
def public_creator_promotions(
    db: Session = Depends(get_db),
    city: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=12, ge=1, le=30),
):
    query = (
        db.query(ApprovedPromotion, CollaborationDeliverable, CreatorProfile, BrandAccount, Seller, Product, BrandCampaign)
        .join(CollaborationDeliverable, CollaborationDeliverable.id == ApprovedPromotion.deliverable_id)
        .join(Collaboration, Collaboration.id == CollaborationDeliverable.collaboration_id)
        .join(CreatorProfile, CreatorProfile.id == Collaboration.creator_id)
        .join(BrandAccount, BrandAccount.id == ApprovedPromotion.brand_account_id)
        .outerjoin(Seller, Seller.id == ApprovedPromotion.seller_id)
        .join(BrandCampaign, BrandCampaign.id == Collaboration.campaign_id)
        .outerjoin(Product, Product.id == ApprovedPromotion.product_id)
        .filter(
            ApprovedPromotion.status == "active",
            CollaborationDeliverable.status == "approved",
            BrandCampaign.status == "active",
            BrandAccount.status == "active",
            BrandAccount.verification_status == "verified",
            or_(
                Seller.id.is_(None),
                and_(Seller.status == "active", Seller.verification_status == "verified"),
            ),
            or_(BrandCampaign.starts_at.is_(None), BrandCampaign.starts_at <= utcnow()),
            or_(BrandCampaign.ends_at.is_(None), BrandCampaign.ends_at >= utcnow()),
        )
    )
    if city:
        query = query.filter(or_(BrandCampaign.target_city == "", BrandCampaign.target_city.ilike(city.strip())))
    if category:
        query = query.filter(or_(
            BrandCampaign.target_category == "",
            BrandCampaign.target_category.ilike(f"%{category.strip()}%"),
        ))
    rows = [
        row for row in query.order_by(ApprovedPromotion.created_at.desc()).all()
        if "creator_content" in (row[6].placements or []) or "discover" in (row[6].placements or [])
    ][:limit]
    return [{
        "id": promotion.id, "title": campaign.title,
        "business_name": seller.business_name if seller else brand.name,
        "business_slug": seller.slug if seller else brand.slug, "creator_name": creator.display_name,
        "creator_category": creator.category, "platform": deliverable.platform,
        "content_url": deliverable.content_url, "product_id": product.id if product else None,
        "product_name": product.name if product and product.status == "active" else "",
    } for promotion, deliverable, creator, brand, seller, product, campaign in rows]
