from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.utils import new_id, utcnow


class AdPlacement(Base):
    __tablename__ = "ad_placements"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    enabled: Mapped[bool] = mapped_column(nullable=False, default=True)
    max_ads: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    organic_gap: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    allowed_formats: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)


class AdCampaign(Base):
    __tablename__ = "ad_campaigns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    seller_id: Mapped[str | None] = mapped_column(
        ForeignKey("sellers.id", ondelete="CASCADE"), index=True
    )
    brand_account_id: Mapped[str | None] = mapped_column(
        ForeignKey("brand_accounts.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    objective: Mapped[str] = mapped_column(String(30), nullable=False, default="enquiries")
    placements: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    target_city: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    target_category: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    billing_model: Mapped[str] = mapped_column(String(10), nullable=False, default="cpc")
    bid_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    daily_budget_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    budget_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    funded_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    spent_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewed_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "(seller_id IS NOT NULL AND brand_account_id IS NULL) OR "
            "(seller_id IS NULL AND brand_account_id IS NOT NULL)",
            name="ck_ad_campaigns_single_advertiser",
        ),
        CheckConstraint(
            "billing_model IN ('cpc', 'cpm')", name="ck_ad_campaigns_billing_model"
        ),
        CheckConstraint(
            "bid_paise >= 0 AND daily_budget_paise >= 0 AND budget_paise >= 0 "
            "AND funded_paise >= 0 AND spent_paise >= 0",
            name="ck_ad_campaigns_nonnegative_amounts",
        ),
        Index("ix_ad_campaigns_delivery", "status", "starts_at", "ends_at"),
        Index("ix_ad_campaigns_seller_status", "seller_id", "status", "created_at"),
        Index(
            "ix_ad_campaigns_brand_status",
            "brand_account_id",
            "status",
            "created_at",
        ),
    )


class AdCreative(Base):
    __tablename__ = "ad_creatives"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    format: Mapped[str] = mapped_column(String(20), nullable=False, default="product")
    headline: Mapped[str] = mapped_column(String(120), nullable=False)
    body: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    cta_label: Mapped[str] = mapped_column(String(40), nullable=False, default="View")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending_review")
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reviewed_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "format IN ('product', 'seller')", name="ck_ad_creatives_format"
        ),
        Index("ix_ad_creatives_campaign_status", "campaign_id", "status"),
    )


class AdBudgetEntry(Base):
    __tablename__ = "ad_budget_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    entry_type: Mapped[str] = mapped_column(String(20), nullable=False)
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_reference: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    payment_source: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    created_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "entry_type IN ('funding', 'spend', 'refund')",
            name="ck_ad_budget_entries_type",
        ),
        CheckConstraint("amount_paise > 0", name="ck_ad_budget_entries_amount"),
        Index("ix_ad_budget_entries_campaign_time", "campaign_id", "created_at"),
        Index(
            "uq_ad_budget_manual_funding_ref",
            "payment_source",
            "payment_reference",
            unique=True,
            sqlite_where=text("entry_type = 'funding' AND payment_reference <> ''"),
            postgresql_where=text("entry_type = 'funding' AND payment_reference <> ''"),
        ),
    )


class AdEvent(Base):
    __tablename__ = "ad_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    creative_id: Mapped[str] = mapped_column(
        ForeignKey("ad_creatives.id", ondelete="CASCADE"), nullable=False
    )
    placement_key: Mapped[str] = mapped_column(
        ForeignKey("ad_placements.key", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    event_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    visitor_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('impression', 'viewable_impression', 'click')",
            name="ck_ad_events_type",
        ),
        Index("ix_ad_events_campaign_type_time", "campaign_id", "event_type", "created_at"),
        Index("ix_ad_events_visitor_time", "visitor_hash", "created_at"),
    )


class AdConversion(Base):
    __tablename__ = "ad_conversions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    click_event_id: Mapped[str | None] = mapped_column(
        ForeignKey("ad_events.id", ondelete="SET NULL")
    )
    enquiry_id: Mapped[str | None] = mapped_column(
        ForeignKey("enquiries.id", ondelete="SET NULL")
    )
    referral_id: Mapped[str | None] = mapped_column(
        ForeignKey("external_checkout_referrals.id", ondelete="SET NULL")
    )
    order_id: Mapped[str | None] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL")
    )
    conversion_type: Mapped[str] = mapped_column(String(20), nullable=False)
    evidence_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="unverified"
    )
    value_paise: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "conversion_type IN ('enquiry', 'referral', 'order')",
            name="ck_ad_conversions_type",
        ),
        CheckConstraint(
            "(enquiry_id IS NOT NULL AND referral_id IS NULL AND order_id IS NULL) OR "
            "(enquiry_id IS NULL AND referral_id IS NOT NULL AND order_id IS NULL) OR "
            "(enquiry_id IS NULL AND referral_id IS NULL AND order_id IS NOT NULL)",
            name="ck_ad_conversions_single_record",
        ),
        UniqueConstraint("enquiry_id", name="uq_ad_conversions_enquiry"),
        UniqueConstraint("referral_id", name="uq_ad_conversions_referral"),
        UniqueConstraint("order_id", name="uq_ad_conversions_order"),
        Index("ix_ad_conversions_campaign_time", "campaign_id", "created_at"),
    )
