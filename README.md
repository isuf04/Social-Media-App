# MiniSocial

A full-stack Instagram-inspired social media application built as a learning project
to demonstrate real-world backend development, normalized relational database design,
REST API design, JWT authentication, and React frontend development.

> **Status:** Complete and tested locally. Live deployment pending a production MySQL
> host (see [Deployment](#deployment)).

---

## Features

| Feature | Status |
|---|---|
| User registration and login | ✅ |
| JWT authentication (access + refresh + blacklist) | ✅ |
| User profiles with bio and avatar | ✅ |
| Profile picture upload (Cloudinary) | ✅ |
| Create, edit and delete posts | ✅ |
| Post image upload (Cloudinary) | ✅ |
| Like and unlike posts | ✅ |
| Add and delete comments | ✅ |
| Edit own comments | ✅ |
| Follow and unfollow users | ✅ |
| View followers and following lists | ✅ |
| Personalized home feed | ✅ |
| Search users by username | ✅ |
| Notifications (like, comment, follow) | ✅ |
| Mark notifications as read | ✅ |
| Rate limiting (brute-force protection) | ✅ |

---

## Technology Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.14 |
| **Backend framework** | Django 6.1 + Django REST Framework 3.18 |
| **Authentication** | SimpleJWT 5.5 (access + refresh + blacklist) |
| **Database** | MySQL 8 / InnoDB / utf8mb4 |
| **ORM** | Django ORM |
| **Image storage** | Cloudinary |
| **Static files** | WhiteNoise |
| **WSGI server** | Gunicorn |
| **Frontend framework** | React 19 (Vite, plain JavaScript) |
| **CSS** | Tailwind CSS v4 |
| **API communication** | fetch() with JWT attach/refresh/retry |
| **Routing** | React Router v7 |

---

## Architecture

```
Browser (React SPA)
    │  HTTPS / JSON + multipart
    ▼
Django REST API (Gunicorn)
    ├── JWT auth (SimpleJWT + blacklist)
    ├── business logic (accounts · posts · follows · notifications)
    ├── image upload ──────────────────── Cloudinary
    └── relational store ──────────────── MySQL 8 / InnoDB
```

Full architecture detail: [`docs/HLD.md`](docs/HLD.md)  
Implementation detail: [`docs/LLD.md`](docs/LLD.md)

---

## Database Design

The database is in Boyce-Codd Normal Form (BCNF). No counts are stored; every
aggregate is computed from the relationship tables to maintain data integrity.

```
users ──1:1── user_profiles
users ──1:N── posts ──1:1── post_images
users × posts ──M:N (via post_likes)
users × posts ──M:N (via comments)
users × users ──directed M:N (via follows)
users × users × posts ──N (via notifications)
```

Detailed schema, DDL, indexes, and normalization analysis: [`docs/database_design.md`](docs/database_design.md)

---

## Project Structure

```
mini_social_media/
├── backend/                  # Django REST API
│   ├── accounts/             # User model, profiles, auth, search
│   ├── posts/                # Posts, images, likes, comments, feed
│   ├── follows/              # Follow relationships
│   ├── notifications/        # Notification events and service
│   ├── mini_social/          # Django project: settings, urls, wsgi
│   ├── requirements.txt      # Pinned Python dependencies
│   ├── build.sh              # Render build script
│   ├── gunicorn.conf.py      # Gunicorn production config
│   └── .env.example          # Template for environment variables
├── frontend/                 # React SPA (Vite + Tailwind CSS)
│   ├── src/
│   │   ├── api/client.js     # fetch wrapper with JWT interceptor
│   │   ├── context/          # AuthContext
│   │   ├── hooks/            # usePaginatedList
│   │   ├── components/       # Navbar, PostCard, LikeButton, CommentSection,
│   │   │                     # FollowButton, UserCard, ProfileHeader, NotificationCard
│   │   └── pages/            # 9 page components
│   └── vercel.json           # Vercel SPA rewrite config
├── docs/
│   ├── database_design.md    # Full normalized schema + DDL
│   ├── HLD.md                # High-level design
│   ├── LLD.md                # Low-level design + API reference + test matrix
│   └── postman/              # 5 Postman collections (one per feature module)
└── render.yaml               # Render Blueprint for backend deployment
```

---

## Local Development Setup

### Prerequisites

- Python 3.12+
- Node.js 20+
- MySQL 8 running locally
- Cloudinary account (optional — image upload endpoints return a clear 400 without it)

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env — set SECRET_KEY, DB_*, and optionally CLOUDINARY_*
python manage.py migrate
python manage.py runserver
```

**MySQL setup (run once in MySQL client):**
```sql
CREATE DATABASE minisocial_app CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'minisocial_user'@'localhost' IDENTIFIED BY 'YourPassword';
GRANT ALL PRIVILEGES ON minisocial_app.* TO 'minisocial_user'@'localhost';
GRANT ALL PRIVILEGES ON test_minisocial_app.* TO 'minisocial_user'@'localhost';
FLUSH PRIVILEGES;
```

**Running tests:**
```bash
python manage.py test accounts posts follows notifications --verbosity 1
# Expected: 94 tests, 0 failures
```

### Frontend

```bash
cd frontend
npm install
# Optional: copy .env.example to .env and set VITE_API_BASE_URL for production
npm run dev       # dev server: http://localhost:5173
npm run build     # production bundle → dist/
```

---

## API Quick Reference

Base URL (local): `http://127.0.0.1:8000/api`

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/health/` | GET | — | Liveness check |
| `/auth/register/` | POST | — | Register, returns JWT pair |
| `/auth/login/` | POST | — | Login, returns JWT pair |
| `/auth/logout/` | POST | ✓ | Blacklist refresh token |
| `/auth/token/refresh/` | POST | — | Rotate tokens |
| `/auth/me/` | GET | ✓ | Current user identity |
| `/users/` | GET | ✓ | Paginated user list |
| `/users/search/?q=` | GET | ✓ | Username search |
| `/users/me/` | GET/PATCH | ✓ | Own profile |
| `/users/{id}/` | GET | ✓ | Public profile |
| `/users/{id}/follow/` | POST/DELETE/GET | ✓ | Follow / unfollow / status |
| `/users/{id}/followers/` | GET | ✓ | Follower list |
| `/users/{id}/following/` | GET | ✓ | Following list |
| `/feed/` | GET | ✓ | Personalized feed |
| `/posts/` | GET/POST | ✓ | List / create post |
| `/posts/{id}/` | GET/PATCH/DELETE | ✓ | Post detail / edit / delete |
| `/posts/{id}/like/` | POST/DELETE/GET | ✓ | Like / unlike / status |
| `/posts/{id}/comments/` | GET/POST | ✓ | Comments / add comment |
| `/comments/{id}/` | PATCH/DELETE | ✓ | Edit / delete comment |
| `/notifications/` | GET | ✓ | Own notifications |
| `/notifications/{id}/read/` | PATCH | ✓ | Mark read |

Full request/response schemas and example payloads: Postman collections in `docs/postman/`.

---

## Environment Variables

See [`backend/.env.example`](backend/.env.example) for the full annotated list.

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | ✅ | Django secret key (generate once) |
| `DEBUG` | ✅ | `True` local / `False` production |
| `ALLOWED_HOSTS` | ✅ | Comma-separated hostnames |
| `DB_NAME` | ✅ | MySQL database name |
| `DB_USER` | ✅ | MySQL username |
| `DB_PASSWORD` | ✅ | MySQL password |
| `DB_HOST` | ✅ | MySQL host |
| `DB_PORT` | ✅ | MySQL port (default 3306) |
| `CORS_ALLOWED_ORIGINS` | ✅ | Comma-separated frontend origins |
| `CLOUDINARY_CLOUD_NAME` | ⚠️ | Required for image uploads |
| `CLOUDINARY_API_KEY` | ⚠️ | Required for image uploads |
| `CLOUDINARY_API_SECRET` | ⚠️ | Required for image uploads |

Frontend: `VITE_API_BASE_URL` — set to the backend URL in production.

---

## Deployment

> ⚠️ **Deployment has not been verified live.** The instructions below are correct
> based on verified platform documentation, but actual deploy URLs are not yet available.
> Follow the steps, then update this section with live links.

### Backend → Render

1. Push this repository to GitHub.
2. Go to [render.com](https://render.com) → **New → Blueprint**.
3. Connect the GitHub repo — Render reads `render.yaml` automatically.
4. In the Render **Environment** panel, set all `DB_*`, `CLOUDINARY_*`, and
   `CORS_ALLOWED_ORIGINS` values (see `backend/.env.example`).
5. For MySQL: use **Aiven for MySQL** (aiven.io, $5/mo Developer tier) as the
   external database host, or deploy a self-hosted MySQL container on Render
   with a Render Disk (see [Render MySQL docs](https://render.com/docs/deploy-mysql)).
6. Click **Apply** and wait for the build (runs `build.sh`: install → collectstatic → migrate).
7. Verify: `curl https://<service>.onrender.com/api/health/` → `{"status":"ok"}`

### Frontend → Vercel

1. Go to [vercel.com](https://vercel.com) → **New Project** → import the GitHub repo.
2. Set **Root Directory** to `frontend`.
3. Add environment variable: `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`
4. Deploy — Vercel reads `frontend/vercel.json` for the SPA rewrite rule.
5. Verify: open the Vercel URL → register a user → create a post.

### Live URLs

| Service | URL |
|---|---|
| Backend API | _not yet deployed_ |
| Frontend SPA | _not yet deployed_ |

---

## Postman Collections

Import any of these from `docs/postman/` into Postman to test the live API:

- `minisocial_auth.postman_collection.json` — registration, login, refresh, logout
- `minisocial_profiles.postman_collection.json` — profiles, bio, avatar
- `minisocial_posts.postman_collection.json` — post CRUD, images
- `minisocial_likes_comments.postman_collection.json` — likes, comments
- `minisocial_follows.postman_collection.json` — follow system
- `minisocial_feed_search_notifications.postman_collection.json` — feed, search, notifications

---

## Learning Outcomes

This project covers the following backend engineering topics:

- Relational database design and normalization (1NF → BCNF)
- Django custom user model (defined before first migration)
- Django REST Framework serializers, generics, and viewsets
- Object-level permissions and permission composition
- JWT authentication, token rotation, and blacklisting
- File upload validation (magic bytes, MIME type, size limits)
- Cloudinary integration (upload, transform, deliver)
- Django signals for automatic related-object creation
- N+1 query prevention with `select_related` and ORM annotations
- Database constraints enforced at two levels: ORM and MySQL
- DRF throttling for brute-force protection
- Production static file serving with WhiteNoise
- CORS configuration for a decoupled SPA architecture
- Environment-variable–driven configuration with no hardcoded secrets
- 94-test automated suite covering auth, CRUD, ownership, cascade, and query budget

---

## License

MIT — see [LICENSE](LICENSE) if present, or use freely for learning and portfolio purposes.
