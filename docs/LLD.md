# MiniSocial — Low-Level Design (LLD)

## 1. Backend App Structure

```
backend/
├── mini_social/           # Django project package
│   ├── settings.py        # All config driven by env vars; WhiteNoise + security headers
│   ├── urls.py            # Root router: /api/auth|users|posts|feed|notifications|health
│   ├── views.py           # HealthCheckView (unauthenticated)
│   ├── wsgi.py            # WSGI entry for Gunicorn
│   └── asgi.py            # ASGI entry (unused; available for future async workers)
├── accounts/              # Custom user model, profiles, authentication, search
│   ├── models.py          # User(AbstractUser) + Profile(OneToOne); db_table = users / user_profiles
│   ├── serializers.py     # RegisterSerializer · LoginSerializer · UserSerializer
│   │                      # ProfileSerializer · ProfileUpdateSerializer · UserSummarySerializer
│   │                      # author_summary() helper function (DRY)
│   ├── views.py           # RegisterView · LoginView · LogoutView · MeView
│   │                      # UserListView · UserSearchView · UserDetailView · OwnProfileView
│   ├── permissions.py     # IsOwnerOrReadOnly · IsCommentAuthorOrPostOwner
│   ├── services.py        # CloudinaryImageStorage · ImageUploadError · has_allowed_image_signature
│   ├── validators.py      # validate_image_upload() — shared by avatar and post image fields
│   ├── signals.py         # post_save → create_profile_for_new_user
│   ├── urls.py            # /api/auth/* and /api/users/*
│   └── tests.py           # 25 tests: auth · profile · counts · search · payload privacy
├── posts/                 # Posts, images, likes, comments, feed
│   ├── models.py          # Post · PostImage · PostLike · Comment; Post.get_image() safe accessor
│   ├── serializers.py     # PostSerializer · PostWriteSerializer · CommentSerializer · CommentWriteSerializer
│   ├── views.py           # PostListCreateView · PostDetailView · UserPostsView · FeedView
│   │                      # PostLikeView (GET/POST/DELETE) · CommentListCreateView · CommentDetailView
│   │                      # annotate_post_queryset() helper (DRY)
│   ├── urls.py            # /api/posts/* · /api/feed/ · /api/comments/* · /api/users/{id}/posts/
│   └── tests.py           # 36 tests: CRUD · ownership · image · likes · comments · feed · integrity · query budget
├── follows/               # Follow relationships
│   ├── models.py          # Follow; UniqueConstraint + CheckConstraint (self-follow blocked)
│   ├── views.py           # FollowToggleView · FollowersListView · FollowingListView
│   ├── urls.py            # /api/users/{id}/follow|followers|following/
│   └── tests.py           # 12 tests: follow · duplicate · self-follow · lists · DB integrity
└── notifications/         # Notification events
    ├── models.py          # Notification; Verb enum; UniqueConstraint dedupe; composite index
    ├── services.py        # NotificationService.notify() · NotificationService.remove()
    ├── serializers.py     # NotificationSerializer
    ├── views.py           # NotificationListView · NotificationMarkReadView
    ├── urls.py            # /api/notifications/*
    └── tests.py           # 11 tests: creation rules · self-action skip · undo · endpoint privacy
```

## 2. Database Schema (abbreviated)

```
users                 PK id | username UQ | email UQ | password | ...
user_profiles         PK id | user_id UQ FK→users CASCADE | bio | avatar_public_id
posts                 PK id | author_id FK→users CASCADE | caption | created_at | updated_at
post_images           PK id | post_id UQ FK→posts CASCADE | public_id
post_likes            PK id | user_id FK→users | post_id FK→posts | UNIQUE(user_id, post_id)
comments              PK id | post_id FK→posts | author_id FK→users | content | timestamps
follows               PK id | follower_id FK→users | followed_id FK→users
                      | UNIQUE(follower_id, followed_id) | CHECK(follower_id <> followed_id)
notifications         PK id | recipient_id FK→users | actor_id FK→users | verb | post_id? FK→posts
                      | is_read | created_at | UNIQUE(recipient_id, actor_id, verb, post_id)
```

Indexes (beyond unique constraints):
- `idx_posts_author_created` — `(author_id, created_at)` for profile post listing and feed join
- `idx_comments_post_created` — `(post_id, created_at)` for comment thread listing
- `idx_notif_recipient_unread` — `(recipient_id, is_read, created_at)` for notification inbox

## 3. Key Design Patterns

| Pattern | Where used | Why |
|---|---|---|
| Custom permission class | `IsOwnerOrReadOnly`, `IsCommentAuthorOrPostOwner` | Single place for object-level auth rules |
| Service class | `CloudinaryImageStorage`, `NotificationService` | Encapsulates external system interaction |
| Signal | `create_profile_for_new_user` | 1:1 profile always created with user |
| `get_or_create` + DB unique | Follow, Notification | Idempotent writes + storage-layer dedup |
| `select_related` | All list querysets | Prevents N+1 on author/profile/image joins |
| Annotation | `annotate_post_queryset()` | Page-wide COUNT in one SQL query |
| `transaction.atomic()` | Post create/update | Multi-row mutation is all-or-nothing |
| Magic-byte validation | `has_allowed_image_signature()` | Rejects relabeled non-image files |

