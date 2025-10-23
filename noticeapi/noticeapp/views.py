import json
import os
import secrets
import time
from datetime import datetime, timedelta, timezone as dt_timezone
import re

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse, HttpRequest
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

# Google OAuth imports
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
import jwt

def _success(message: str, **extra):
    payload = {'status': 'success', 'message': message}
    payload.update(extra)
    return JsonResponse(payload)


def _error(message: str, status: int = 400, **extra):
    payload = {'status': 'error', 'message': message}
    payload.update(extra)
    return JsonResponse(payload, status=status)


def health(request: HttpRequest):
    return _success('ok', time=int(datetime.now(dt_timezone.utc).timestamp()))

from .models import NoticeUser, EmailVerification, Listing, Like, Comment, Device
from .models import Notification, AppConfig, PremiumListing, Rating, Ad, AdConfig, TrendingListing, AppUpdate, PackagePlan, PrivacyComplaint, TesterFeedback
from .models import UserListing, UserListingMedia, UserCategory
from .forms import TesterFeedbackForm
from .models import ListingOwner, ListingPackage, ListingPayment
from . import paynow_utils

try:
    import jwt
except Exception:  # pragma: no cover
    jwt = None


def _json(request: HttpRequest):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return {}
def _remove_emojis(text: str) -> str:
    """Remove emoji and non-BMP characters robustly across builds."""
    try:
        emoji_ranges = (
            "\U0001F1E0-\U0001F1FF"  # Flags
            "\U0001F300-\U0001F5FF"  # Symbols & pictographs
            "\U0001F600-\U0001F64F"  # Emoticons
            "\U0001F680-\U0001F6FF"  # Transport & map
            "\U0001F700-\U0001F77F"  # Alchemical
            "\U0001F780-\U0001F7FF"  # Geometric ext
            "\U0001F800-\U0001F8FF"  # Supplemental arrows-C
            "\U0001F900-\U0001F9FF"  # Supplemental symbols & pictographs
            "\U0001FA00-\U0001FA6F"  # Chess etc
            "\U0001FA70-\U0001FAFF"  # Symbols & pictographs ext-A
            "\U00002700-\U000027BF"  # Dingbats
            "\U00002600-\U000026FF"  # Misc symbols
            "\U0000FE00-\U0000FE0F"  # Variation Selectors
            "\U000024C2-\U0001F251"  # Enclosed characters
        )
        pattern = f"[{emoji_ranges}]"
        text = re.sub(pattern, '', text)
        # Remove any remaining non-BMP chars
        text = re.sub(r"[\U00010000-\U0010FFFF]", '', text)
        return text
    except re.error:
        # Fallback for narrow builds: remove surrogate pairs
        return re.sub(r"[\ud800-\udfff]", '', text)

def _sanitize_text(original: str, fallback_if_empty: str = '') -> str:
    """Preserve emojis; strip control chars and trim. If empty but original had content, use fallback."""
    if original is None:
        return ''
    text = str(original)
    # Remove control characters except common whitespace, but keep all valid Unicode (including emojis)
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", '', text)
    text = text.strip()
    if not text and str(original).strip():
        text = fallback_if_empty
    return text



