import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentAdmin, CurrentUser, OptionalUser
from app.core.errors import Conflict, Forbidden, NotFound, ValidationError
from app.core.utils import new_id, utcnow
from app.models import (
    CreatorBlock,
    CreatorComment,
    CreatorContentReport,
    CreatorFollow,
    CreatorMetricSnapshot,
    CreatorModerationAppeal,
    CreatorPost,
    CreatorPostLike,
    CreatorProfile,
    CreatorSocialConnection,
    User,
)
from app.schemas.models import (
    CreatorAnalyticsSharingIn,
    CreatorAppealIn,
    CreatorCommentIn,
    CreatorPostIn,
    CreatorReportIn,
)
from app.services import audit
from app.services import creator_media
from app.services.creator_social_oauth import (
    PROVIDER,
    SocialProviderError,
    configured as oauth_configured,
    consume_state,
    exchange_code,
    refresh_connection,
    save_connection,
    start_authorization,
    INSIGHTS_SCOPE,
    sync_creator_insights,
)

router = APIRouter(tags=["creator social"])


def _as_utc(value):
    return value.replace(tzinfo=utcnow().tzinfo) if value.tzinfo is None else value


def _creator_profile(db: Session, user: User) -> CreatorProfile:
    if user.role in ("admin", "developer"):
        raise Forbidden("Creator social features are not available to this account")
    if user.account_type == "brand" and user.role != "seller":
        raise Forbidden("Brand accounts cannot access Creator social features")
    profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).first()
    if not profile:
        raise NotFound("Create a creator profile first")
    return profile


def _post_data(post: CreatorPost, profile: CreatorProfile) -> dict:
    return {
        "id": post.id,
        "creator_id": profile.id,
        "creator_name": profile.display_name,
        "category": profile.category,
        "content_type": post.content_type,
        "media_url": (
            f"/api/v1/public/creator-posts/{post.id}/media"
            if post.media_storage_key else post.media_url
        ),
        "media_content_type": post.media_content_type,
        "caption": post.caption,
        "visibility": post.visibility,
        "status": post.status,
        "moderation_note": post.moderation_note,
        "expires_at": post.expires_at,
        "created_at": post.created_at,
        "like_count": 0,
        "comment_count": 0,
        "creator_profile_url": f"/creators/{profile.id}",
    }


def _blocked(db: Session, first_user_id: str | None, second_user_id: str) -> bool:
    if not first_user_id or first_user_id == second_user_id:
        return False
    return db.query(CreatorBlock.id).filter(or_(
        and_(
            CreatorBlock.blocker_user_id == first_user_id,
            CreatorBlock.blocked_user_id == second_user_id,
        ),
        and_(
            CreatorBlock.blocker_user_id == second_user_id,
            CreatorBlock.blocked_user_id == first_user_id,
        ),
    )).first() is not None


def _can_view(db: Session, post: CreatorPost, profile: CreatorProfile, user: User | None) -> bool:
    if user and profile.user_id == user.id:
        return post.status != "archived"
    if post.status != "approved" or not profile.is_discoverable:
        return False
    if post.expires_at:
        expiry = post.expires_at
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=utcnow().tzinfo)
        if expiry <= utcnow():
            return False
    if _blocked(db, user.id if user else None, profile.user_id):
        return False
    if post.visibility == "public":
        return True
    if post.visibility == "followers" and user:
        return db.query(CreatorFollow.id).filter(
            CreatorFollow.follower_user_id == user.id,
            CreatorFollow.creator_id == profile.id,
        ).first() is not None
    return False


def _post_counts(db: Session, post: CreatorPost, viewer: User | None) -> tuple[int, int, bool]:
    likes = db.query(CreatorPostLike).filter(CreatorPostLike.post_id == post.id).count()
    comments = db.query(CreatorComment).filter(
        CreatorComment.post_id == post.id, CreatorComment.status == "approved"
    ).count()
    liked = bool(viewer and db.query(CreatorPostLike.id).filter(
        CreatorPostLike.post_id == post.id, CreatorPostLike.user_id == viewer.id
    ).first())
    return likes, comments, liked


