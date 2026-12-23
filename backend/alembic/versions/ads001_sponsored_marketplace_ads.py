"""add first-party sponsored marketplace advertising records

Revision ID: ads001
Revises: channel001
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "ads001"
down_revision: Union[str, None] = "channel001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ad_placements",
        sa.Column("key", sa.String(length=50), primary_key=True),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("max_ads", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("organic_gap", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("allowed_formats", sa.JSON(), nullable=False, server_default="'[]'"),
    )
    op.bulk_insert(
        sa.table(
            "ad_placements",
            sa.column("key", sa.String()),
            sa.column("label", sa.String()),
            sa.column("enabled", sa.Boolean()),
            sa.column("max_ads", sa.Integer()),
            sa.column("organic_gap", sa.Integer()),
            sa.column("allowed_formats", sa.JSON()),
        ),
        [
            {
                "key": "marketplace_home",
                "label": "Marketplace home",
                "enabled": True,
                "max_ads": 4,
                "organic_gap": 8,
                "allowed_formats": ["product", "seller"],
            },
            {
                "key": "discover_products",
                "label": "Product discovery",
                "enabled": True,
                "max_ads": 3,
                "organic_gap": 8,
                "allowed_formats": ["product"],
            },
            {
                "key": "discover_sellers",
                "label": "Supplier discovery",
                "enabled": True,
                "max_ads": 2,
                "organic_gap": 8,
                "allowed_formats": ["seller"],
            },
        ],
    )

    op.create_table(
        "ad_campaigns",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE")),
        sa.Column("brand_account_id", sa.String(length=36), sa.ForeignKey("brand_accounts.id", ondelete="CASCADE")),
        sa.Column("product_id", sa.String(length=36), sa.ForeignKey("products.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("objective", sa.String(length=30), nullable=False, server_default="enquiries"),
        sa.Column("placements", sa.JSON(), nullable=False, server_default="'[]'"),
        sa.Column("target_city", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("target_category", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("billing_model", sa.String(length=10), nullable=False, server_default="cpc"),
        sa.Column("bid_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("daily_budget_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("budget_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("funded_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("spent_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("starts_at", sa.DateTime(timezone=True)),
        sa.Column("ends_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("review_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(seller_id IS NOT NULL AND brand_account_id IS NULL) OR "
            "(seller_id IS NULL AND brand_account_id IS NOT NULL)",
            name="ck_ad_campaigns_single_advertiser",
        ),
        sa.CheckConstraint("billing_model IN ('cpc', 'cpm')", name="ck_ad_campaigns_billing_model"),
        sa.CheckConstraint(
            "bid_paise >= 0 AND daily_budget_paise >= 0 AND budget_paise >= 0 "
            "AND funded_paise >= 0 AND spent_paise >= 0",
            name="ck_ad_campaigns_nonnegative_amounts",
        ),
    )
    op.create_index("ix_ad_campaigns_seller_id", "ad_campaigns", ["seller_id"])
    op.create_index("ix_ad_campaigns_brand_account_id", "ad_campaigns", ["brand_account_id"])
    op.create_index("ix_ad_campaigns_product_id", "ad_campaigns", ["product_id"])
    op.create_index("ix_ad_campaigns_delivery", "ad_campaigns", ["status", "starts_at", "ends_at"])
    op.create_index("ix_ad_campaigns_seller_status", "ad_campaigns", ["seller_id", "status", "created_at"])
    op.create_index("ix_ad_campaigns_brand_status", "ad_campaigns", ["brand_account_id", "status", "created_at"])

    op.create_table(
        "ad_creatives",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("format", sa.String(length=20), nullable=False, server_default="product"),
        sa.Column("headline", sa.String(length=120), nullable=False),
        sa.Column("body", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("cta_label", sa.String(length=40), nullable=False, server_default="View"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending_review"),
        sa.Column("review_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("format IN ('product', 'seller')", name="ck_ad_creatives_format"),
    )
    op.create_index("ix_ad_creatives_campaign_status", "ad_creatives", ["campaign_id", "status"])

    op.create_table(
        "ad_budget_entries",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entry_type", sa.String(length=20), nullable=False),
        sa.Column("amount_paise", sa.Integer(), nullable=False),
        sa.Column("payment_reference", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("payment_source", sa.String(length=30), nullable=False, server_default="manual"),
        sa.Column("created_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "entry_type IN ('funding', 'spend', 'refund')",
            name="ck_ad_budget_entries_type",
        ),
        sa.CheckConstraint("amount_paise > 0", name="ck_ad_budget_entries_amount"),
    )
    op.create_index("ix_ad_budget_entries_campaign_time", "ad_budget_entries", ["campaign_id", "created_at"])

    op.create_table(
        "ad_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("creative_id", sa.String(length=36), sa.ForeignKey("ad_creatives.id", ondelete="CASCADE"), nullable=False),
        sa.Column("placement_key", sa.String(length=50), sa.ForeignKey("ad_placements.key", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("event_key", sa.String(length=64), nullable=False, unique=True),
        sa.Column("visitor_hash", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('impression', 'viewable_impression', 'click')",
            name="ck_ad_events_type",
        ),
    )
    op.create_index("ix_ad_events_campaign_type_time", "ad_events", ["campaign_id", "event_type", "created_at"])
    op.create_index("ix_ad_events_visitor_time", "ad_events", ["visitor_hash", "created_at"])

    op.create_table(
        "ad_conversions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_id", sa.String(length=36), sa.ForeignKey("ad_campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("click_event_id", sa.String(length=36), sa.ForeignKey("ad_events.id", ondelete="SET NULL")),
        sa.Column("enquiry_id", sa.String(length=36), sa.ForeignKey("enquiries.id", ondelete="SET NULL")),
        sa.Column("referral_id", sa.String(length=36), sa.ForeignKey("external_checkout_referrals.id", ondelete="SET NULL")),
        sa.Column("order_id", sa.String(length=36), sa.ForeignKey("orders.id", ondelete="SET NULL")),
        sa.Column("conversion_type", sa.String(length=20), nullable=False),
        sa.Column("evidence_status", sa.String(length=40), nullable=False, server_default="unverified"),
        sa.Column("value_paise", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "conversion_type IN ('enquiry', 'referral', 'order')",
            name="ck_ad_conversions_type",
        ),
        sa.CheckConstraint(
            "(enquiry_id IS NOT NULL AND referral_id IS NULL AND order_id IS NULL) OR "
            "(enquiry_id IS NULL AND referral_id IS NOT NULL AND order_id IS NULL) OR "
            "(enquiry_id IS NULL AND referral_id IS NULL AND order_id IS NOT NULL)",
            name="ck_ad_conversions_single_record",
        ),
        sa.UniqueConstraint("enquiry_id", name="uq_ad_conversions_enquiry"),
        sa.UniqueConstraint("referral_id", name="uq_ad_conversions_referral"),
        sa.UniqueConstraint("order_id", name="uq_ad_conversions_order"),
    )
    op.create_index("ix_ad_conversions_campaign_time", "ad_conversions", ["campaign_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_ad_conversions_campaign_time", table_name="ad_conversions")
    op.drop_table("ad_conversions")
    op.drop_index("ix_ad_events_visitor_time", table_name="ad_events")
    op.drop_index("ix_ad_events_campaign_type_time", table_name="ad_events")
    op.drop_table("ad_events")
    op.drop_index("ix_ad_budget_entries_campaign_time", table_name="ad_budget_entries")
    op.drop_table("ad_budget_entries")
    op.drop_index("ix_ad_creatives_campaign_status", table_name="ad_creatives")
    op.drop_table("ad_creatives")
    op.drop_index("ix_ad_campaigns_brand_status", table_name="ad_campaigns")
    op.drop_index("ix_ad_campaigns_seller_status", table_name="ad_campaigns")
    op.drop_index("ix_ad_campaigns_delivery", table_name="ad_campaigns")
    op.drop_index("ix_ad_campaigns_product_id", table_name="ad_campaigns")
    op.drop_index("ix_ad_campaigns_brand_account_id", table_name="ad_campaigns")
    op.drop_index("ix_ad_campaigns_seller_id", table_name="ad_campaigns")
    op.drop_table("ad_campaigns")
    op.drop_table("ad_placements")
