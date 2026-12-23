from datetime import timedelta, timezone
from typing import Literal

from sqlalchemy.orm import Session

from app.core.utils import new_id, utcnow
from app.models import AdCampaign, AdConversion, AdEvent, BrandAccount, Product


ConversionType = Literal["enquiry", "referral", "order"]


def record_ad_conversion(
    db: Session,
    *,
    click_event_id: str | None,
    conversion_type: ConversionType,
    seller_id: str,
    product_ids: set[str],
    evidence_status: str,
    enquiry_id: str | None = None,
    referral_id: str | None = None,
    order_id: str | None = None,
    value_paise: int | None = None,
) -> AdConversion | None:
    if not click_event_id:
        return None

    click = db.query(AdEvent).filter(
        AdEvent.id == click_event_id,
        AdEvent.event_type == "click",
    ).first()
    if not click:
        return None
    clicked_at = click.created_at
    if clicked_at.tzinfo is None:
        clicked_at = clicked_at.replace(tzinfo=timezone.utc)
    if clicked_at < utcnow() - timedelta(days=7):
        return None

    campaign = db.get(AdCampaign, click.campaign_id)
    if not campaign:
        return None
    campaign_seller_id = campaign.seller_id
    if campaign.brand_account_id:
        brand = db.get(BrandAccount, campaign.brand_account_id)
        campaign_seller_id = brand.seller_id if brand else None
    if campaign_seller_id != seller_id:
        return None
    if campaign.product_id:
        product = db.get(Product, campaign.product_id)
        if not product or campaign.product_id not in product_ids:
            return None

    entity_id = enquiry_id or referral_id or order_id
    if not entity_id:
        return None
    entity_column = {
        "enquiry": AdConversion.enquiry_id,
        "referral": AdConversion.referral_id,
        "order": AdConversion.order_id,
    }[conversion_type]
    existing = db.query(AdConversion).filter(entity_column == entity_id).first()
    if existing:
        return existing

    conversion = AdConversion(
        id=new_id(),
        campaign_id=campaign.id,
        click_event_id=click.id,
        enquiry_id=enquiry_id,
        referral_id=referral_id,
        order_id=order_id,
        conversion_type=conversion_type,
        evidence_status=evidence_status,
        value_paise=value_paise,
    )
    db.add(conversion)
    return conversion