def _visible_post(db: Session, post_id: str, user: User | None) -> tuple[CreatorPost, CreatorProfile]:
    post = db.get(CreatorPost, post_id)
    profile = db.get(CreatorProfile, post.creator_id) if post else None
    if not post or not profile or not _can_view(db, post, profile, user):
        raise NotFound("Creator post not found")
    return post, profile


def _with_counts(db: Session, post: CreatorPost, profile: CreatorProfile, viewer: User | None) -> dict:
    data = _post_data(post, profile)
    data["like_count"], data["comment_count"], data["liked"] = _post_counts(db, post, viewer)
    return data


def _create_post(
    db: Session,
    user: User,
    profile: CreatorProfile,
    content_type: str,
    caption: str,
    visibility: str,
    media_url: str = "",
    storage_key: str | None = None,
    media_content_type: str = "",
    media_size_bytes: int | None = None,
) -> CreatorPost:
    if not media_url and not storage_key:
        raise ValidationError("Upload media or provide an HTTPS media URL")
    post = CreatorPost(
        id=new_id(),
        creator_id=profile.id,
        content_type=content_type,
        media_url=media_url,
        media_storage_key=storage_key,
        media_content_type=media_content_type,
        media_size_bytes=media_size_bytes,
        caption=caption.strip(),
        visibility=visibility,
        status="pending_review",
        expires_at=None,
    )
    db.add(post)
    audit.record(db, user, "creator.post_submitted", "creator_post", post.id)
    db.commit()
    db.refresh(post)
    return post


@router.get("/creator/posts")
def creator_posts(user: CurrentUser, db: Session = Depends(get_db)):
    profile = _creator_profile(db, user)
    posts = (
        db.query(CreatorPost)
        .filter(CreatorPost.creator_id == profile.id, CreatorPost.status != "archived")
        .order_by(CreatorPost.created_at.desc())
        .all()
    )
    return [_post_data(post, profile) for post in posts]


