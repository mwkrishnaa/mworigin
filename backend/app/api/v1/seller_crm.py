from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentSeller, CurrentUser
from app.core.errors import NotFound, ValidationError
from app.core.utils import utcnow
from app.models import (
    CrmCustomer,
    CrmFollowUp,
    Enquiry,
    IntegrationConnection,
    IntegrationLead,
    InstagramConnection,
    Order,
    Product,
    Quotation,
    WhatsAppConnection,
)
from app.schemas.models import (
    CrmCustomerDetailOut,
    CrmCustomerOut,
    CrmFollowUpIn,
    CrmFollowUpOut,
)
from app.services import audit

router = APIRouter(prefix="/seller/crm", tags=["seller CRM"])


@router.get("/channels")
def channel_capabilities(seller: CurrentSeller, db: Session = Depends(get_db)):
    whatsapp = db.query(WhatsAppConnection).filter(WhatsAppConnection.seller_id == seller.id).first()
    instagram = db.query(InstagramConnection).filter(InstagramConnection.seller_id == seller.id).first()
    integrations = db.query(IntegrationConnection).filter(IntegrationConnection.seller_id == seller.id).all()
    return {
        "marketplace": {"enabled": True, "operations": ["enquiry", "customer_order_history"]},
        "seller_website": {"enabled": True, "operations": ["checkout", "order", "tracking"]},
        "whatsapp": {
            "enabled": bool(whatsapp and whatsapp.status == "connected"),
            "mode": whatsapp.mode if whatsapp else "not_configured",
            "operations": ["click_to_chat"] if not whatsapp or whatsapp.mode == "click_to_chat" else ["connection_ready"],
        },
        "instagram": {
            "enabled": bool(instagram and instagram.status == "connected"),
            "operations": ["send", "receive"] if instagram and instagram.status == "connected" else [],
            "reason": "" if instagram and instagram.status == "connected" else "Instagram messaging credentials or webhook subscription not configured",
        },
        "facebook": {"enabled": False, "operations": [], "reason": "Provider messaging API not configured"},
        "integrations": [
            {"provider": row.provider, "status": row.status, "sync_status": row.sync_status}
            for row in integrations
        ],
    }


