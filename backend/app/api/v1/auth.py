import hashlib
import secrets
import smtplib
from datetime import timedelta, timezone
from email.message import EmailMessage
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.errors import AppError, Conflict, Unauthorized, ValidationError
from app.core.security import (
    create_access_token,
    hash_password,
    new_csrf_token,
    verify_password,
)
from app.core.utils import new_id, slugify, unique_slug
from app.models import BrandAccount, BrandMembership, CreatorProfile, PasswordResetToken, Seller, User
from app.schemas.models import (
    AuthOut,
    BrandRegisterIn,
    ChangePasswordIn,
    CreatorRegisterIn,
    LoginIn,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    RegisterIn,
    UpdateMeIn,
    UserOut,
)
from app.services import audit
from app.core.deps import CurrentUser

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth(response: Response, user: User) -> str:
    token = create_access_token(user.id, user.role)
    csrf = new_csrf_token()
    response.set_cookie(
        settings.cookie_name,
        token,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        csrf,
        max_age=settings.access_token_minutes * 60,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    return csrf


@router.post("/register", response_model=AuthOut, status_code=201)
def register(payload: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    from app.core.rate_limit import limit_auth

    limit_auth(request)
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise Conflict("An account with this email already exists")

    user = User(
        id=new_id(),
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    if payload.role == "seller":
        if not payload.business_name.strip():
            raise ValidationError("Business name is required for a seller account")
        seller = Seller(
            user_id=user.id,
            slug=unique_slug(db, Seller, payload.business_name or payload.name),
            business_name=payload.business_name.strip(),
            owner_name=payload.name.strip(),
            seller_type=payload.seller_type,
            city=payload.city.strip(),
            phone=payload.phone.strip(),
            whatsapp_number=payload.phone.strip(),
            notification_email=email,
        )
        db.add(seller)

    audit.record(db, user, "auth.register", "user", user.id, {"role": user.role})
    db.commit()
    db.refresh(user)
    csrf = _set_auth(response, user)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=csrf)


@router.post("/brand/register", response_model=AuthOut, status_code=201)
def register_brand(
    payload: BrandRegisterIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    from app.core.rate_limit import limit_auth

    limit_auth(request)
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise Conflict("An account with this email already exists")

    user = User(
        id=new_id(),
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        role="customer",
        account_type="brand",
    )
    brand = BrandAccount(
        id=new_id(),
        owner_user_id=user.id,
        name=payload.company_name.strip(),
        slug=unique_slug(db, BrandAccount, slugify(payload.company_name)),
        business_type=payload.business_type,
        description=payload.description.strip(),
        website_url=payload.website_url,
        city=payload.city.strip(),
        state=payload.state.strip(),
        country=payload.country.strip() or "India",
        phone=payload.phone.strip(),
        category=payload.category.strip(),
        logo_path=payload.logo_path.strip(),
        registration_reference=payload.registration_reference.strip(),
        verification_status="pending",
        status="active",
    )
    db.add(user)
    db.flush()
    db.add(brand)
    db.flush()
    db.add(BrandMembership(
        id=new_id(), brand_account_id=brand.id, user_id=user.id, role="owner", status="active"
    ))
    audit.record(db, user, "auth.register", "user", user.id, {"account_type": "brand"})
    audit.record(db, user, "brand.account_created", "brand_account", brand.id)
    db.commit()
    db.refresh(user)
    csrf = _set_auth(response, user)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=csrf)


@router.post("/creator/register", response_model=AuthOut, status_code=201)
def register_creator(
    payload: CreatorRegisterIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    from app.core.rate_limit import limit_auth

    limit_auth(request)
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise Conflict("An account with this email already exists")
    username = payload.username.strip().lower()
    if db.query(CreatorProfile).filter(CreatorProfile.username == username).first():
        raise Conflict("This creator username is already taken")

    user = User(
        id=new_id(),
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        role="customer",
        account_type="creator",
    )
    platforms = [item.model_dump() for item in payload.platforms]
    profile = CreatorProfile(
        id=new_id(),
        user_id=user.id,
        display_name=payload.name.strip(),
        username=username,
        bio=payload.bio.strip(),
        category=payload.category.strip(),
        location=payload.location.strip(),
        state=payload.state.strip(),
        country=payload.country.strip() or "India",
        phone=payload.phone.strip(),
        languages=[item.strip() for item in payload.languages if item.strip()],
        interests=[item.strip() for item in payload.interests if item.strip()],
        profile_image_path=payload.profile_image_path.strip(),
        website_url=payload.website_url.strip(),
        availability=payload.availability,
        portfolio_url=payload.portfolio_url,
        platforms=platforms,
        audience_data={
            item["platform"]: {"followers": item["followers"], "source": "self_reported"}
            for item in platforms if item.get("followers") is not None
        },
        audience_source="self_reported",
        status="active",
    )
    db.add(user)
    db.flush()
    db.add(profile)
    audit.record(db, user, "auth.register", "user", user.id, {"account_type": "creator"})
    audit.record(db, user, "creator.profile_created", "creator_profile", profile.id)
    db.commit()
    db.refresh(user)
    csrf = _set_auth(response, user)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=csrf)


@router.post("/login", response_model=AuthOut)
def login(payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    from app.core.rate_limit import limit_auth
    from app.core.utils import utcnow

    limit_auth(request)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(user.password_hash, payload.password):
        raise Unauthorized("Invalid email or password")
    if not user.is_active:
        raise Unauthorized("This account is disabled")
    user.last_login_at = utcnow()
    db.commit()
    csrf = _set_auth(response, user)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=csrf)


def _workspace_login(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: Session,
    account_type: str,
) -> AuthOut:
    from app.core.rate_limit import limit_auth
    from app.core.utils import utcnow

    limit_auth(request)
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(user.password_hash, payload.password):
        raise Unauthorized("Invalid email or password")
    if not user.is_active:
        raise Unauthorized("This account is disabled")
    if account_type == "brand":
        authorized = user.account_type == "brand" or user.role == "seller"
    else:
        has_profile = db.query(CreatorProfile.id).filter(CreatorProfile.user_id == user.id).first()
        authorized = (
            user.account_type == "creator"
            or (user.account_type != "brand" and has_profile is not None)
        )
    if not authorized:
        raise Unauthorized(f"This account is not registered for the {account_type.title()} workspace")
    user.last_login_at = utcnow()
    db.commit()
    csrf = _set_auth(response, user)
    return AuthOut(user=UserOut.model_validate(user), csrf_token=csrf)


@router.post("/brand/login", response_model=AuthOut)
def login_brand(
    payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)
):
    return _workspace_login(payload, request, response, db, "brand")


@router.post("/creator/login", response_model=AuthOut)
def login_creator(
    payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)
):
    return _workspace_login(payload, request, response, db, "creator")


