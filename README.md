# MiniSocial

An Instagram-inspired mini social network built to learn real-world backend,
database and frontend development.

- **Backend:** Django + Django REST Framework + SimpleJWT, MySQL 8
- **Frontend:** React (Vite) + Tailwind CSS, plain JavaScript, fetch-based API client
- **Database design:** `docs/database_design.md` (approved, normalized, BCNF)
- **Postman collections:** `docs/postman/` (one per feature module)

## Repository layout

```
mini_social_media/
├── backend/                  # Django project (API server)
│   ├── .venv/                # Python virtual environment (git-ignored)
│   ├── .env / .env.example   # real secrets / committed template
│   ├── requirements.txt      # pinned backend dependencies
│   ├── manage.py             # Django management entry point
│   ├── mini_social/          # project package: settings, urls, views, wsgi/asgi
│   ├── accounts/             # custom user + profile, permissions, serializers
│   ├── posts/                # posts, images, likes, comments, feed
│   ├── follows/              # follow relationships
│   └── notifications/        # notification records and service
├── frontend/                 # Vite + React + Tailwind SPA
│   ├── index.html            # single HTML entry the SPA mounts into
│   ├── vite.config.js        # Vite build + Tailwind plugin + /api dev proxy
│   └── src/
│       ├── main.jsx          # React root render
│       ├── App.jsx           # router and page routes
│       ├── index.css         # Tailwind entry
│       ├── api/client.js     # fetch wrapper with JWT attach/refresh/retry
│       ├── hooks/            # usePaginatedList shared list hook
│       ├── context/          # AuthContext (current user, login/logout)
│       ├── components/       # Navbar, PostCard, LikeButton, CommentSection,
│       │                     # FollowButton, UserCard, ProfileHeader,
│       │                     # NotificationCard, Avatar, ProtectedRoute
│       └── pages/           # Login, Register, Home feed, Create post,
│                           # Profile, Edit profile, Search, Notifications,
│                           # Followers/Following
└── docs/                     # design documents and Postman collections
```

## Running the backend (from `backend/`)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver      # http://127.0.0.1:8000
```

Required `backend/.env` variables are listed in `backend/.env.example`
(MySQL credentials, Django secret key, Cloudinary credentials).

## Running the frontend (from `frontend/`)

```powershell
npm install
npm run dev                     # http://localhost:5173
npm run build                   # production bundle
```

## API surface

Auth: `/api/auth/register|login|logout|me/`, `/api/auth/token/refresh/`.
Users: `/api/users/`, `/api/users/me/` (GET/PATCH), `/api/users/{id}/`,
`/api/users/search/?q=`, `/api/users/{id}/posts|followers|following/`,
`/api/users/{id}/follow/` (POST/DELETE/GET).
Posts: `/api/posts/` (GET/POST), `/api/posts/{id}/` (GET/PATCH/DELETE),
`/api/posts/{id}/like/`, `/api/posts/{id}/comments/`, `/api/comments/{id}/`.
Feed and notifications: `/api/feed/`, `/api/notifications/`,
`/api/notifications/{id}/read/`.
Health check: `GET /api/health/`.