@router.post("/creator/posts", status_code=201)
def submit_creator_post(
    payload: CreatorPostIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    post = _create_post(
        db, user, profile, payload.content_type, payload.caption,
        payload.visibility, media_url=payload.media_url,
    )
    return _post_data(post, profile)


@router.post("/creator/posts/upload", status_code=201)
def upload_creator_post(
    user: CurrentUser,
    db: Session = Depends(get_db),
    content_type: str = Form(..., pattern="^(post|reel|story)$"),
    caption: str = Form(default="", max_length=3000),
    visibility: str = Form(default="public", pattern="^(public|followers|private)$"),
    file: UploadFile = File(...),
):
    profile = _creator_profile(db, user)
    data, media_type, extension = creator_media.read_upload(file)
    if content_type == "reel" and not media_type.startswith("video/"):
        raise ValidationError("Reels must be uploaded as a video")
    storage_key = creator_media.save_media(profile.id, data, media_type, extension)
    created = False
    try:
        post = _create_post(
            db, user, profile, content_type, caption, visibility,
            storage_key=storage_key, media_content_type=media_type, media_size_bytes=len(data),
        )
        created = True
    finally:
        if not created:
            creator_media.remove_media(storage_key)
    return _post_data(post, profile)


@router.delete("/creator/posts/{post_id}")
def archive_creator_post(
    post_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    post = db.get(CreatorPost, post_id)
    if not post or post.creator_id != profile.id:
        raise NotFound("Creator post not found")
    if post.media_storage_key:
        creator_media.remove_media(post.media_storage_key)
        post.media_storage_key = None
        post.media_size_bytes = None
    post.status = "archived"
    audit.record(db, user, "creator.post_archived", "creator_post", post.id)
    db.commit()
    return {"message": "Post archived"}


@router.get("/public/creator-posts")
def public_creator_feed(
    user: OptionalUser,
    db: Session = Depends(get_db),
    content_type: str | None = Query(default=None, pattern="^(post|reel|story)$"),
    limit: int = Query(default=20, ge=1, le=50),
):
    query = (
        db.query(CreatorPost, CreatorProfile)
        .join(CreatorProfile, CreatorProfile.id == CreatorPost.creator_id)
        .filter(
            CreatorPost.status == "approved",
            CreatorProfile.status == "active",
            CreatorProfile.is_discoverable.is_(True),
            CreatorPost.visibility.in_(("public", "followers")),
            or_(CreatorPost.expires_at.is_(None), CreatorPost.expires_at > utcnow()),
        )
    )
    if content_type:
        query = query.filter(CreatorPost.content_type == content_type)
    rows = query.order_by(CreatorPost.created_at.desc()).limit(limit).all()
    return [
        _with_counts(db, post, profile, user)
        for post, profile in rows
        if _can_view(db, post, profile, user)
    ]


@router.get("/public/creator-profiles")
def public_creator_profiles(
    user: OptionalUser,
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=120),
    location: str | None = Query(default=None, max_length=100),
    platform: str | None = Query(default=None, pattern="^(instagram|youtube|tiktok|facebook|other)$"),
    limit: int = Query(default=20, ge=1, le=50),
):
    query = db.query(CreatorProfile).filter(
        CreatorProfile.status == "active",
    )
    if not user:
        query = query.filter(CreatorProfile.is_discoverable.is_(True))
    else:
        query = query.filter(or_(
            CreatorProfile.is_discoverable.is_(True),
            CreatorProfile.user_id == user.id,
        ))
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(or_(
            CreatorProfile.display_name.ilike(term),
            CreatorProfile.username.ilike(term),
            CreatorProfile.bio.ilike(term),
        ))
    if category:
        query = query.filter(CreatorProfile.category.ilike(f"%{category.strip()}%"))
    if location:
        query = query.filter(CreatorProfile.location.ilike(f"%{location.strip()}%"))
    rows = query.order_by(CreatorProfile.updated_at.desc()).limit(limit).all()
    result = []
    for profile in rows:
        platforms = profile.platforms or []
        if platform and not any(item.get("platform") == platform for item in platforms):
            continue
        result.append({
            "id": profile.id,
            "display_name": profile.display_name,
            "username": profile.username,
            "bio": profile.bio,
            "category": profile.category,
            "location": profile.location,
            "portfolio_url": profile.portfolio_url,
            "platforms": platforms,
            "audience_source": profile.audience_source,
        })
    return result


@router.get("/public/creator-profiles/{profile_id}")
def public_creator_profile(
    profile_id: str,
    user: OptionalUser,
    db: Session = Depends(get_db),
):
    profile = db.get(CreatorProfile, profile_id)
    if (
        not profile
        or profile.status != "active"
        or (not profile.is_discoverable and (not user or profile.user_id != user.id))
        or _blocked(db, user.id if user else None, profile.user_id)
    ):
        raise NotFound("Creator profile not found")
    posts = db.query(CreatorPost).filter(
        CreatorPost.creator_id == profile.id,
        CreatorPost.status == "approved",
        CreatorPost.visibility.in_(("public", "followers")),
    ).order_by(CreatorPost.created_at.desc()).limit(50).all()
    return {
        "id": profile.id,
        "display_name": profile.display_name,
        "username": profile.username,
        "bio": profile.bio,
        "category": profile.category,
        "location": profile.location,
        "portfolio_url": profile.portfolio_url,
        "platforms": profile.platforms or [],
        "audience_data": profile.audience_data or {},
        "audience_source": profile.audience_source,
        "is_discoverable": profile.is_discoverable,
        "followers_count": db.query(CreatorFollow.id).filter(CreatorFollow.creator_id == profile.id).count(),
        "is_owner": bool(user and user.id == profile.user_id),
        "following": bool(user and db.query(CreatorFollow.id).filter(
            CreatorFollow.follower_user_id == user.id,
            CreatorFollow.creator_id == profile.id,
        ).first()),
        "posts": [
            _with_counts(db, post, profile, user)
            for post in posts
            if _can_view(db, post, profile, user)
        ],
    }


def _media_response(post: CreatorPost, request: Request) -> Response:
    if not post.media_storage_key or not post.media_content_type:
        raise NotFound("Uploaded media not found")
    total = creator_media.media_size(post.media_storage_key)
    start, end = 0, total - 1
    status_code = 200
    range_header = request.headers.get("range")
    if range_header:
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
        if not match or (not match.group(1) and not match.group(2)):
            return Response(status_code=416, headers={"Content-Range": f"bytes */{total}"})
        if match.group(1):
            start = int(match.group(1))
            end = min(int(match.group(2)) if match.group(2) else total - 1, total - 1)
        else:
            suffix_length = int(match.group(2))
            start = max(total - suffix_length, 0)
        if start >= total or end < start:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{total}"})
        status_code = 206
    body = creator_media.read_media(post.media_storage_key, start, end - start + 1)
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(len(body)),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
    }
    if status_code == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"
    return Response(content=body, status_code=status_code, media_type=post.media_content_type, headers=headers)