@router.post("/password-reset/request")
def request_password_reset(
    payload: PasswordResetRequestIn,
    request: Request,
    db: Session = Depends(get_db),
):
    from app.core.rate_limit import limit_auth
    from app.core.utils import utcnow

    limit_auth(request)
    if not settings.smtp_host:
        raise AppError(503, "email_unavailable", "Password recovery email is not configured")
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not user.is_active:
        return {"message": "If the account exists, password recovery instructions have been sent."}

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": utcnow()})
    db.add(PasswordResetToken(
        token_hash=token_hash,
        user_id=user.id,
        expires_at=utcnow() + timedelta(minutes=30),
    ))
    db.commit()

    reset_url = (
        f"{settings.creator_frontend_url.rstrip('/')}/auth/reset?token={quote(token)}"
    )
    message = EmailMessage()
    message["Subject"] = "Reset your MinuteWay password"
    message["From"] = settings.smtp_from
    message["To"] = user.email
    message.set_content(
        f"Use this link within 30 minutes to reset your MinuteWay password:\n\n{reset_url}\n"
    )
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        db.query(PasswordResetToken).filter(
            PasswordResetToken.token_hash == token_hash
        ).delete()
        db.commit()
        raise AppError(503, "email_delivery_failed", "Could not deliver password recovery email") from exc
    return {"message": "If the account exists, password recovery instructions have been sent."}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirmIn, db: Session = Depends(get_db)):
    from app.core.utils import utcnow

    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    token_row = db.get(PasswordResetToken, token_hash)
    now = utcnow()
    expires_at = token_row.expires_at if token_row else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not token_row or token_row.used_at or not expires_at or expires_at <= now:
        raise Unauthorized("Password reset link is invalid or expired")
    user = db.get(User, token_row.user_id)
    if not user or not user.is_active:
        raise Unauthorized("Password reset link is invalid or expired")
    user.password_hash = hash_password(payload.new_password)
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now})
    audit.record(db, user, "auth.password_reset", "user", user.id)
    db.commit()
    return {"message": "Password updated. You can now sign in."}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(settings.cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    return {"message": "Signed out"}


@router.get("/me")
def me(user: CurrentUser, db: Session = Depends(get_db)):
    seller = db.query(Seller).filter(Seller.user_id == user.id).first()
    from app.schemas.models import SellerCard

    return {
        "user": UserOut.model_validate(user),
        "seller": SellerCard.model_validate(seller) if seller else None,
        "csrf_token": None,
    }


@router.patch("/me", response_model=UserOut)
def update_me(payload: UpdateMeIn, user: CurrentUser, db: Session = Depends(get_db)):
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/change-password")
def change_password(payload: ChangePasswordIn, user: CurrentUser, db: Session = Depends(get_db)):
    if not verify_password(user.password_hash, payload.current_password):
        raise Unauthorized("Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    audit.record(db, user, "auth.password_changed", "user", user.id)
    db.commit()
    return {"message": "Password updated"}