def _issue_jwt(user: NoticeUser) -> str:
    assert settings.SECRET_KEY, 'SECRET_KEY required'
    payload = {
        'user_id': user.id,
        'email': user.email,
        'exp': datetime.now(dt_timezone.utc) + timedelta(days=30),
        'iat': datetime.now(dt_timezone.utc),
        'typ': 'JWT',
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def _auth_user(request: HttpRequest) -> NoticeUser | None:
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return None
    token = auth.split(' ', 1)[1].strip()
    try:
        decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        user = NoticeUser.objects.filter(id=decoded.get('user_id')).first()
        return user
    except Exception:
        return None


def _hash_password(password: str) -> str:
    # Simple PBKDF2 fallback; can be replaced by argon2 if installed
    from django.contrib.auth.hashers import make_password
    return make_password(password)


def _check_password(password: str, hashed: str) -> bool:
    from django.contrib.auth.hashers import check_password
    return check_password(password, hashed)

# --- Guest helpers ---

def _guest_user(request: HttpRequest) -> NoticeUser | None:
    """Resolve or create a pseudo user for guest interactions using headers.
    Headers: X-Guest-Id, X-Guest-Name
    """
    guest_id = (request.headers.get('X-Guest-Id') or '').strip()
    guest_name = (request.headers.get('X-Guest-Name') or '').strip() or ''
    if not guest_id:
        return None
    email = f"guest-{guest_id}@guest.local"
    user = NoticeUser.objects.filter(email=email).first()
    if user:
        # Keep latest display name if changed
        if guest_name:
            safe_name = _sanitize_text(guest_name, fallback_if_empty='')[:120]
            if user.display_name != safe_name:
                user.display_name = safe_name
            try:
                user.save(update_fields=['display_name'])
            except Exception:
                pass
        return user
    # Create lightweight pseudo user
    try:
        # Generate friendly default like UserXYZ123 if none provided
        if not guest_name:
            suffix = str(guest_id)[-6:].upper().replace('-', '')
            guest_name = f"User{suffix}"
        safe_name = _sanitize_text(guest_name, fallback_if_empty=f"User{str(guest_id)[-6:].upper().replace('-', '')}")[:120]
        user = NoticeUser.objects.create(
            email=email,
            password_hash=_hash_password(secrets.token_hex(8)),
            display_name=safe_name
        )
        return user
    except Exception:
        return None


def _resolve_user(request: HttpRequest) -> NoticeUser | None:
    user = _auth_user(request)
    if user:
        return user
    return _guest_user(request)


@csrf_exempt
def register(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    display_name = _sanitize_text((data.get('displayName') or '').strip(), fallback_if_empty='')
    if not email or not password or not display_name:
        return _error('Missing fields')
    if NoticeUser.objects.filter(email=email).exists():
        return _error('Email already registered')
    NoticeUser.objects.create(email=email, password_hash=_hash_password(password), display_name=display_name)
    code = f"{secrets.randbelow(1000000):06d}"
    expires = timezone.now() + timedelta(minutes=15)
    EmailVerification.objects.create(email=email, code=code, purpose=EmailVerification.PURPOSE_VERIFY, expires_at=expires)
    try:
        send_mail('Your verification code', f'Your code is {code}', settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
    except Exception:
        pass
    return _success('Verification code sent')


@csrf_exempt
def verify_email(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    email = (data.get('email') or '').strip().lower()
    code = (data.get('code') or '').strip()
    v = EmailVerification.objects.filter(email=email, code=code, purpose=EmailVerification.PURPOSE_VERIFY, used_at__isnull=True).first()
    if not v or v.expires_at < timezone.now():
        return _error('Invalid or expired code')
    v.used_at = timezone.now()
    v.save(update_fields=['used_at'])
    user = NoticeUser.objects.filter(email=email).first()
    token = _issue_jwt(user)
    return _success('Verified', token=token, user={'id': user.id, 'email': user.email, 'displayName': user.display_name})


@csrf_exempt
def login_view(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    username = (data.get('username') or '').strip().lower()
    password = data.get('password') or ''
    user = NoticeUser.objects.filter(email=username).first()
    if not user or not _check_password(password, user.password_hash):
        return _error('Invalid credentials', 401)
    token = _issue_jwt(user)
    return _success('Logged in', token=token, user={'id': user.id, 'email': user.email, 'displayName': user.display_name})


@csrf_exempt
def request_reset(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    email = (data.get('email') or '').strip().lower()
    if not email:
        return _error('Missing email')
    code = f"{secrets.randbelow(1000000):06d}"
    expires = timezone.now() + timedelta(minutes=15)
    EmailVerification.objects.create(email=email, code=code, purpose=EmailVerification.PURPOSE_RESET, expires_at=expires)
    try:
        send_mail('Your reset code', f'Your code is {code}', settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
    except Exception:
        pass
    return _success('Reset code sent')


@csrf_exempt
def reset_password(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    email = (data.get('email') or '').strip().lower()
    code = (data.get('code') or '').strip()
    new_password = data.get('newPassword') or ''
    v = EmailVerification.objects.filter(email=email, code=code, purpose=EmailVerification.PURPOSE_RESET, used_at__isnull=True).first()
    if not v or v.expires_at < timezone.now():
        return _error('Invalid or expired code')
    v.used_at = timezone.now()
    v.save(update_fields=['used_at'])
    user = NoticeUser.objects.filter(email=email).first()
    if not user:
        return _error('Account not found', 404)
    user.password_hash = _hash_password(new_password)
    user.save(update_fields=['password_hash'])
    return _success('Password reset successful')


@csrf_exempt
def save_push_token(request: HttpRequest):
    user = _auth_user(request)
    if not user:
        return _error('Unauthorized', 401)
    data = _json(request)
    platform = data.get('platform')
    token = data.get('token')
    if not platform or not token:
        return _error('Missing fields')
    Device.objects.create(user=user, platform=platform, token=token)
    return _success('Push token saved')


@csrf_exempt
def me(request: HttpRequest):
    user = _auth_user(request)
    if not user:
        return _error('Unauthorized', 401)
    if request.method == 'GET':
        return _success('ok', user={'id': user.id, 'email': user.email, 'displayName': user.display_name, 'photoUrl': getattr(user, 'photo_url', None)})
    if request.method in ['POST', 'PATCH']:
        data = _json(request)
        display_name = _sanitize_text((data.get('displayName') or '').strip(), fallback_if_empty='')
        photo_url = (data.get('photoUrl') or '').strip()
        changed = False
        if display_name:
            user.display_name = display_name
            changed = True
        if photo_url:
            try:
                # Ensure model has field (added in migration)
                user.photo_url = photo_url
                changed = True
            except Exception:
                pass
        if changed:
            user.save()
        return _success('Profile updated', user={'id': user.id, 'email': user.email, 'displayName': user.display_name, 'photoUrl': getattr(user, 'photo_url', None)})
    return _error('Method not allowed', 405)


@csrf_exempt
def like_listing(request: HttpRequest, listing_id: int):
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    action = (data.get('action') or '').lower()
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    if action == 'like':
        Like.objects.get_or_create(listing=listing, user=user)
        liked = True
    elif action == 'unlike':
        Like.objects.filter(listing=listing, user=user).delete()
        liked = False
    else:
        return JsonResponse({'status': 'error', 'message': 'Invalid action'}, status=400)
    # Current totals (legacy manual likes included for UI like count)
    count_total = Like.objects.filter(listing=listing).count()
    total = count_total + (listing.manual_likes or 0)

    # Recompute last-24h trending snapshot for this listing (likes) and prune to top 10
    try:
        window_start = timezone.now() - timedelta(hours=24)
        likes_24h = Like.objects.filter(listing=listing, created_at__gte=window_start).count()
        if likes_24h > 0:
            tl, _ = TrendingListing.objects.get_or_create(listing=listing, kind=TrendingListing.KIND_LIKES)
            tl.score = likes_24h
            tl.save(update_fields=['score', 'updated_at'])
        else:
            # Remove from trending if no 24h activity
            TrendingListing.objects.filter(listing=listing, kind=TrendingListing.KIND_LIKES).delete()

        # Prune to top 10 by 24h score
        ids = list(TrendingListing.objects.filter(kind=TrendingListing.KIND_LIKES).order_by('-score', '-updated_at').values_list('id', flat=True)[10:])
        if ids:
            TrendingListing.objects.filter(id__in=ids).delete()
    except Exception:
        pass
    return JsonResponse({'status': 'success', 'liked': liked, 'likesCount': total})


def likes_count(request: HttpRequest, listing_id: int):
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    count = Like.objects.filter(listing=listing).count()
    total = count + (listing.manual_likes or 0)
    return JsonResponse({'status': 'success', 'likesCount': total})


def likes_me(request: HttpRequest, listing_id: int):
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    liked = Like.objects.filter(listing=listing, user=user).exists()
    return _success('ok', liked=liked)


@csrf_exempt
def comments_route(request: HttpRequest, listing_id: int):
    if request.method == 'POST':
        user = _resolve_user(request)
        if not user:
            return JsonResponse({'detail': 'Unauthorized'}, status=401)
        data = _json(request)
        text = _sanitize_text((data.get('text') or '').strip(), fallback_if_empty='[emoji]')
        if not text:
            return _error('Text required')
        listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
        try:
            c = Comment.objects.create(listing=listing, user=user, text=text)
        except Exception as e:
            # Surface DB encoding or other errors to the client for debugging
            return _error('Failed to add comment', 500, detail=str(e))
        # Recompute last-24h trending snapshot for this listing (comments) and prune to top 10
        try:
            window_start = timezone.now() - timedelta(hours=24)
            comments_24h = Comment.objects.filter(listing=listing, created_at__gte=window_start).count()
            if comments_24h > 0:
                tl, _ = TrendingListing.objects.get_or_create(listing=listing, kind=TrendingListing.KIND_COMMENTS)
                tl.score = comments_24h
                tl.save(update_fields=['score', 'updated_at'])
            else:
                TrendingListing.objects.filter(listing=listing, kind=TrendingListing.KIND_COMMENTS).delete()

            # Prune to top 10 by 24h score
            ids = list(TrendingListing.objects.filter(kind=TrendingListing.KIND_COMMENTS).order_by('-score', '-updated_at').values_list('id', flat=True)[10:])
            if ids:
                TrendingListing.objects.filter(id__in=ids).delete()
        except Exception:
            pass
        return _success('Comment added', comment={'id': c.id, 'text': c.text, 'user': {'id': user.id, 'displayName': user.display_name}, 'createdAt': c.created_at.isoformat()})
    else:
        # GET with optional cursor/limit
        cursor = request.GET.get('cursor')
        limit = min(int(request.GET.get('limit', '20') or 20), 100)
        listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
        qs = Comment.objects.filter(listing=listing).order_by('-id')
        if cursor:
            try:
                qs = qs.filter(id__lt=int(cursor))
            except Exception:
                pass
        items = list(qs.select_related('user')[:limit])
        next_cursor = items[-1].id if len(items) == limit else None
        return _success('Comments fetched', comments=[
            {'id': c.id, 'text': c.text, 'user': {'id': c.user.id, 'displayName': c.user.display_name}, 'createdAt': c.created_at.isoformat()}
        for c in items], nextCursor=next_cursor)


def comments_count(request: HttpRequest, listing_id: int):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    total = Comment.objects.filter(listing=listing).count()
    return _success('ok', count=total)


@csrf_exempt
def sync_listings(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    admin_key = request.headers.get('X-Admin-Key')
    expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
    if not expected or admin_key != expected:
        return _error('Forbidden', 403)

    added = 0
    updated = 0
    enriched = 0
    page = 1
    max_pages = 20
    base = 'https://noticeboard.co.zw/wp-json/wiloke/v2/list/listings'
    while page <= max_pages:
        resp = requests.get(base, params={'sortBy': 'date', 'page': page, 'postsPerPage': 50, 'site': 'default', 'lang': 'en'}, timeout=15)
        if resp.status_code != 200:
            break
        data = resp.json()
        items = data if isinstance(data, list) else data.get('data') or []
        if not items:
            break
        for item in items:
            listing_id = item.get('ID') or item.get('id') or item.get('listingId')
            if not listing_id:
                continue
            obj, created = Listing.objects.get_or_create(wp_listing_id=int(listing_id))
            obj.last_seen_at = timezone.now()
            # Basic fields if present
            obj.title = (item.get('post_title') or item.get('title') or obj.title or '')[:255]
            obj.post_type = (item.get('post_type') or item.get('postType') or obj.post_type or '')[:64]
            # Try address
            location = ''
            try:
                oaddr = item.get('oAddress') or item.get('address') or {}
                location = (oaddr.get('address') or oaddr.get('city') or '')
            except Exception:
                pass
            obj.location = location[:255]
            obj.tagline = (item.get('tagLine') or item.get('subtitle') or obj.tagline or '')[:255]
            # Save now; then enrich details
            obj.save()
            if created:
                added += 1
            else:
                updated += 1
            # Enrich detail and gallery
            try:
                detail = requests.get(f'https://noticeboard.co.zw/wp-json/wiloke/v2/listings/{listing_id}', params={'site': 'default', 'lang': 'en'}, timeout=15)
                if detail.status_code == 200:
                    dj = detail.json()
                    dd = dj.get('oResults') if isinstance(dj, dict) and 'oResults' in dj else dj
                    # Description HTML
                    html = ''
                    for key in ['header.post_content','header.post_excerpt','post_content','post_excerpt','excerpt','description','content']:
                        try:
                            parts = key.split('.')
                            v = dd
                            for p in parts:
                                v = v.get(p) if isinstance(v, dict) else None
                            if isinstance(v, str) and '<' in v and '>' in v:
                                html = v
                                break
                        except Exception:
                            pass
                    obj.description_html = html or obj.description_html or ''
                    # Plain text
                    try:
                        obj.description_text = re.sub('<[^<]+?>', '', obj.description_html)[:5000]
                    except Exception:
                        pass
                    # Phone/website
                    try:
                        obj.phone = (dd.get('header',{}).get('phone') or dd.get('phone') or obj.phone or '')[:64]
                        obj.website = (dd.get('header',{}).get('website') or obj.website or '')
                    except Exception:
                        pass
                    # Socials best-effort
                    try:
                        obj.socials_json = dd.get('oSocialNetworks') or obj.socials_json or {}
                    except Exception:
                        pass
                    # Gallery from footer/body/header
                    gallery = []
                    try:
                        footer = dd.get('footerCard') or []
                        for block in footer:
                            if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                                vals = block.get('value') or {}
                                if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                                    gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                                if isinstance(vals, list):
                                    gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
                        body = dd.get('bodyCard') or []
                        for block in body:
                            if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                                vals = block.get('value') or {}
                                if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                                    gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                                if isinstance(vals, list):
                                    gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
                        header_g = (dd.get('header') or {}).get('gallery') or []
                        if isinstance(header_g, list):
                            gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in header_g if isinstance(g, dict)]
                    except Exception:
                        pass
                    # fallback: WP media attachments
                    try:
                        mediaRes = requests.get(f'https://noticeboard.co.zw/wp-json/wp/v2/media', params={'parent': listing_id, '_fields': 'source_url', 'per_page': 50}, timeout=10)
                        if mediaRes.status_code == 200:
                            mj = mediaRes.json()
                            if isinstance(mj, list):
                                gallery += [m.get('source_url') for m in mj if isinstance(m, dict) and m.get('source_url')]
                    except Exception:
                        pass
                    # de-dupe
                    seen = set()
                    cleaned = []
                    for u in gallery:
                        if u and u not in seen:
                            seen.add(u)
                            cleaned.append(u)
                    if cleaned:
                        obj.gallery_json = cleaned
                    obj.last_detail_refreshed = timezone.now()
                    obj.save()
                    enriched += 1
            except Exception:
                pass
        page += 1

    return _success('Sync complete', added=added, updated=updated, enriched=enriched)


@csrf_exempt
def enrich_all_listings(request: HttpRequest):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    admin_key = request.headers.get('X-Admin-Key')
    expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
    if not expected or admin_key != expected:
        return _error('Forbidden', 403)
    count = 0
    for obj in Listing.objects.all().iterator():
        try:
            detail = requests.get(f'https://noticeboard.co.zw/wp-json/wiloke/v2/listings/{obj.wp_listing_id}', params={'site': 'default', 'lang': 'en'}, timeout=15)
            if detail.status_code != 200:
                continue
            dj = detail.json()
            dd = dj.get('oResults') if isinstance(dj, dict) and 'oResults' in dj else dj
            obj.title = (dd.get('postTitle') or dd.get('title') or obj.title or '')[:255]
            obj.post_type = (dd.get('post_type') or dd.get('postType') or obj.post_type or '')[:64]
            obj.tagline = (dd.get('header',{}).get('post_excerpt') or obj.tagline or '')[:255]
            # location
            try:
                oaddr = dd.get('oAddress') or {}
                obj.location = (oaddr.get('address') or obj.location or '')[:255]
            except Exception:
                pass
            # html/text
            html = ''
            for key in ['header.post_content','header.post_excerpt','post_content','post_excerpt','excerpt','description','content']:
                try:
                    parts = key.split('.')
                    v = dd
                    for p in parts:
                        v = v.get(p) if isinstance(v, dict) else None
                    if isinstance(v, str) and '<' in v and '>' in v:
                        html = v
                        break
                except Exception:
                    pass
            obj.description_html = html or obj.description_html or ''
            try:
                obj.description_text = re.sub('<[^<]+?>', '', obj.description_html)[:5000]
            except Exception:
                pass
            # contacts
            try:
                obj.phone = (dd.get('header',{}).get('phone') or dd.get('phone') or obj.phone or '')[:64]
                obj.website = (dd.get('header',{}).get('website') or obj.website or '')
            except Exception:
                pass
            # socials
            try:
                obj.socials_json = dd.get('oSocialNetworks') or obj.socials_json or {}
            except Exception:
                pass
            # gallery (same logic as above)
            gallery = []
            try:
                footer = dd.get('footerCard') or []
                for block in footer:
                    if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                        vals = block.get('value') or {}
                        if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                            gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                        if isinstance(vals, list):
                            gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
                body = dd.get('bodyCard') or []
                for block in body:
                    if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                        vals = block.get('value') or {}
                        if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                            gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                        if isinstance(vals, list):
                            gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
                header_g = (dd.get('header') or {}).get('gallery') or []
                if isinstance(header_g, list):
                    gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in header_g if isinstance(g, dict)]
            except Exception:
                pass
            try:
                mediaRes = requests.get(f'https://noticeboard.co.zw/wp-json/wp/v2/media', params={'parent': obj.wp_listing_id, '_fields': 'source_url', 'per_page': 50}, timeout=10)
                if mediaRes.status_code == 200:
                    mj = mediaRes.json()
                    if isinstance(mj, list):
                        gallery += [m.get('source_url') for m in mj if isinstance(m, dict) and m.get('source_url')]
            except Exception:
                pass
            seen = set()
            cleaned = []
            for u in gallery:
                if u and u not in seen:
                    seen.add(u)
                    cleaned.append(u)
            if cleaned:
                obj.gallery_json = cleaned
            obj.last_detail_refreshed = timezone.now()
            obj.save()
            count += 1
        except Exception:
            pass
    return _success('Enriched', updated=count)


@csrf_exempt
def admin_like_increment(request: HttpRequest, listing_id: int):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    admin_key = request.headers.get('X-Admin-Key')
    expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
    if not expected or admin_key != expected:
        return _error('Forbidden', 403)
    data = _json(request)
    amount = int(data.get('amount') or 1)
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    listing.manual_likes = max(0, (listing.manual_likes or 0) + amount)
    listing.save(update_fields=['manual_likes'])
    count = Like.objects.filter(listing=listing).count() + listing.manual_likes
    return _success('Manual likes updated', likesCount=count)


@csrf_exempt
def get_app_config(request: HttpRequest):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    cfg = AppConfig.objects.first()
    return _success('ok', config={
        'firebaseApiKey': cfg.firebase_api_key if cfg else None,
        'googleAuthClientId': cfg.google_auth_client_id if cfg else None,
        'googleMapsApiKey': cfg.google_maps_api_key if cfg else None,
    })


@csrf_exempt
def set_app_config(request: HttpRequest):
    # Admin-only setter
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    admin_key = request.headers.get('X-Admin-Key')
    expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
    if not expected or admin_key != expected:
        return _error('Forbidden', 403)
    data = _json(request)
    cfg = AppConfig.objects.first() or AppConfig()
    if 'firebaseApiKey' in data:
        cfg.firebase_api_key = data.get('firebaseApiKey')
    if 'googleAuthClientId' in data:
        cfg.google_auth_client_id = data.get('googleAuthClientId')
    if 'googleMapsApiKey' in data:
        cfg.google_maps_api_key = data.get('googleMapsApiKey')
    cfg.save()
    return _success('Config updated')


@csrf_exempt
def premium_listings(request: HttpRequest):
    if request.method == 'GET':
        items = PremiumListing.objects.filter(active=True).order_by('-priority', '-created_at')
        data = []
        for p in items:
            resolved_id = p.wp_listing_id
            title = (p.title or '').strip()
            if not resolved_id and title:
                # Try resolve via Wilcity search
                try:
                    resp = requests.get(
                        'https://noticeboard.co.zw/wp-json/wiloke/v2/listings/search',
                        params={'keyword': title, 'page': 1, 'postsPerPage': 10, 'site': 'default', 'lang': 'en'},
                        timeout=10,
                    )
                    if resp.status_code == 200:
                        results = resp.json()
                        items_json = results if isinstance(results, list) else (results.get('data') or [])
                        # Find exact title match ignoring case
                        for it in items_json:
                            it_title = (it.get('post_title') or it.get('title') or '').strip()
                            listing_id = it.get('ID') or it.get('id') or it.get('listingId')
                            if listing_id and it_title.lower() == title.lower():
                                resolved_id = int(listing_id)
                                # Persist for next time
                                try:
                                    p.wp_listing_id = resolved_id
                                    p.save(update_fields=['wp_listing_id'])
                                except Exception:
                                    pass
                                break
                except Exception:
                    pass
            data.append({'id': resolved_id, 'title': p.title, 'priority': p.priority, 'sponsored': True})
        return _success('ok', data=data)
    if request.method == 'POST':
        admin_key = request.headers.get('X-Admin-Key')
        expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
        if not expected or admin_key != expected:
            return _error('Forbidden', 403)
        data = _json(request)
        wp_raw = data.get('id')
        try:
            wp_id = int(wp_raw) if wp_raw not in (None, '') else None
        except Exception:
            wp_id = None
        title = (data.get('title') or '').strip()
        priority = int(data.get('priority') or 0)
        active = bool(data.get('active') if data.get('active') is not None else True)
        if not title and wp_id is None:
            return _error('Missing fields')
        if wp_id is not None:
            obj, _ = PremiumListing.objects.update_or_create(
                wp_listing_id=wp_id,
                defaults={'title': title or '', 'priority': priority, 'active': active}
            )
        else:
            # No ID provided; upsert by title
            obj, _ = PremiumListing.objects.update_or_create(
                title=title,
                defaults={'wp_listing_id': None, 'priority': priority, 'active': active}
            )
        return _success('Saved', item={'id': obj.wp_listing_id, 'title': obj.title, 'priority': obj.priority, 'active': obj.active})
    return _error('Method not allowed', 405)


# --- Ratings ---
@csrf_exempt
def rating_route(request: HttpRequest, listing_id: int):
    listing, _ = Listing.objects.get_or_create(wp_listing_id=listing_id)
    if request.method == 'GET':
        # Return average and optionally current user rating if available
        from django.db.models import Avg
        avg_val = Rating.objects.filter(listing=listing).aggregate(Avg('value')).get('value__avg') or 0
        avg_val = float(round(avg_val, 2))
        user = _resolve_user(request)
        user_rating = None
        if user:
            r = Rating.objects.filter(listing=listing, user=user).first()
            user_rating = r.value if r else None
        return _success('ok', average=avg_val, userRating=user_rating)
    if request.method == 'POST':
        user = _resolve_user(request)
        if not user:
            return _error('Unauthorized', 401)
        data = _json(request)
        try:
            value = int(data.get('value'))
        except Exception:
            value = 0
        if value < 1 or value > 5:
            return _error('Invalid rating value')
        obj, _ = Rating.objects.update_or_create(listing=listing, user=user, defaults={'value': value})
        from django.db.models import Avg
        avg_val = Rating.objects.filter(listing=listing).aggregate(Avg('value')).get('value__avg') or 0
        avg_val = float(round(avg_val, 2))
        return _success('Saved', average=avg_val, userRating=obj.value)
    return _error('Method not allowed', 405)


@csrf_exempt
def ads_active(request: HttpRequest):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    cfg = AdConfig.objects.first()
    if not cfg or not cfg.enabled:
        return _success('ok', enabled=False, items=[], config={})
    now = timezone.now()
    qs = Ad.objects.filter(active=True).order_by('-created_at')
    items = []
    for ad in qs:
        if ad.starts_at and ad.starts_at > now:
            continue
        if ad.ends_at and ad.ends_at < now:
            continue
        items.append({
            'id': ad.id,
            'title': ad.title,
            'mediaType': ad.media_type,
            'mediaUrl': ad.media_url,
            'ctaText': ad.cta_text or cfg.cta_default_text,
            'ctaUrl': ad.cta_url or '',
        })
    return _success('ok', enabled=True, items=items, config={
        'switchSeconds': cfg.switch_seconds,
        'exitDelaySeconds': cfg.exit_delay_seconds,
        'ctaDefaultText': cfg.cta_default_text,
    })


@csrf_exempt
def enrich_listing_id(request: HttpRequest, listing_id: int):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    admin_key = request.headers.get('X-Admin-Key')
    expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
    if not expected or admin_key != expected:
        return _error('Forbidden', 403)
    from .models import Listing
    import re
    obj, _ = Listing.objects.get_or_create(wp_listing_id=int(listing_id))
    try:
        detail = requests.get(f'https://noticeboard.co.zw/wp-json/wiloke/v2/listings/{obj.wp_listing_id}', params={'site': 'default', 'lang': 'en'}, timeout=15)
        if detail.status_code != 200:
            return _error('Wilcity detail fetch failed', 502)
        dj = detail.json()
        dd = dj.get('oResults') if isinstance(dj, dict) and 'oResults' in dj else dj
        obj.title = (dd.get('postTitle') or dd.get('title') or obj.title or '')[:255]
        obj.post_type = (dd.get('post_type') or dd.get('postType') or obj.post_type or '')[:64]
        obj.tagline = (dd.get('header',{}).get('post_excerpt') or obj.tagline or '')[:255]
        try:
            oaddr = dd.get('oAddress') or {}
            obj.location = (oaddr.get('address') or obj.location or '')[:255]
        except Exception:
            pass
        html = ''
        for key in ['header.post_content','header.post_excerpt','post_content','post_excerpt','excerpt','description','content']:
            try:
                parts = key.split('.')
                v = dd
                for p in parts:
                    v = v.get(p) if isinstance(v, dict) else None
                if isinstance(v, str) and '<' in v and '>' in v:
                    html = v
                    break
            except Exception:
                pass
        obj.description_html = html or obj.description_html or ''
        try:
            obj.description_text = re.sub('<[^<]+?>', '', obj.description_html)[:5000]
        except Exception:
            pass
        try:
            obj.phone = (dd.get('header',{}).get('phone') or dd.get('phone') or obj.phone or '')[:64]
            obj.website = (dd.get('header',{}).get('website') or obj.website or '')
        except Exception:
            pass
        try:
            obj.socials_json = dd.get('oSocialNetworks') or obj.socials_json or {}
        except Exception:
            pass
        gallery = []
        try:
            footer = dd.get('footerCard') or []
            for block in footer:
                if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                    vals = block.get('value') or {}
                    if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                        gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                    if isinstance(vals, list):
                        gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
            body = dd.get('bodyCard') or []
            for block in body:
                if (block.get('type') == 'gallery' or block.get('key') == 'gallery'):
                    vals = block.get('value') or {}
                    if isinstance(vals, dict) and isinstance(vals.get('images'), list):
                        gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in vals.get('images') if isinstance(g, dict)]
                    if isinstance(vals, list):
                        gallery += [g.get('full') or g.get('src') or g.get('preview') for g in vals if isinstance(g, dict)]
            header_g = (dd.get('header') or {}).get('gallery') or []
            if isinstance(header_g, list):
                gallery += [g.get('full') or g.get('src') or g.get('preview') or g.get('url') for g in header_g if isinstance(g, dict)]
        except Exception:
            pass
        try:
            mediaRes = requests.get('https://noticeboard.co.zw/wp-json/wp/v2/media', params={'parent': obj.wp_listing_id, '_fields': 'source_url', 'per_page': 50}, timeout=10)
            if mediaRes.status_code == 200:
                mj = mediaRes.json()
                if isinstance(mj, list):
                    gallery += [m.get('source_url') for m in mj if isinstance(m, dict) and m.get('source_url')]
        except Exception:
            pass
        seen = set(); cleaned = []
        for u in gallery:
            if u and u not in seen:
                seen.add(u)
                cleaned.append(u)
        if cleaned:
            obj.gallery_json = cleaned
        obj.last_detail_refreshed = timezone.now()
        obj.save()
        return _success('Saved', id=obj.wp_listing_id)
    except Exception as e:
        return _error('Failed to enrich', 500, detail=str(e))


# --- Notifications ---
@csrf_exempt
def notifications_list(request: HttpRequest):
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    limit = min(int(request.GET.get('limit', '50') or 50), 200)
    qs = Notification.objects.filter(user=user).order_by('-id')
    items = list(qs[:max(limit, 200)])

    trending_types = {'listing_trending', 'listing_discussion'}
    trending_items = [n for n in items if (n.type or '') in trending_types]
    unique_listing_ids = {}
    for n in trending_items:
        lid = (n.payload_json or {}).get('listingId')
        if lid is not None and lid not in unique_listing_ids:
            unique_listing_ids[lid] = n  # keep first (most recent due to order)

    data = []

    if len(unique_listing_ids) > 10:
        # Compute engagement scores for candidate listings
        listing_ids = list(unique_listing_ids.keys())
        # Count likes and comments from DB for these listings
        like_counts = {lid: 0 for lid in listing_ids}
        comment_counts = {lid: 0 for lid in listing_ids}
        try:
            from django.db.models import Count
            likes_qs = Like.objects.filter(listing__wp_listing_id__in=listing_ids).values('listing__wp_listing_id').annotate(c=Count('id'))
            for row in likes_qs:
                like_counts[row['listing__wp_listing_id']] = int(row['c'] or 0)
            comments_qs = Comment.objects.filter(listing__wp_listing_id__in=listing_ids).values('listing__wp_listing_id').annotate(c=Count('id'))
            for row in comments_qs:
                comment_counts[row['listing__wp_listing_id']] = int(row['c'] or 0)
        except Exception:
            pass

        scored = []
        for lid in listing_ids:
            score = (like_counts.get(lid, 0) or 0) + (comment_counts.get(lid, 0) or 0)
            scored.append((lid, score))
        # Pick top 5 by score
        top_ids = set([lid for (lid, _) in sorted(scored, key=lambda t: t[1], reverse=True)[:5]])

        # Build final list: most recent notif per top listing + any non-trending notifications (up to limit)
        selected = []
        seen_top = set()
        for n in items:
            payload = n.payload_json or {}
            notif_type = (n.type or '').strip()
            lid = payload.get('listingId')
            if notif_type in trending_types:
                if lid in top_ids and lid not in seen_top:
                    selected.append(n)
                    seen_top.add(lid)
            else:
                selected.append(n)
            if len(selected) >= limit:
                break
        items = selected

    # Serialize
    for n in items[:limit]:
        payload = n.payload_json or {}
        notif_type = (n.type or '').strip()
        title = payload.get('title') or (
            'New listing' if notif_type == 'new_listing' else (
            'Trending listing' if notif_type == 'listing_trending' else (
            'Active discussion' if notif_type == 'listing_discussion' else 'Notification')))
        body = payload.get('body') or ''
        listing_id = payload.get('listingId')
        data.append({
            'id': n.id,
            'type': notif_type,
            'title': title,
            'body': body,
            'listingId': listing_id,
            'viewed': bool(n.read_at),
            'time': n.created_at.isoformat(),
        })
    return _success('ok', data=data)


@csrf_exempt
def notifications_mark_viewed(request: HttpRequest):
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    data = _json(request)
    ids = data.get('ids') or []
    now = timezone.now()
    try:
        Notification.objects.filter(user=user, id__in=ids, read_at__isnull=True).update(read_at=now)
    except Exception:
        pass
    return _success('ok')


@csrf_exempt
def notifications_trending(request: HttpRequest):
    """Return top 10 listings by last-24h engagement (likes + comments + ratings).

    This computes over the past 24 hours to satisfy "best activities in last 24 hours".
    """
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    try:
        from django.db.models import Count
        window_start = timezone.now() - timedelta(hours=24)

        # Aggregate counts in last 24h by listing
        likes_rows = Like.objects.filter(created_at__gte=window_start).values('listing__wp_listing_id').annotate(c=Count('id'))
        comments_rows = Comment.objects.filter(created_at__gte=window_start).values('listing__wp_listing_id').annotate(c=Count('id'))
        ratings_rows = Rating.objects.filter(created_at__gte=window_start).values('listing__wp_listing_id').annotate(c=Count('id'))

        engagement = {}
        for row in likes_rows:
            lid = row['listing__wp_listing_id']
            engagement.setdefault(lid, {'likes': 0, 'comments': 0, 'ratings': 0})
            engagement[lid]['likes'] = int(row['c'] or 0)
        for row in comments_rows:
            lid = row['listing__wp_listing_id']
            engagement.setdefault(lid, {'likes': 0, 'comments': 0, 'ratings': 0})
            engagement[lid]['comments'] = int(row['c'] or 0)
        for row in ratings_rows:
            lid = row['listing__wp_listing_id']
            engagement.setdefault(lid, {'likes': 0, 'comments': 0, 'ratings': 0})
            engagement[lid]['ratings'] = int(row['c'] or 0)

        # Score = likes + comments + ratings (equal weight)
        scored = []
        for lid, sc in engagement.items():
            scored.append((lid, sc['likes'] + sc['comments'] + sc['ratings']))

        # Top 10 by score
        top_ids = [lid for (lid, _) in sorted(scored, key=lambda t: t[1], reverse=True)[:10]]
        listings = {l.wp_listing_id: l for l in Listing.objects.filter(wp_listing_id__in=top_ids)}

        data = []
        for lid in top_ids:
            sc = engagement.get(lid, {'likes': 0, 'comments': 0, 'ratings': 0})
            lst = listings.get(lid)
            data.append({
                'listingId': lid,
                'title': (lst.title if lst else ''),
                'postType': (lst.post_type if lst else ''),
                'comments': sc['comments'],
                'likes': sc['likes'],
                'ratings': sc['ratings'],
            })

        return _success('ok', data=data)
    except Exception as e:
        return _error('Failed', 500, detail=str(e))


def notifications_unread_count(request: HttpRequest):
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    count = Notification.objects.filter(user=user, read_at__isnull=True).count()
    return _success('ok', count=count)


@csrf_exempt
def check_app_update(request: HttpRequest):
    """Check if there's an app update available for the current version."""
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    
    # Get current app version from query params
    current_version_code = request.GET.get('versionCode')
    if not current_version_code:
        return _error('Missing versionCode parameter', 400)
    
    try:
        current_version_code = int(current_version_code)
    except ValueError:
        return _error('Invalid versionCode format', 400)
    
    # Find the latest active update with version code higher than current
    latest_update = AppUpdate.objects.filter(
        active=True,
        version_code__gt=current_version_code
    ).order_by('-version_code').first()
    
    if not latest_update:
        return _success('ok', hasUpdate=False)
    
    return _success('ok', hasUpdate=True, update={
        'version': latest_update.version,
        'versionCode': latest_update.version_code,
        'isRequired': latest_update.is_required,
        'title': latest_update.title,
        'message': latest_update.message,
        'downloadUrl': latest_update.download_url,
    })


@csrf_exempt
def manage_app_update(request: HttpRequest):
    """Admin endpoint to manage app updates."""
    if request.method == 'GET':
        # List all updates
        updates = AppUpdate.objects.all().order_by('-version_code')
        data = []
        for update in updates:
            data.append({
                'id': update.id,
                'version': update.version,
                'versionCode': update.version_code,
                'isRequired': update.is_required,
                'title': update.title,
                'message': update.message,
                'downloadUrl': update.download_url,
                'active': update.active,
                'createdAt': update.created_at.isoformat(),
            })
        return _success('ok', updates=data)
    
    elif request.method == 'POST':
        # Create or update an app update
        admin_key = request.headers.get('X-Admin-Key')
        expected = os.environ.get('SOCIAL_ADMIN_KEY') or ''
        if not expected or admin_key != expected:
            return _error('Forbidden', 403)
        
        data = _json(request)
        version = (data.get('version') or '').strip()
        version_code = data.get('versionCode')
        is_required = bool(data.get('isRequired', False))
        title = (data.get('title') or '').strip()
        message = (data.get('message') or '').strip()
        download_url = (data.get('downloadUrl') or '').strip()
        active = bool(data.get('active', True))
        
        if not version or not version_code or not title or not message:
            return _error('Missing required fields: version, versionCode, title, message')
        
        try:
            version_code = int(version_code)
        except ValueError:
            return _error('Invalid versionCode format')
        
        # Create or update
        update_obj, created = AppUpdate.objects.update_or_create(
            version_code=version_code,
            defaults={
                'version': version,
                'is_required': is_required,
                'title': title,
                'message': message,
                'download_url': download_url,
                'active': active,
            }
        )
        
        action = 'created' if created else 'updated'
        return _success(f'Update {action}', update={
            'id': update_obj.id,
            'version': update_obj.version,
            'versionCode': update_obj.version_code,
            'isRequired': update_obj.is_required,
            'title': update_obj.title,
            'message': update_obj.message,
            'downloadUrl': update_obj.download_url,
            'active': update_obj.active,
        })
    
    return _error('Method not allowed', 405)


@csrf_exempt
def get_package_plans(request: HttpRequest):
    """Get all active package plans."""
    if request.method != 'GET':
        return _error('Method not allowed', 405)

    try:
        plans = PackagePlan.objects.filter(active=True).order_by('plan_type')
        
        plans_data = []
        for plan in plans:
            plans_data.append({
                'planType': plan.plan_type,
                'title': plan.title,
                'subtitle': plan.subtitle,
                'priceText': plan.price_text,
                'description': plan.description,
                'features': plan.features,
                'contactInfo': plan.contact_info,
            })
        
        return _success('ok', plans=plans_data)
    
    except Exception as e:
        return _error(f'Failed to fetch package plans: {str(e)}', 500)


@csrf_exempt
def manage_package_plans(request: HttpRequest):
    """Admin endpoint for managing package plans."""
    if request.method == 'GET':
        # List all package plans
        try:
            plans = PackagePlan.objects.all().order_by('plan_type')
            plans_data = []
            
            for plan in plans:
                plans_data.append({
                    'id': plan.id,
                    'planType': plan.plan_type,
                    'title': plan.title,
                    'subtitle': plan.subtitle,
                    'priceText': plan.price_text,
                    'description': plan.description,
                    'features': plan.features,
                    'contactInfo': plan.contact_info,
                    'active': plan.active,
                    'createdAt': plan.created_at.isoformat(),
                    'updatedAt': plan.updated_at.isoformat(),
                })
            
            return _success('ok', plans=plans_data)
        
        except Exception as e:
            return _error(f'Failed to fetch package plans: {str(e)}', 500)
    
    elif request.method == 'POST':
        # Create or update package plan
        try:
            data = json.loads(request.body)
            
            plan_type = data.get('planType')
            if not plan_type or plan_type not in ['premium', 'free']:
                return _error('Invalid plan type', 400)
            
            # Check if plan already exists
            plan_obj, created = PackagePlan.objects.get_or_create(
                plan_type=plan_type,
                defaults={
                    'title': data.get('title', ''),
                    'subtitle': data.get('subtitle', ''),
                    'price_text': data.get('priceText', ''),
                    'description': data.get('description', ''),
                    'features': data.get('features', []),
                    'contact_info': data.get('contactInfo', {}),
                    'active': data.get('active', True),
                }
            )
            
            if not created:
                # Update existing plan
                plan_obj.title = data.get('title', plan_obj.title)
                plan_obj.subtitle = data.get('subtitle', plan_obj.subtitle)
                plan_obj.price_text = data.get('priceText', plan_obj.price_text)
                plan_obj.description = data.get('description', plan_obj.description)
                plan_obj.features = data.get('features', plan_obj.features)
                plan_obj.contact_info = data.get('contactInfo', plan_obj.contact_info)
                plan_obj.active = data.get('active', plan_obj.active)
                plan_obj.save()
            
            action = 'created' if created else 'updated'
            return _success(f'Package plan {action}', plan={
                'id': plan_obj.id,
                'planType': plan_obj.plan_type,
                'title': plan_obj.title,
                'subtitle': plan_obj.subtitle,
                'priceText': plan_obj.price_text,
                'description': plan_obj.description,
                'features': plan_obj.features,
                'contactInfo': plan_obj.contact_info,
                'active': plan_obj.active,
            })
        
        except json.JSONDecodeError:
            return _error('Invalid JSON data', 400)
        except Exception as e:
            return _error(f'Failed to save package plan: {str(e)}', 500)
    
    return _error('Method not allowed', 405)

# Privacy Policy Views
from django.shortcuts import render
from django.contrib import messages
from django.views.decorators.http import require_http_methods

def privacy_policy_view(request):
    """Display the privacy policy page"""
    return render(request, 'privacy.html')

@require_http_methods(["POST"])
def privacy_delete_account(request):
    """Handle account deletion requests"""
    email = request.POST.get('email')
    password = request.POST.get('password')
    confirmation = request.POST.get('confirmation')
    
    if confirmation != 'DELETE':
        messages.error(request, 'Please type "DELETE" to confirm account deletion.')
        return render(request, 'privacy.html')
    
    try:
        user = NoticeUser.objects.get(email=email)
        # Verify password
        if _check_password(password, user.password_hash):
            # Delete user and all related data
            user.delete()
            messages.success(request, 'Your account and all associated data have been permanently deleted.')
        else:
            messages.error(request, 'Invalid password. Please check your credentials.')
    except NoticeUser.DoesNotExist:
        messages.error(request, 'No account found with that email address.')
    except Exception as e:
        messages.error(request, f'An error occurred: {str(e)}')
    
    return render(request, 'privacy.html')

@require_http_methods(["POST"])
def privacy_lodge_complaint(request):
    """Handle privacy complaint submissions"""
    email = request.POST.get('email')
    complaint_type = request.POST.get('complaint_type')
    subject = request.POST.get('subject')
    description = request.POST.get('description')
    
    try:
        # Try to find user by email
        user = None
        try:
            user = NoticeUser.objects.get(email=email)
        except NoticeUser.DoesNotExist:
            pass
        
        # Create complaint
        complaint = PrivacyComplaint.objects.create(
            user=user,
            email=email,
            complaint_type=complaint_type,
            subject=subject,
            description=description
        )
        
        messages.success(request, f'Your complaint has been submitted successfully. Reference ID: {complaint.id}. We will review and respond within 48 hours.')
        
    except Exception as e:
        messages.error(request, f'An error occurred while submitting your complaint: {str(e)}')
    
    return render(request, 'privacy.html')


def tester_feedback_view(request):
    """Display the tester feedback page and handle form submission"""
    if request.method == 'POST':
        form = TesterFeedbackForm(request.POST)
        if form.is_valid():
            try:
                # Save the feedback
                feedback = form.save()
                
                # Send email notification to info@noticeboard.co.zw
                try:
                    subject = f"New Tester Feedback: {feedback.get_feedback_type_display()}"
                    message = f"""
New feedback has been submitted by a Google Play Store tester:

Tester Information:
- Name: {feedback.tester_name}
- Email: {feedback.tester_email}
- Device: {feedback.device_info or 'Not provided'}
- App Version: {feedback.app_version or 'Not provided'}

Feedback Details:
- Type: {feedback.get_feedback_type_display()}
- Rating: {feedback.get_rating_display() if feedback.rating else 'Not provided'}
- Subject: {feedback.subject}

Description:
{feedback.description}

Steps to Reproduce:
{feedback.steps_to_reproduce or 'Not provided'}

Submitted: {feedback.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}

---
This feedback was submitted through the Noticeboard Tester Feedback system.
Feedback ID: {feedback.id}
                    """
                    
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        ['info@noticeboard.co.zw'],
                        fail_silently=False
                    )
                    
                    # Mark email as sent
                    feedback.email_sent = True
                    feedback.email_sent_at = timezone.now()
                    feedback.save(update_fields=['email_sent', 'email_sent_at'])
                    
                except Exception as e:
                    # Log the error but don't fail the form submission
                    print(f"Failed to send email notification: {e}")
                
                # Return success response for AJAX
                if request.headers.get('Content-Type') == 'application/json':
                    return JsonResponse({
                        'status': 'success',
                        'message': 'Thank you for your feedback! We have received your submission and will review it soon.',
                        'feedback_id': feedback.id
                    })
                
                # Return success message for regular form submission
                messages.success(request, 'Thank you for your feedback! We have received your submission and will review it soon.')
                
            except Exception as e:
                if request.headers.get('Content-Type') == 'application/json':
                    return JsonResponse({
                        'status': 'error',
                        'message': 'An error occurred while submitting your feedback. Please try again.'
                    }, status=500)
                
                messages.error(request, 'An error occurred while submitting your feedback. Please try again.')
        else:
            # Form validation errors
            if request.headers.get('Content-Type') == 'application/json':
                return JsonResponse({
                    'status': 'error',
                    'message': 'Please correct the errors below.',
                    'errors': form.errors
                }, status=400)
            
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TesterFeedbackForm()
    
    return render(request, 'tester_feedback.html', {'form': form})


# --- User Listings (local) ---
@csrf_exempt
def user_listings_route(request: HttpRequest):
    user = _resolve_user(request)
    if request.method == 'GET':
        # Optional filters: createdBy, wpId
        try:
            qs = UserListing.objects.all().order_by('-id')
            created_by = request.GET.get('createdBy')
            if created_by:
                qs = qs.filter(created_by_id=int(created_by))
            wp_id = request.GET.get('wpId')
            if wp_id not in (None, ''):
                try:
                    qs = qs.filter(wp_listing_id=int(wp_id))
                except Exception:
                    qs = qs.none()
            limit = min(int(request.GET.get('limit') or 50), 200)
            items = list(qs[:limit])
            data = []
            for it in items:
                data.append({
                    'id': it.id,
                    'title': it.title,
                    'wpId': it.wp_listing_id,
                    'location': it.location,
                    'cover': it.cover_image_url,
                    'logo': it.logo_url,
                    'createdAt': it.created_at.isoformat(),
                })
            return _success('ok', data=data)
        except Exception as e:
            return _error('Failed', 500, detail=str(e))

    if request.method == 'POST':
        # Require at minimum a title
        if not user:
            return _error('Unauthorized', 401)
        try:
            # Support both application/json and multipart/form-data
            if request.content_type and 'multipart/form-data' in request.content_type:
                payload = request.POST
            else:
                payload = _json(request)

            title = (payload.get('title') or '').strip()
            if not title:
                return _error('Missing title')

            def _get_int(val, default=None):
                try:
                    return int(val)
                except Exception:
                    return default

            ul = UserListing.objects.create(
                created_by=user,
                wp_listing_id=_get_int(payload.get('wpListingId')),
                title=title,
                tagline=(payload.get('tagline') or '').strip(),
                location=(payload.get('location') or '').strip(),
                phone=(payload.get('phone') or '').strip(),
                website=(payload.get('website') or '').strip(),
                socials_json=(payload.get('socialsJson') if isinstance(payload.get('socialsJson'), dict) else
                              (json.loads(payload.get('socialsJson')) if (payload.get('socialsJson') or '').strip().startswith('{') else {})),
                description_html=(payload.get('descriptionHtml') or '').strip(),
                description_text=(payload.get('descriptionText') or '').strip(),
            )

            # Handle file uploads (multipart)
            files = request.FILES if hasattr(request, 'FILES') else None
            if files:
                # Cover image
                cover = files.get('coverImage')
                if cover:
                    mi = UserListingMedia.objects.create(
                        listing=ul, media_type=UserListingMedia.MEDIA_IMAGE,
                        role=UserListingMedia.ROLE_COVER, file=cover, sort_order=0
                    )
                    try:
                        ul.cover_image_url = mi.file.url
                    except Exception:
                        pass
                # Logo
                logo = files.get('logo')
                if logo:
                    ml = UserListingMedia.objects.create(
                        listing=ul, media_type=UserListingMedia.MEDIA_IMAGE,
                        role=UserListingMedia.ROLE_LOGO, file=logo, sort_order=0
                    )
                    try:
                        ul.logo_url = ml.file.url
                    except Exception:
                        pass
                # Gallery images
                for idx, f in enumerate(files.getlist('gallery') or []):
                    UserListingMedia.objects.create(
                        listing=ul, media_type=UserListingMedia.MEDIA_IMAGE,
                        role=UserListingMedia.ROLE_GALLERY, file=f, sort_order=idx
                    )
                # Videos
                for idx, f in enumerate(files.getlist('videos') or []):
                    UserListingMedia.objects.create(
                        listing=ul, media_type=UserListingMedia.MEDIA_VIDEO,
                        role=UserListingMedia.ROLE_GALLERY, file=f, sort_order=idx
                    )
                try:
                    ul.save(update_fields=['cover_image_url', 'logo_url'])
                except Exception:
                    pass

            return _success('Created', id=ul.id)
        except Exception as e:
            return _error('Failed to create', 500, detail=str(e))

    return _error('Method not allowed', 405)


def _user_listing_to_wpshape(ul: UserListing) -> dict:
    # Build a WP-like response the app can understand
    # Provide header/body/footer galleries and core fields
    header_gallery = []
    gallery_images = []
    videos = []
    for m in ul.media_items.order_by('sort_order', 'id').all():
        try:
            url = m.file.url
        except Exception:
            url = ''
        if not url:
            continue
        if m.media_type == UserListingMedia.MEDIA_IMAGE:
            item = {'full': url, 'src': url, 'preview': url, 'url': url}
            if m.role == UserListingMedia.ROLE_COVER:
                header_gallery.append(item)
            else:
                gallery_images.append(item)
        else:
            videos.append(url)

    header = {
        'post_title': ul.title,
        'post_content': ul.description_html or '',
        'post_excerpt': (ul.description_text or '')[:240],
        'phone': ul.phone or '',
        'website': ul.website or '',
        'gallery': header_gallery,
        'featured_image': ul.cover_image_url or (header_gallery[0]['full'] if header_gallery else ''),
        'logo': ul.logo_url or '',
    }

    footer_card = []
    if gallery_images:
        footer_card.append({
            'type': 'gallery',
            'value': { 'images': gallery_images }
        })

    body_card = []
    # Contacts as blocks
    if ul.phone:
        body_card.append({ 'key': 'phone', 'value': ul.phone })
    if ul.website:
        body_card.append({ 'key': 'website', 'value': ul.website })
    if ul.location:
        body_card.append({ 'key': 'address', 'value': { 'address': ul.location } })

    data = {
        'ID': ul.wp_listing_id or ul.id,
        'postTitle': ul.title,
        'header': header,
        'footerCard': footer_card,
        'bodyCard': body_card,
        'oSocialNetworks': ul.socials_json or {},
        'oVideos': videos[0] if len(videos) == 1 else None,
        'videos': videos,
        'post_type': 'listing',
        'oAddress': { 'address': ul.location } if ul.location else {},
        'phone': ul.phone or '',
        'website': ul.website or '',
        'gallery': [g['full'] for g in gallery_images],
        'description': ul.description_html or ul.description_text or '',
        'excerpt': (ul.description_text or '')[:240],
    }
    # Add categories in a taxonomy-like block for UI chips
    cats = list(ul.categories.all()) if hasattr(ul, 'categories') else []
    if cats:
        data.setdefault('footerCard', [])
        data['footerCard'].append({
            'type': 'taxonomy',
            'value': {
                'taxonomy': 'listing_cat',
                'items': [{'ID': c.id, 'name': c.name, 'slug': c.slug} for c in cats]
            }
        })
    return data


@csrf_exempt
def user_categories_route(request: HttpRequest):
    if request.method == 'GET':
        # List categories
        items = list(UserCategory.objects.all().order_by('name'))
        return _success('ok', data=[{'id': c.id, 'name': c.name, 'slug': c.slug, 'description': c.description} for c in items])
    if request.method == 'POST':
        # Create category
        user = _resolve_user(request)
        if not user:
            return _error('Unauthorized', 401)
        data = _json(request)
        name = (data.get('name') or '').strip()
        slug = (data.get('slug') or '').strip().lower().replace(' ', '-')
        description = (data.get('description') or '').strip()
        if not name:
            return _error('Missing name')
        if not slug:
            import re
            slug = re.sub(r'[^a-z0-9-]+', '-', name.lower()).strip('-')[:80]
        obj, created = UserCategory.objects.get_or_create(slug=slug, defaults={'name': name, 'description': description})
        if not created:
            # Update name/description if provided
            changed = False
            if name and obj.name != name:
                obj.name = name
                changed = True
            if description and obj.description != description:
                obj.description = description
                changed = True
            if changed:
                obj.save()
        return _success('ok', id=obj.id, name=obj.name, slug=obj.slug)
    return _error('Method not allowed', 405)


@csrf_exempt
def user_listing_set_categories(request: HttpRequest, ul_id: int):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    try:
        ul = UserListing.objects.get(id=ul_id)
    except UserListing.DoesNotExist:
        return _error('Not found', 404)
    data = _json(request)
    ids = data.get('categoryIds') or []
    slugs = data.get('slugs') or []
    qs = UserCategory.objects.none()
    if ids:
        qs = qs | UserCategory.objects.filter(id__in=[i for i in ids if isinstance(i, int)])
    if slugs:
        qs = qs | UserCategory.objects.filter(slug__in=[(s or '').strip().lower() for s in slugs if isinstance(s, str)])
    cats = list(qs.distinct())
    ul.categories.set(cats)
    return _success('ok', assigned=[{'id': c.id, 'name': c.name, 'slug': c.slug} for c in cats])


@api_view(['GET'])
@permission_classes([AllowAny])
def terms_of_service(request: HttpRequest):
    """Serve the Terms of Service HTML page"""
    from django.template.loader import render_to_string
    html_content = render_to_string('terms.html')
    return HttpResponse(html_content, content_type='text/html')


def user_listing_detail(request: HttpRequest, ul_id: int):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    try:
        ul = UserListing.objects.get(id=ul_id)
    except UserListing.DoesNotExist:
        return _error('Not found', 404)
    data = _user_listing_to_wpshape(ul)
    # Match some mobile expectations: either data directly or oResults
    return _success('ok', oResults=data)


def user_listing_photos(request: HttpRequest, ul_id: int):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    try:
        ul = UserListing.objects.get(id=ul_id)
    except UserListing.DoesNotExist:
        return _error('Not found', 404)
    photos = []
    for m in ul.media_items.filter(media_type=UserListingMedia.MEDIA_IMAGE).order_by('sort_order', 'id'):
        try:
            url = m.file.url
        except Exception:
            url = ''
        if url:
            photos.append({'full': url, 'src': url, 'preview': url})
    return _success('ok', data=photos)


def user_listing_videos(request: HttpRequest, ul_id: int):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    try:
        ul = UserListing.objects.get(id=ul_id)
    except UserListing.DoesNotExist:
        return _error('Not found', 404)
    vids = []
    for m in ul.media_items.filter(media_type=UserListingMedia.MEDIA_VIDEO).order_by('sort_order', 'id'):
        try:
            url = m.file.url
        except Exception:
            url = ''
        if url:
            vids.append(url)
    return _success('ok', data=vids)


def user_listing_html(request: HttpRequest, ul_id: int):
    if request.method != 'GET':
        return _error('Method not allowed', 405)
    try:
        ul = UserListing.objects.get(id=ul_id)
    except UserListing.DoesNotExist:
        return _error('Not found', 404)
    html = ul.description_html or ul.description_text or '<p>No content</p>'
    doc = (
        "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<style>body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#111827;padding:12px;}"
        "img{max-width:100%;height:auto;border-radius:8px;}iframe,video{max-width:100%;}a{color:#2563eb;}h1,h2,h3{color:#0b0c10;}"
        "</style></head><body>" + html + "</body></html>"
    )
    return JsonResponse(doc, safe=False, content_type='text/html')


@csrf_exempt
def create_checkout(request: HttpRequest):
    """API endpoint used by the mobile app to request a checkout page URL.

    Expects JSON: { "listing_id": 123, "package_id": 1 }
    Returns: { status: 'success', checkout_url: 'https://.../payments/checkout/12/' }
    """
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    user = _resolve_user(request)
    if not user:
        return _error('Unauthorized', 401)
    data = _json(request)
    wp_id = data.get('listing_id') or data.get('wp_listing_id')
    pkg_id = data.get('package_id')
    if not wp_id:
        return _error('Missing listing id')
    try:
        listing, _ = Listing.objects.get_or_create(wp_listing_id=int(wp_id))
    except Exception:
        return _error('Invalid listing id')

    pkg = None
    amount = 0
    currency = 'USD'
    if pkg_id:
        try:
            pkg = ListingPackage.objects.get(id=int(pkg_id), listing=listing)
            amount = float(pkg.price)
            currency = pkg.currency or currency
        except ListingPackage.DoesNotExist:
            return _error('Package not found', 404)

    # Resolve owner if available
    owner = None
    lo = ListingOwner.objects.filter(listing=listing).first()
    if lo and lo.owner:
        owner = lo.owner

    # Create a pending ListingPayment record
    lp = ListingPayment.objects.create(
        purchaser=user,
        owner=owner,
        listing=listing,
        package=pkg,
        amount=amount,
        currency=currency,
        status=ListingPayment.STATUS_PENDING,
    )

    # Build checkout URL (relative)
    checkout_url = f"/payments/checkout/{lp.id}/"
    return _success('ok', checkout_url=checkout_url, payment_id=lp.id)


@csrf_exempt
def create_debug_checkout(request: HttpRequest):
    """Debug-only helper to create a test listing, package and payment and return the checkout URL.

    Only available when DEBUG is True.
    """
    from django.conf import settings
    if not getattr(settings, 'DEBUG', False):
        return _error('Not found', 404)
    # Create or get a sample listing
    listing, _ = Listing.objects.get_or_create(wp_listing_id=999999, defaults={'title': 'Debug Listing', 'location': 'Test City'})
    pkg, created = ListingPackage.objects.get_or_create(listing=listing, title='Debug Ticket', defaults={'description': 'Debug package', 'price': 1.00, 'currency': 'USD', 'active': True})
    # Create a guest purchaser via _guest_user headers fallback
    user = _resolve_user(request) or None
    lp = ListingPayment.objects.create(purchaser=user, owner=None, listing=listing, package=pkg, amount=pkg.price, currency=pkg.currency, status=ListingPayment.STATUS_PENDING)
    checkout_url = f"/payments/checkout/{lp.id}/"
    return _success('ok', checkout_url=checkout_url, payment_id=lp.id)


def checkout_page(request: HttpRequest, payment_id: int):
    try:
        lp = ListingPayment.objects.get(id=payment_id)
    except ListingPayment.DoesNotExist:
        return _error('Payment not found', 404)
    listing = lp.listing
    owner = lp.owner
    packages = ListingPackage.objects.filter(listing=listing, active=True)
    amount = lp.amount or (packages[0].price if packages.exists() else 0)
    currency = lp.currency or (packages[0].currency if packages.exists() else 'USD')
    context = {
        'payment_id': lp.id,
        'listing_title': listing.title or f'Listing {listing.wp_listing_id}',
        'listing_location': listing.location or '',
        'listing_featured': (listing.gallery_json[0] if listing.gallery_json else '') if getattr(listing, 'gallery_json', None) else '',
        'owner_name': owner.display_name if owner else 'Noticeboard',
        'owner_contact': (lo.contact_json if (lo:=ListingOwner.objects.filter(listing=listing).first()) else {}),
        'packages': packages,
        'amount': amount,
        'currency': currency,
    }
    from django.shortcuts import render
    return render(request, 'paynow_checkout.html', context)


@csrf_exempt
def checkout_submit(request: HttpRequest, payment_id: int):
    if request.method != 'POST':
        return _error('Method not allowed', 405)
    try:
        lp = ListingPayment.objects.get(id=payment_id)
    except ListingPayment.DoesNotExist:
        return _error('Payment not found', 404)

    provider = (request.POST.get('provider') or request.POST.get('method') or '').lower()
    phone = (request.POST.get('phone') or '').strip()
    pkg_id = request.POST.get('package_id')
    if pkg_id:
        try:
            pkg = ListingPackage.objects.get(id=int(pkg_id), listing=lp.listing)
            lp.package = pkg
            lp.amount = pkg.price
            lp.currency = pkg.currency or lp.currency
        except Exception:
            pass

    if provider not in ['ecocash', 'onemoney']:
        return _error('Unsupported provider', 400)
    if not phone or not re.sub(r'[^0-9+]', '', phone) or len(re.sub(r'[^0-9]', '', phone)) < 7:
        return _error('Invalid phone number', 400)

    # Initiate Paynow
    reference = lp.transaction_id
    auth_email = (lp.purchaser.email if lp.purchaser else '') or 'noreply@noticeboard.co.zw'
    success, msg, meta = paynow_utils.initiate_mobile_checkout(reference, float(lp.amount), auth_email, phone, provider)
    if not success:
        return _error(f'Failed to initiate payment: {msg}', 500)

    # Save paynow details
    if meta:
        lp.paynow_poll_url = meta.get('poll_url')
        lp.paynow_reference = meta.get('paynow_reference')
        lp.paynow_status_response = str(meta.get('instructions') or meta.get('instruction') or '')
    lp.paynow_payment_method = provider
    lp.paynow_phone_number = phone
    lp.status = ListingPayment.STATUS_PROCESSING
    lp.save()

    # Redirect to wait page
    from django.shortcuts import redirect
    return redirect('noticeapp:checkout_wait', payment_id=lp.id)


def checkout_wait(request: HttpRequest, payment_id: int):
    try:
        lp = ListingPayment.objects.get(id=payment_id)
    except ListingPayment.DoesNotExist:
        return _error('Not found', 404)
    from django.shortcuts import render
    return render(request, 'paynow_wait.html', {'payment_id': lp.id})


def checkout_status(request: HttpRequest, payment_id: int):
    try:
        lp = ListingPayment.objects.get(id=payment_id)
    except ListingPayment.DoesNotExist:
        return _error('Not found', 404)

    # If we have a poll url saved, check status via paynow_utils
    if lp.paynow_poll_url:
        ok, msg, st = paynow_utils.check_transaction_status(lp.paynow_poll_url)
        if ok and st:
            paid = st.get('paid') or False
            status_text = st.get('status') or ''
            if paid:
                lp.status = ListingPayment.STATUS_COMPLETED
            elif status_text and 'failed' in status_text.lower():
                lp.status = ListingPayment.STATUS_FAILED
            lp.paynow_status_response = json.dumps(st)
            lp.save()

    return _success('ok', payment_status=lp.status)


# Google OAuth Authentication Views

@api_view(['POST'])
@permission_classes([AllowAny])
def google_auth(request: HttpRequest):
    """
    Authenticate user with Google OAuth ID token
    Expected payload: {'id_token': 'google_id_token_string'}
    """
    try:
        data = json.loads(request.body)
        id_token_string = data.get('id_token')
        
        if not id_token_string:
            return _error('ID token is required', 400)
        
        # Verify the Google ID token
        try:
            # For mobile apps, we need to verify against the correct audience
            # You'll need to set GOOGLE_CLIENT_ID in your settings
            google_client_id = getattr(settings, 'GOOGLE_CLIENT_ID', None)
            if not google_client_id:
                return _error('Google OAuth not configured', 500)
            
            # Verify the token
            idinfo = id_token.verify_oauth2_token(
                id_token_string, 
                google_requests.Request(), 
                google_client_id
            )
            
            # Extract user information
            google_id = idinfo['sub']
            email = idinfo['email']
            name = idinfo.get('name', '')
            picture = idinfo.get('picture', '')
            email_verified = idinfo.get('email_verified', False)
            
        except ValueError as e:
            return _error(f'Invalid Google ID token: {str(e)}', 400)
        
        # Check if user exists by email or Google ID
        from .models import NoticeUser
        
        user = None
        try:
            # First try to find by Google ID
            user = NoticeUser.objects.get(google_id=google_id)
        except NoticeUser.DoesNotExist:
            try:
                # Then try to find by email
                user = NoticeUser.objects.get(email=email)
                # Link Google account to existing user
                user.google_id = google_id
                user.auth_provider = 'google'
                user.google_verified = True
                if email_verified:
                    user.email_verified = True
                user.save()
            except NoticeUser.DoesNotExist:
                # Create new user
                user = NoticeUser.objects.create(
                    email=email,
                    display_name=name or email.split('@')[0],
                    photo_url=picture,
                    google_id=google_id,
                    auth_provider='google',
                    google_verified=True,
                    email_verified=email_verified,
                    password_hash=None  # No password for Google users
                )
        
        # Generate JWT tokens
        access_token = _generate_jwt_token(user, 'access')
        refresh_token = _generate_jwt_token(user, 'refresh')
        
        return _success('Authentication successful', 
                       user={
                           'id': user.id,
                           'email': user.email,
                           'display_name': user.display_name,
                           'photo_url': user.photo_url,
                           'auth_provider': user.auth_provider,
                           'email_verified': user.email_verified,
                           'google_verified': user.google_verified,
                           'created_at': user.created_at.isoformat()
                       },
                       access_token=access_token,
                       refresh_token=refresh_token)
        
    except json.JSONDecodeError:
        return _error('Invalid JSON payload', 400)
    except Exception as e:
        return _error(f'Authentication failed: {str(e)}', 500)


@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token(request: HttpRequest):
    """
    Refresh JWT access token using refresh token
    Expected payload: {'refresh_token': 'refresh_token_string'}
    """
    try:
        data = json.loads(request.body)
        refresh_token_string = data.get('refresh_token')
        
        if not refresh_token_string:
            return _error('Refresh token is required', 400)
        
        # Verify refresh token
        try:
            payload = jwt.decode(refresh_token_string, settings.SECRET_KEY, algorithms=['HS256'])
            if payload.get('type') != 'refresh':
                return _error('Invalid token type', 400)
            
            user_id = payload.get('user_id')
            from .models import NoticeUser
            user = NoticeUser.objects.get(id=user_id)
            
        except jwt.ExpiredSignatureError:
            return _error('Refresh token expired', 401)
        except jwt.InvalidTokenError:
            return _error('Invalid refresh token', 401)
        except NoticeUser.DoesNotExist:
            return _error('User not found', 404)
        
        # Generate new access token
        access_token = _generate_jwt_token(user, 'access')
        
        return _success('Token refreshed successfully',
                       access_token=access_token)
        
    except json.JSONDecodeError:
        return _error('Invalid JSON payload', 400)
    except Exception as e:
        return _error(f'Token refresh failed: {str(e)}', 500)


def _generate_jwt_token(user, token_type='access'):
    """
    Generate JWT token for user
    """
    now = datetime.utcnow()
    
    if token_type == 'access':
        # Access token expires in 1 hour
        exp = now + timedelta(hours=1)
    else:
        # Refresh token expires in 30 days
        exp = now + timedelta(days=30)
    
    payload = {
        'user_id': user.id,
        'email': user.email,
        'type': token_type,
        'iat': now,
        'exp': exp
    }
    
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


@api_view(['GET'])
def get_user_profile(request: HttpRequest):
    """
    Get current user profile (requires authentication)
    """
    try:
        # Extract token from Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header.startswith('Bearer '):
            return _error('Authorization header required', 401)
        
        token = auth_header.split(' ')[1]
        
        # Verify token
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            if payload.get('type') != 'access':
                return _error('Invalid token type', 401)
            
            user_id = payload.get('user_id')
            from .models import NoticeUser
            user = NoticeUser.objects.get(id=user_id)
            
        except jwt.ExpiredSignatureError:
            return _error('Token expired', 401)
        except jwt.InvalidTokenError:
            return _error('Invalid token', 401)
        except NoticeUser.DoesNotExist:
            return _error('User not found', 404)
        
        return _success('Profile retrieved successfully',
                       user={
                           'id': user.id,
                           'email': user.email,
                           'display_name': user.display_name,
                           'photo_url': user.photo_url,
                           'auth_provider': user.auth_provider,
                           'email_verified': user.email_verified,
                           'google_verified': user.google_verified,
                           'created_at': user.created_at.isoformat()
                       })
        
    except Exception as e:
        return _error(f'Failed to get profile: {str(e)}', 500)
