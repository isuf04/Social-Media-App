# MiniSocial — High-Level Design (HLD)

## 1. System Overview

MiniSocial is an Instagram-inspired social media application implemented as a
decoupled full-stack system: a stateless JSON REST API (Django) consumed by a
React single-page application (SPA). The two servers share no session state;
all identity is carried in short-lived JWT access tokens issued by the API and
refreshed transparently by the SPA.

```
Browser (SPA)
    │  HTTPS / JSON + multipart
    ▼
React SPA (Vercel CDN)
    │  fetch() with Bearer token
    ▼
Django REST API (Render / Gunicorn)
    ├── JWT auth ──────────── SimpleJWT + token_blacklist
    ├── Business logic ─────── accounts · posts · follows · notifications
    ├── Image storage ──────── Cloudinary (upload → public_id stored in MySQL)
    └── Relational store ───── MySQL 8 / InnoDB / utf8mb4
```

## 2. Component Map

| Component | Technology | Responsibility |
|---|---|---|
| REST API | Django 6 + DRF 3.18 | Authentication, all business rules, DB queries |
| Token auth | SimpleJWT 5.5 + blacklist | Issue, refresh, and revoke JWT pairs |
| Database | MySQL 8 / InnoDB | Normalized relational store (BCNF) |
| Image CDN | Cloudinary | Upload, transform (auto quality/format), serve |
| SPA | React 19 + Vite | Routing, state, all UI |
| Styling | Tailwind CSS v4 | Utility-class UI, single CSS bundle |
| API client | fetch() + JWT interceptor | Auth, transparent refresh, error mapping |
| Static files | WhiteNoise | Serve Django admin and collected statics |
| Process mgr | Gunicorn | WSGI multi-worker serving |

## 3. Request Lifecycle (authenticated read)

```
1. Browser sends GET /api/feed/ with Authorization: Bearer <access>
2. Gunicorn worker receives the request
3. CORS middleware adds Access-Control-Allow-Origin
4. WhiteNoise passes non-static request downstream
5. JWTAuthentication verifies signature and expiry, sets request.user
6. IsAuthenticated permission check passes
7. FeedView.get_queryset() runs two SQL queries:
     Q1: SELECT followed_id FROM follows WHERE follower_id = {user}
     Q2: SELECT posts.* + COUNT(likes) + ... FROM posts
         JOIN users ... WHERE author_id IN ({ids}) | author_id = {user}
         ORDER BY created_at DESC LIMIT 10
8. PostSerializer renders each post with author block + engagement counts
9. DRF returns paginated JSON 200
10. SPA renders PostCard components
```

## 4. Image Upload Lifecycle

```
1. User selects a file; SPA shows a local preview via URL.createObjectURL()
2. POST /api/posts/ with multipart body (caption + image file)
3. DRF ImageField runs Pillow decode check
4. validate_image_upload() checks declared MIME type AND magic bytes
5. transaction.atomic(): insert post row
6. cloudinary.uploader.upload() streams file to Cloudinary CDN
7. Store returned public_id in post_images.public_id (not the full URL)
8. On read, build_url(public_id, fetch_format=auto, quality=auto)
   returns a WebP/AVIF URL negotiated per browser
```

## 5. Notification Lifecycle

```
Like / Comment / Follow action reaches a view
  → NotificationService.notify(recipient, actor, verb, post)
       if recipient == actor: return   (no self-notification)
       Notification.objects.get_or_create(...)  (deduplicates)
Undo action (unlike / comment delete / unfollow)
  → NotificationService.remove(actor, verb, recipient, post)
Recipient fetches GET /api/notifications/
  → filtered by recipient=request.user (privacy by construction)
  → ordered -created_at, paginated, joined actor+post in one query
```

## 6. Security Architecture

- **Authentication:** JWT Bearer, 60-min access / 7-day refresh with rotation and blacklist
- **Authorization:** `IsAuthenticated` on all endpoints; `IsOwnerOrReadOnly` for post/profile mutations; `IsCommentAuthorOrPostOwner` for comment delete moderation
- **Object-level privacy:** notification and profile detail views filter by `recipient=request.user` / `pk` — foreign ids return 404, not 403
- **Input validation:** DRF serializers validate all fields; image validation checks both declared content-type and magic bytes; password policy via Django validators with username/email similarity context
- **Rate limiting:** 100 req/min anonymous, 1200 req/min authenticated (DRF throttles)
- **Secret handling:** no defaults for `SECRET_KEY`; all credentials in `os.environ`; `.env` git-ignored
- **Transport:** HTTPS enforced in production via `SECURE_SSL_REDIRECT`; HSTS 1 year
- **CORS:** explicit origin whitelist from env var, no wildcard

## 7. Scalability Notes (learning context)

The design is intentionally simple. Bottlenecks if the app grew large would be:
- Feed query joins across followers and posts (fix: Redis-cached feed or fan-out on write)
- Per-request COUNT aggregates for profile counts (fix: denormalized counters with signal updates)
- Cloudinary upload in the request thread (fix: background task via Celery + S3 direct upload)
- Single Gunicorn web service (fix: horizontal scaling behind a load balancer)

None of these are needed at learning-project scale and introducing them would obscure the core patterns.