@router.get("/creator/posts/{post_id}/media")
def owner_creator_media(
    post_id: str,
    request: Request,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    post, _profile = _visible_post(db, post_id, user)
    return _media_response(post, request)


@router.get("/public/creator-posts/{post_id}/media")
def public_creator_media(
    post_id: str,
    request: Request,
    user: OptionalUser,
    db: Session = Depends(get_db),
):
    post, _profile = _visible_post(db, post_id, user)
    return _media_response(post, request)


@router.get("/admin/creator-posts/{post_id}/media")
def admin_creator_media(
    post_id: str,
    request: Request,
    _admin: CurrentAdmin,
    db: Session = Depends(get_db),
):
    post = db.get(CreatorPost, post_id)
    if not post:
        raise NotFound("Creator post not found")
    return _media_response(post, request)


@router.get("/creator/posts/{post_id}/comments")
def creator_post_comments(
    post_id: str,
    user: OptionalUser,
    db: Session = Depends(get_db),
):
    post, profile = _visible_post(db, post_id, user)
    query = db.query(CreatorComment, User).join(User, User.id == CreatorComment.user_id).filter(
        CreatorComment.post_id == post.id,
    )
    if not user or profile.user_id != user.id:
        query = query.filter(CreatorComment.status == "approved")
    rows = query.order_by(CreatorComment.created_at.asc()).limit(100).all()
    return [{
        "id": comment.id,
        "display_name": commenter.name,
        "body": comment.body,
        "status": comment.status,
        "created_at": comment.created_at,
    } for comment, commenter in rows if not _blocked(db, user.id if user else None, commenter.id)]


@router.post("/creator/posts/{post_id}/comments", status_code=201)
def create_creator_comment(
    post_id: str,
    payload: CreatorCommentIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    post, profile = _visible_post(db, post_id, user)
    if profile.user_id == user.id or _blocked(db, user.id, profile.user_id):
        raise Forbidden("Comments are not available for this creator")
    comment = CreatorComment(
        id=new_id(),
        post_id=post.id,
        user_id=user.id,
        body=payload.body.strip(),
        status="pending_review",
    )
    db.add(comment)
    audit.record(db, user, "creator.comment_submitted", "creator_comment", comment.id)
    db.commit()
    return {"id": comment.id, "status": comment.status}


@router.post("/creator/posts/{post_id}/like")
def like_creator_post(post_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    post, profile = _visible_post(db, post_id, user)
    if _blocked(db, user.id, profile.user_id):
        raise Forbidden("This creator is not available")
    like = db.query(CreatorPostLike).filter(
        CreatorPostLike.user_id == user.id, CreatorPostLike.post_id == post.id
    ).first()
    if not like:
        db.add(CreatorPostLike(id=new_id(), user_id=user.id, post_id=post.id))
        db.commit()
    return {"liked": True, "like_count": db.query(CreatorPostLike.id).filter(CreatorPostLike.post_id == post.id).count()}


@router.delete("/creator/posts/{post_id}/like")
def unlike_creator_post(post_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    if not db.get(CreatorPost, post_id):
        raise NotFound("Creator post not found")
    db.query(CreatorPostLike).filter(
        CreatorPostLike.user_id == user.id, CreatorPostLike.post_id == post_id
    ).delete(synchronize_session=False)
    db.commit()
    return {"liked": False, "like_count": db.query(CreatorPostLike.id).filter(CreatorPostLike.post_id == post_id).count()}


@router.post("/creator/profiles/{profile_id}/follow")
def follow_creator(profile_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    profile = db.get(CreatorProfile, profile_id)
    if not profile or profile.user_id == user.id or not profile.is_discoverable:
        raise NotFound("Creator profile not found")
    if _blocked(db, user.id, profile.user_id):
        raise NotFound("Creator profile not found")
    existing = db.query(CreatorFollow).filter(
        CreatorFollow.follower_user_id == user.id, CreatorFollow.creator_id == profile.id
    ).first()
    if not existing:
        db.add(CreatorFollow(id=new_id(), follower_user_id=user.id, creator_id=profile.id))
        db.commit()
    return {"following": True}


@router.delete("/creator/profiles/{profile_id}/follow")
def unfollow_creator(profile_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    profile = db.get(CreatorProfile, profile_id)
    if not profile or profile.user_id == user.id:
        raise NotFound("Creator profile not found")
    db.query(CreatorFollow).filter(
        CreatorFollow.follower_user_id == user.id, CreatorFollow.creator_id == profile.id
    ).delete(synchronize_session=False)
    db.commit()
    return {"following": False}


@router.post("/creator/profiles/{profile_id}/block")
def block_creator(profile_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    profile = db.get(CreatorProfile, profile_id)
    if not profile or profile.user_id == user.id:
        raise NotFound("Creator profile not found")
    existing = db.query(CreatorBlock).filter(
        CreatorBlock.blocker_user_id == user.id,
        CreatorBlock.blocked_user_id == profile.user_id,
    ).first()
    if not existing:
        db.add(CreatorBlock(
            id=new_id(), blocker_user_id=user.id, blocked_user_id=profile.user_id
        ))
        db.query(CreatorFollow).filter(
            CreatorFollow.follower_user_id == user.id,
            CreatorFollow.creator_id == profile.id,
        ).delete(synchronize_session=False)
        own_profile = db.query(CreatorProfile).filter(CreatorProfile.user_id == user.id).first()
        if own_profile:
            db.query(CreatorFollow).filter(
                CreatorFollow.follower_user_id == profile.user_id,
                CreatorFollow.creator_id == own_profile.id,
            ).delete(synchronize_session=False)
        db.commit()
    return {"blocked": True}


@router.delete("/creator/profiles/{profile_id}/block")
def unblock_creator(profile_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    profile = db.get(CreatorProfile, profile_id)
    if not profile:
        raise NotFound("Creator profile not found")
    db.query(CreatorBlock).filter(
        CreatorBlock.blocker_user_id == user.id,
        CreatorBlock.blocked_user_id == profile.user_id,
    ).delete(synchronize_session=False)
    db.commit()
    return {"blocked": False}


@router.post("/creator/posts/{post_id}/report", status_code=201)
def report_creator_post(
    post_id: str,
    payload: CreatorReportIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    post, profile = _visible_post(db, post_id, user)
    if profile.user_id == user.id:
        raise Forbidden("You cannot report your own content")
    existing = db.query(CreatorContentReport).filter(
        CreatorContentReport.reporter_user_id == user.id,
        CreatorContentReport.post_id == post.id,
    ).first()
    if existing:
        raise Conflict("You have already reported this content")
    report = CreatorContentReport(
        id=new_id(), reporter_user_id=user.id, post_id=post.id,
        reason=payload.reason, details=payload.details.strip(), status="open",
    )
    db.add(report)
    audit.record(db, user, "creator.content_reported", "creator_content_report", report.id)
    db.commit()
    return {"id": report.id, "status": report.status}


@router.post("/creator/posts/{post_id}/appeals", status_code=201)
def appeal_creator_post(
    post_id: str,
    payload: CreatorAppealIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    post = db.get(CreatorPost, post_id)
    if not post or post.creator_id != profile.id or post.status != "rejected":
        raise NotFound("Appealable creator post not found")
    active = db.query(CreatorModerationAppeal).filter(
        CreatorModerationAppeal.post_id == post.id,
        CreatorModerationAppeal.status == "pending",
    ).first()
    if active:
        raise Conflict("An appeal is already pending for this content")
    appeal = CreatorModerationAppeal(
        id=new_id(), post_id=post.id, creator_id=profile.id,
        message=payload.message.strip(), status="pending",
    )
    db.add(appeal)
    audit.record(db, user, "creator.moderation_appealed", "creator_moderation_appeal", appeal.id)
    db.commit()
    return {"id": appeal.id, "status": appeal.status}


@router.get("/creator/social/accounts")
def social_accounts(user: CurrentUser, db: Session = Depends(get_db)):
    _creator_profile(db, user)
    rows = db.query(CreatorSocialConnection).filter(
        CreatorSocialConnection.user_id == user.id,
    ).order_by(CreatorSocialConnection.connected_at.desc()).all()
    return [{
        "id": row.id,
        "provider": row.provider,
        "username": row.username,
        "scopes": row.scopes,
        "status": "expired" if row.expires_at and _as_utc(row.expires_at) <= utcnow() else row.status,
        "last_error_code": row.last_error_code,
        "last_synced_at": row.last_synced_at,
        "last_sync_status": row.last_sync_status,
        "last_sync_error": row.last_sync_error,
        "expires_at": row.expires_at,
        "connected_at": row.connected_at,
    } for row in rows]


def _creator_metric_rows(db: Session, profile_id: str) -> list[dict]:
    rows = db.query(CreatorMetricSnapshot).filter(
        CreatorMetricSnapshot.creator_profile_id == profile_id,
    ).order_by(CreatorMetricSnapshot.captured_at.desc()).all()
    latest = {}
    for row in rows:
        latest.setdefault(row.metric, {
            "metric": row.metric,
            "value": row.value,
            "source": row.source,
            "captured_at": row.captured_at,
        })
    return list(latest.values())


@router.get("/creator/analytics")
def creator_analytics(user: CurrentUser, db: Session = Depends(get_db)):
    profile = _creator_profile(db, user)
    return {
        "sharing_enabled": profile.analytics_sharing_enabled,
        "sharing_updated_at": profile.analytics_sharing_updated_at,
        "metrics": _creator_metric_rows(db, profile.id),
    }


@router.put("/creator/analytics-sharing")
def update_creator_analytics_sharing(
    payload: CreatorAnalyticsSharingIn,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    profile.analytics_sharing_enabled = payload.enabled
    profile.analytics_sharing_updated_at = utcnow()
    audit.record(
        db, user,
        "creator.analytics_sharing_enabled" if payload.enabled else "creator.analytics_sharing_disabled",
        "creator_profile",
        profile.id,
    )
    db.commit()
    return {
        "sharing_enabled": profile.analytics_sharing_enabled,
        "sharing_updated_at": profile.analytics_sharing_updated_at,
    }


@router.post("/creator/social/accounts/{connection_id}/sync")
def sync_social_account_insights(
    connection_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    profile = _creator_profile(db, user)
    connection = db.get(CreatorSocialConnection, connection_id)
    if not connection or connection.user_id != user.id:
        raise NotFound("Social account connection not found")
    if connection.provider != PROVIDER:
        raise ValidationError("This social provider does not support analytics sync")
    if connection.status != "connected":
        raise Conflict("Reconnect the social account before syncing analytics")
    if INSIGHTS_SCOPE not in (connection.scopes or []):
        raise Forbidden("The Instagram insights permission was not granted")
    try:
        count, captured_at = sync_creator_insights(db, connection, profile)
    except SocialProviderError as exc:
        connection.last_synced_at = utcnow()
        connection.last_sync_status = "error"
        connection.last_sync_error = str(exc)[:80]
        db.commit()
        if str(exc) == "reconnect_required":
            raise Conflict("Reconnect the Instagram account before syncing analytics") from exc
        if str(exc) == "provider_not_configured":
            raise HTTPException(status_code=503, detail="Instagram analytics is not configured") from exc
        raise HTTPException(status_code=502, detail="Instagram analytics sync failed") from exc
    connection.last_synced_at = captured_at
    connection.last_sync_status = "success"
    connection.last_sync_error = ""
    audit.record(db, user, "creator.analytics_synced", "creator_social_connection", connection.id)
    db.commit()
    return {"status": "success", "metrics_updated": count, "captured_at": captured_at}


@router.get("/creator/blocks")
def creator_blocks(user: CurrentUser, db: Session = Depends(get_db)):
    rows = db.query(CreatorBlock, User).join(
        User, User.id == CreatorBlock.blocked_user_id
    ).filter(CreatorBlock.blocker_user_id == user.id).order_by(CreatorBlock.created_at.desc()).all()
    return [{"user_id": blocked.id, "name": blocked.name} for _block, blocked in rows]


@router.delete("/creator/blocks/{blocked_user_id}")
def unblock_user(blocked_user_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    db.query(CreatorBlock).filter(
        CreatorBlock.blocker_user_id == user.id,
        CreatorBlock.blocked_user_id == blocked_user_id,
    ).delete(synchronize_session=False)
    db.commit()
    return {"blocked": False}


@router.post("/creator/social/instagram/start")
def instagram_oauth_start(user: CurrentUser, db: Session = Depends(get_db)):
    _creator_profile(db, user)
    if not oauth_configured():
        raise HTTPException(status_code=503, detail="Official Instagram OAuth and KMS are not configured")
    return {"authorization_url": start_authorization(db, user.id)}


def _oauth_redirect(status: str) -> RedirectResponse:
    return RedirectResponse(
        url=f"{settings.creator_frontend_url.rstrip('/')}/creator?social={status}",
        status_code=303,
    )


@router.get("/creator/social/instagram/callback")
def instagram_oauth_callback(
    state: str,
    db: Session = Depends(get_db),
    code: str | None = None,
    error: str | None = None,
):
    user_id = consume_state(db, state)
    if not user_id:
        return _oauth_redirect("invalid_state")
    if error or not code:
        return _oauth_redirect("cancelled")
    try:
        token, external_id, username, scopes, expires_in = exchange_code(code)
        save_connection(db, user_id, token, external_id, username, scopes, expires_in)
    except (SocialProviderError, httpx.HTTPError):
        existing = db.query(CreatorSocialConnection).filter(
            CreatorSocialConnection.user_id == user_id,
            CreatorSocialConnection.provider == PROVIDER,
        ).first()
        if existing:
            existing.status = "error"
            existing.last_error_code = "provider_or_encryption_error"
            db.commit()
        return _oauth_redirect("error")
    return _oauth_redirect("connected" if "instagram_business_basic" in scopes else "limited_permissions")


@router.delete("/creator/social/accounts/{connection_id}")
def disconnect_social_account(
    connection_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    connection = db.get(CreatorSocialConnection, connection_id)
    if not connection or connection.user_id != user.id:
        raise NotFound("Social account connection not found")
    connection.status = "disconnected"
    connection.token_ciphertext = ""
    connection.last_error_code = ""
    db.commit()
    audit.record(db, user, "creator.social_disconnected", "creator_social_connection", connection.id)
    db.commit()
    return {"status": connection.status}


@router.post("/creator/social/accounts/{connection_id}/refresh")
def refresh_social_account(
    connection_id: str,
    user: CurrentUser,
    db: Session = Depends(get_db),
):
    connection = db.get(CreatorSocialConnection, connection_id)
    if not connection or connection.user_id != user.id:
        raise NotFound("Social account connection not found")
    if connection.provider != PROVIDER or not oauth_configured():
        raise HTTPException(status_code=503, detail="Official Instagram refresh is not configured")
    try:
        refresh_connection(db, connection)
    except (SocialProviderError, httpx.HTTPError):
        connection.status = "error"
        connection.last_error_code = "refresh_failed"
        db.commit()
        raise HTTPException(status_code=502, detail="Instagram account refresh failed; reconnect the account")
    audit.record(db, user, "creator.social_refreshed", "creator_social_connection", connection.id)
    db.commit()
    return {"status": connection.status, "expires_at": connection.expires_at}