## 4. Frontend Component Tree

```
App
├── AuthProvider (context)
├── BrowserRouter
│   ├── Navbar (reads user from context)
│   └── Routes
│       ├── /login         → LoginPage
│       ├── /register      → RegisterPage
│       └── ProtectedRoute (redirects if no session)
│           ├── /          → HomePage → [PostCard]
│           ├── /posts/new → CreatePostPage
│           ├── /users/:id → ProfilePage → ProfileHeader + [PostCard]
│           ├── /profile/edit → EditProfilePage
│           ├── /users/:id/followers|following → FollowListPage → [UserCard]
│           ├── /search    → SearchPage → [UserCard]
│           └── /notifications → NotificationsPage → [NotificationCard]
│
PostCard
├── Avatar
├── LikeButton     (owns liked/count state)
└── CommentSection → [Avatar + text]

ProfileHeader
├── Avatar
└── FollowButton   (owns following state)
```

## 5. API Endpoint Reference

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/health/` | None | Backend liveness check |
| POST | `/api/auth/register/` | None | Create account, returns JWT pair |
| POST | `/api/auth/login/` | None | Exchange credentials for JWT pair |
| POST | `/api/auth/logout/` | ✓ | Blacklist refresh token |
| POST | `/api/auth/token/refresh/` | None | Exchange refresh for new access token |
| GET | `/api/auth/me/` | ✓ | Current user identity fields |
| GET | `/api/users/` | ✓ | Paginated user list |
| GET | `/api/users/search/?q=` | ✓ | Case-insensitive username search |
| GET | `/api/users/me/` | ✓ | Own full profile with counts |
| PATCH | `/api/users/me/` | ✓ | Update bio or avatar |
| GET | `/api/users/{id}/` | ✓ | Public profile with follow state |
| GET | `/api/users/{id}/posts/` | ✓ | Paginated posts for one user |
| POST/DELETE/GET | `/api/users/{id}/follow/` | ✓ | Follow, unfollow, or check follow status |
| GET | `/api/users/{id}/followers/` | ✓ | Users following this user |
| GET | `/api/users/{id}/following/` | ✓ | Users this user follows |
| GET | `/api/feed/` | ✓ | Personalized feed (followed + own) |
| GET | `/api/posts/` | ✓ | All posts paginated |
| POST | `/api/posts/` | ✓ | Create post (caption and/or image) |
| GET | `/api/posts/{id}/` | ✓ | Single post detail |
| PATCH | `/api/posts/{id}/` | ✓ Owner | Update caption or image |
| DELETE | `/api/posts/{id}/` | ✓ Owner | Delete post and all engagement rows |
| POST/DELETE/GET | `/api/posts/{id}/like/` | ✓ | Like, unlike, or check like status |
| GET | `/api/posts/{id}/comments/` | ✓ | Paginated comment thread |
| POST | `/api/posts/{id}/comments/` | ✓ | Add comment |
| PATCH | `/api/comments/{id}/` | ✓ Author | Edit comment content |
| DELETE | `/api/comments/{id}/` | ✓ Author or post owner | Delete comment |
| GET | `/api/notifications/` | ✓ | Own notifications paginated |
| PATCH | `/api/notifications/{id}/read/` | ✓ Recipient | Mark one notification read |

## 6. Test Coverage Summary

94 automated tests grouped across four apps:

| Suite | Tests | Covers |
|---|---|---|
| RegistrationTests | 7 | Register, duplicate, weak password, hash |
| LoginTests | 2 | Credentials, wrong password |
| AuthenticatedUserTests | 2 | Me, 401 |
| TokenLifecycleTests | 4 | Refresh, blacklist, 401 |
| ProfileEndpointTests | 7 | Profile payload, bio, avatar rejection, auth |
| ProfileCountsTests | 2 | Counts derived from rows, not stored |
| UserSearchTests | 4 | Partial match, case, empty, 401 |
| PayloadPrivacyTests | 2 | No email/password in list/search responses |
| PostCrudTests | 11 | Create, author lock, empty, type rejection, auth, list, detail, 404, update, non-owner 403, cascade delete |
| LikeEndpointTests | 5 | Like, duplicate, unlike, status, payload, 404 |
| CommentEndpointTests | 9 | Create, isolation, empty, author edit, owner-edit-block, author delete, owner moderation, stranger 403, 401 |
| FeedEndpointTests | 5 | Filter, own-posts, ordering, payload fields, 401 |
| FeedQueryBudgetTests | 1 | ≤6 queries for a 3-post feed page |
| DatabaseIntegrityTests | 5 | Unique like, FK existence, duplicate notification, user cascade, post cascade |
| FollowEndpointTests | 9 | Follow, duplicate, self-follow, status, unfollow, 404, followers list, following list, 401 |
| FollowDatabaseIntegrityTests | 3 | Unique constraint, check constraint, FK existence |
| NotificationCreationTests | 7 | Like, no self-notify, unlike undo, comment + undo, no self-comment, follow + undo, dedupe |
| NotificationEndpointTests | 4 | Own-only list, mark-read, foreign 404, 401 |