@router.post("/ai/query")
def ai_business_query(
    payload: dict,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    question = str(payload.get("question", "")).strip()
    if len(question) < 3:
        raise ValidationError("Enter a business question")

    lowered = question.lower()
    sources: list[dict] = []
    answer_parts: list[str] = []

    if any(word in lowered for word in ("product", "inventory", "stock", "price", "catalog")):
        products = db.query(Product).filter(Product.seller_id == seller.id).order_by(Product.updated_at.desc()).limit(20).all()
        active = [row for row in products if row.status == "active"]
        low_stock = [row for row in active if row.track_inventory and row.stock_quantity <= 5]
        answer_parts.append(
            f"{len(active)} active products found. "
            f"{len(low_stock)} tracked products currently have 5 or fewer units."
        )
        sources.append({"type": "product_catalog", "count": len(products)})

    if any(word in lowered for word in ("lead", "enquiry", "customer", "conversation", "quote")):
        enquiries = db.query(Enquiry).filter(Enquiry.seller_id == seller.id).all()
        open_enquiries = [row for row in enquiries if row.status not in ("closed", "cancelled", "spam")]
        answer_parts.append(
            f"{len(enquiries)} enquiries exist; {len(open_enquiries)} are not closed, cancelled or spam."
        )
        sources.append({"type": "enquiries", "count": len(enquiries)})

    if any(word in lowered for word in ("order", "sales", "revenue", "shipping", "fulfil")):
        orders = db.query(Order).filter(Order.seller_id == seller.id).all()
        active_orders = [row for row in orders if row.status not in ("cancelled", "returned")]
        revenue = sum(row.total_paise for row in active_orders)
        answer_parts.append(
            f"{len(orders)} total orders. {len(active_orders)} are not cancelled or returned."
            f" Recorded order value is ₹{revenue / 100:,.2f}; this is not an accounting revenue confirmation."
        )
        sources.append({"type": "orders", "count": len(orders)})

    if not answer_parts:
        answer_parts.append(
            "I could not identify a supported business data area in that question. "
            "Try product, stock, customer, enquiry, quotation or order."
        )

    audit.record(
        db,
        user,
        "ai.business_query",
        "seller",
        seller.id,
        {"question": question, "source_types": [source["type"] for source in sources]},
    )
    db.commit()
    return {
        "answer": " ".join(answer_parts),
        "sources": sources,
        "actions_performed": [],
        "human_approval_required": True,
    }


def _owned_customer(db: Session, seller_id: str, customer_id: str) -> CrmCustomer:
    customer = db.get(CrmCustomer, customer_id)
    if not customer or customer.seller_id != seller_id or customer.merged_into_id:
        raise NotFound("Customer not found")
    return customer


def _find_customer(db: Session, seller_id: str, *, customer_user_id: str | None = None, email: str = "", phone: str = "") -> CrmCustomer | None:
    query = db.query(CrmCustomer).filter(CrmCustomer.seller_id == seller_id, CrmCustomer.merged_into_id.is_(None))
    if customer_user_id:
        found = query.filter(CrmCustomer.customer_user_id == customer_user_id).first()
        if found:
            return found
    if email:
        found = query.filter(CrmCustomer.email == email.strip().lower()).first()
        if found:
            return found
    if phone:
        found = query.filter(CrmCustomer.phone == phone.strip()).first()
        if found:
            return found
    return None


def _sync_customer(db: Session, seller_id: str, *, customer_user_id: str | None = None, name: str = "", email: str = "", phone: str = "", company: str = "", channel: str = "marketplace", source_lead_id: str | None = None) -> CrmCustomer:
    normalized_email = email.strip().lower()
    normalized_phone = phone.strip()
    customer = _find_customer(
        db,
        seller_id,
        customer_user_id=customer_user_id,
        email=normalized_email,
        phone=normalized_phone,
    )
    if customer:
        if customer_user_id and not customer.customer_user_id:
            customer.customer_user_id = customer_user_id
        if name and not customer.name:
            customer.name = name
        if normalized_email and not customer.email:
            customer.email = normalized_email
        if normalized_phone and not customer.phone:
            customer.phone = normalized_phone
        if company and not customer.company:
            customer.company = company
        if source_lead_id and not customer.source_lead_id:
            customer.source_lead_id = source_lead_id
        db.commit()
        db.refresh(customer)
        return customer
    customer = CrmCustomer(
        seller_id=seller_id,
        customer_user_id=customer_user_id,
        name=name.strip(),
        email=normalized_email,
        phone=normalized_phone,
        company=company.strip(),
        channel=channel,
        source_lead_id=source_lead_id,
        lead_status="new",
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


def _sync_existing_customers(db: Session, seller_id: str) -> None:
    enquiries = db.query(Enquiry).filter(Enquiry.seller_id == seller_id).all()
    for enquiry in enquiries:
        _sync_customer(
            db,
            seller_id,
            customer_user_id=enquiry.customer_id,
            name=enquiry.contact_name,
            email=enquiry.contact_email,
            phone=enquiry.contact_phone,
            company=enquiry.company_name,
            channel=enquiry.source or "marketplace",
        )

    orders = db.query(Order).filter(Order.seller_id == seller_id).all()
    for order in orders:
        channel = order.source or "website"
        _sync_customer(
            db,
            seller_id,
            customer_user_id=order.customer_user_id,
            name=order.customer_name,
            email=order.customer_email,
            phone=order.customer_phone,
            channel=channel,
        )

    leads = db.query(IntegrationLead).filter(IntegrationLead.seller_id == seller_id).all()
    for lead in leads:
        _sync_customer(
            db,
            seller_id,
            name=lead.name,
            email=lead.email,
            phone=lead.phone,
            company=lead.company,
            channel="integration",
            source_lead_id=lead.id,
        )


@router.get("/customers", response_model=list[CrmCustomerOut])
def list_customers(
    seller: CurrentSeller,
    db: Session = Depends(get_db),
    status: str | None = Query(default=None, max_length=30),
    q: str | None = Query(default=None, max_length=120),
):
    _sync_existing_customers(db, seller.id)
    query = db.query(CrmCustomer).filter(CrmCustomer.seller_id == seller.id, CrmCustomer.merged_into_id.is_(None))
    if status:
        query = query.filter(CrmCustomer.lead_status == status)
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(or_(CrmCustomer.name.ilike(term), CrmCustomer.email.ilike(term), CrmCustomer.phone.ilike(term), CrmCustomer.company.ilike(term)))
    return [CrmCustomerOut.model_validate(row) for row in query.order_by(CrmCustomer.updated_at.desc()).all()]


@router.patch("/customers/{customer_id}")
def update_customer(
    customer_id: str,
    payload: dict,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    customer = _owned_customer(db, seller.id, customer_id)
    status = payload.get("lead_status")
    allowed = {"new", "contacted", "qualified", "interested", "converted", "lost", "spam"}
    if status is not None:
        if status not in allowed:
            raise ValidationError(f"lead_status must be one of {sorted(allowed)}")
        customer.lead_status = status
    name = payload.get("name")
    company = payload.get("company")
    if isinstance(name, str):
        customer.name = name.strip()
    if isinstance(company, str):
        customer.company = company.strip()
    db.commit()
    db.refresh(customer)
    audit.record(db, user, "crm.customer.updated", "crm_customer", customer.id, {"lead_status": customer.lead_status})
    db.commit()
    return CrmCustomerOut.model_validate(customer)


@router.get("/customers/{customer_id}", response_model=CrmCustomerDetailOut)
def customer_detail(customer_id: str, seller: CurrentSeller, db: Session = Depends(get_db)):
    customer = _owned_customer(db, seller.id, customer_id)
    enquiry_query = db.query(Enquiry).filter(
        Enquiry.seller_id == seller.id,
        or_(
            Enquiry.customer_id == customer.customer_user_id if customer.customer_user_id else False,
            Enquiry.contact_email == customer.email if customer.email else False,
            Enquiry.contact_phone == customer.phone if customer.phone else False,
        ),
    )
    enquiries = enquiry_query.order_by(Enquiry.created_at.desc()).all()

    order_query = db.query(Order).filter(
        Order.seller_id == seller.id,
        or_(
            Order.customer_user_id == customer.customer_user_id if customer.customer_user_id else False,
            Order.customer_email == customer.email if customer.email else False,
            Order.customer_phone == customer.phone if customer.phone else False,
        ),
    )
    orders = order_query.order_by(Order.placed_at.desc()).all()

    enquiry_ids = [row.id for row in enquiries]
    quotation_count = db.query(Quotation).filter(Quotation.enquiry_id.in_(enquiry_ids)).count() if enquiry_ids else 0
    follow_up_count = db.query(CrmFollowUp).filter(CrmFollowUp.seller_id == seller.id, CrmFollowUp.customer_id == customer.id).count()

    data = CrmCustomerDetailOut.model_validate(customer)
    data.enquiry_count = len(enquiries)
    data.quotation_count = quotation_count
    data.order_count = len(orders)
    data.follow_up_count = follow_up_count
    return data


@router.get("/follow-ups", response_model=list[CrmFollowUpOut])
def list_followups(
    seller: CurrentSeller,
    db: Session = Depends(get_db),
    status: str | None = Query(default=None, max_length=20),
):
    query = db.query(CrmFollowUp).filter(CrmFollowUp.seller_id == seller.id)
    if status:
        query = query.filter(CrmFollowUp.status == status)
    rows = query.order_by(CrmFollowUp.due_at.asc()).all()
    return [CrmFollowUpOut.model_validate(row) for row in rows]


@router.post("/follow-ups", response_model=CrmFollowUpOut, status_code=201)
def create_followup(
    payload: CrmFollowUpIn,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    customer = _owned_customer(db, seller.id, payload.customer_id)
    if payload.enquiry_id:
        enquiry = db.get(Enquiry, payload.enquiry_id)
        if not enquiry or enquiry.seller_id != seller.id:
            raise NotFound("Enquiry not found")
    if payload.order_id:
        order = db.get(Order, payload.order_id)
        if not order or order.seller_id != seller.id:
            raise NotFound("Order not found")
    if payload.due_at <= utcnow():
        raise ValidationError("Follow-up due_at must be in the future")
    row = CrmFollowUp(
        seller_id=seller.id,
        customer_id=customer.id,
        enquiry_id=payload.enquiry_id,
        order_id=payload.order_id,
        title=payload.title.strip(),
        note=payload.note.strip(),
        due_at=payload.due_at,
        status="pending",
        assigned_user_id=user.id,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    audit.record(db, user, "crm.follow_up.created", "crm_follow_up", row.id, {"customer_id": customer.id})
    db.commit()
    return CrmFollowUpOut.model_validate(row)


@router.post("/follow-ups/{follow_up_id}/complete", response_model=CrmFollowUpOut)
def complete_followup(
    follow_up_id: str,
    seller: CurrentSeller,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    row = db.get(CrmFollowUp, follow_up_id)
    if not row or row.seller_id != seller.id:
        raise NotFound("Follow-up not found")
    row.status = "completed"
    row.completed_at = utcnow()
    db.commit()
    db.refresh(row)
    audit.record(db, user, "crm.follow_up.completed", "crm_follow_up", row.id)
    db.commit()
    return CrmFollowUpOut.model_validate(row)
