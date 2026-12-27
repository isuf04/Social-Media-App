# MiniSocial

An Instagram-inspired mini social network built to learn real-world backend,
database and frontend development.

- **Backend:** Django + Django REST Framework + SimpleJWT, MySQL 8
- **Frontend:** React (Vite) + Tailwind CSS, plain JavaScript
- **Database design:** `docs/database_design.md` (approved, normalized, BCNF)

## Repository layout

```
mini_social_media/
├── backend/                  # Django project (API server)
│   ├── .venv/                # Python virtual environment (git-ignored)
│   ├── .env                  # Real secrets, machine-local (git-ignored)
│   ├── .env.example          # Template for the env vars above
│   ├── requirements.txt      # Pinned backend dependencies
│   ├── manage.py             # Django management entry point
│   ├── mini_social/          # Project package: settings, urls, wsgi/asgi
│   ├── accounts/             # Custom user + profile (auth, profiles, search)
│   ├── posts/                # Posts, images, likes, comments, feed
│   ├── follows/              # Follow relationships
│   └── notifications/        # Notification records
├── frontend/                 # Vite + React + Tailwind app (SPA)
│   ├── index.html            # Single HTML entry the SPA mounts into
│   ├── package.json          # npm scripts and dependencies
│   ├── vite.config.js        # Vite build + dev-server proxy to Django
│   └── src/
│       ├── main.jsx          # React root render
│       ├── App.jsx           # Top-level layout composition
│       ├── index.css         # Tailwind entry
│       ├── api/              # Axios client (single API base URL)
│       ├── components/       # Reusable presentational components
│       ├── pages/            # Screen-level components
│       ├── context/          # React context providers (auth comes later)
│       ├── hooks/            # Shared custom hooks (later phases)
│       └── utils/            # Small pure helpers (later phases)
├── docs/                     # Approved design documents
└── .gitignore
```

## Backend commands (run from `backend/`)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check          # validate settings without touching the DB
python manage.py migrate        # apply migrations (needs .env DB values)
python manage.py runserver      # serve API at http://127.0.0.1:8000
```

Required `backend/.env` variables are listed in `backend/.env.example`.

## Frontend commands (run from `frontend/`)

```powershell
npm install
npm run dev                     # dev server at http://localhost:5173
npm run build                   # production bundle
```

## Health check

- API: `GET http://127.0.0.1:8000/api/health/`
- SPA home page calls the same endpoint to prove connectivity.
