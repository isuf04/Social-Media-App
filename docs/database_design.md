# MiniSocial — Approved Database Design (MySQL 8, InnoDB, Django ORM)

Reference target for all Django models and migrations. Every table is in BCNF;
no denormalization exists anywhere in the schema. Counts (likes, followers,
following) are always computed with aggregate queries, never stored.

Conventions: InnoDB, `utf8mb4` / `utf8mb4_0900_ai_ci`, surrogate `BIGINT` PKs,
`DATETIME(6)` timestamps. Composite candidate keys are enforced as UNIQUE
constraints because Django requires single-column PKs.

## Tables

- `users` — custom user model (`accounts.User`). PK `id`; unique `username`,
  unique `email`, hashed `password`, `first_name`, `last_name`, `is_active`,
  `is_staff`, `date_joined`, `last_login`.
- `user_profiles` — `accounts.Profile`. PK `id`; UNIQUE FK `user_id` → users
  (CASCADE); `bio` VARCHAR(500) NULL; `avatar_public_id` VARCHAR(255) NULL;
  `created_at`, `updated_at`. URLs are derived from the public id (3NF).
- `posts` — PK `id`; FK `author_id` → users (CASCADE, NOT NULL); `caption`
  TEXT NOT NULL; `created_at`, `updated_at` NULL.
- `post_images` — PK `id`; UNIQUE FK `post_id` → posts (CASCADE); `public_id`
  VARCHAR(255); `created_at`. UNIQUE(post_id) enforces at-most-one image per
  post while leaving room for multi-image later.
- `post_likes` — PK `id`; FKs `user_id` → users, `post_id` → posts (CASCADE);
  `created_at`; UNIQUE(user_id, post_id) forbids double likes.
- `comments` — PK `id`; FKs `post_id` → posts, `author_id` → users (CASCADE);
  `content` TEXT NOT NULL; `created_at`, `updated_at` NULL.
- `follows` — PK `id`; FKs `follower_id`, `followed_id` → users (CASCADE);
  `created_at`; UNIQUE(follower_id, followed_id) forbids double follows;
  CHECK (follower_id <> followed_id) forbids self-follows.
- `notifications` — PK `id`; FKs `recipient_id`, `actor_id` → users,
  nullable FK `post_id` → posts (all CASCADE); `verb` ENUM('like','comment',
  'follow'); `is_read` BOOL default 0; `created_at`.

## Relationship model

| Relationship | Type | Cardinality | Participation |
|---|---|---|---|
| users — user_profiles | 1:1 | 1 : 0..1 | total on profile side |
| users — posts | 1:N | 1 : 0..N | total on post side |
| posts — post_images | constrained 1:1 | 1 : 0..1 | total on image side |
| users ↔ posts via post_likes | M:N (associative) | resolved | partial both sides |
| users ↔ posts via comments | M:N (associative) | resolved | partial both sides |
| users ↔ users via follows | directed M:N | resolved | partial both sides |
| users — notifications (recipient/actor) | 1:N | 1 : 0..N | total on notification side |
| posts — notifications | 1:N | 1 : 0..N | nullable FK |

## Normalization summary

- 1NF: images moved out of posts into `post_images`; follower lists moved out
  of users into `follows`; no repeating groups or multivalued columns anywhere.
- 2NF: the two composite-key tables (`post_likes`, `follows`) carry only
  `created_at`, which depends on the whole key pair; no partial dependencies.
- 3NF: no transitive dependencies — e.g. no `author_username` on posts
  (`post_id → author_id → username`), and Cloudinary URLs are derived from
  `public_id` rather than stored.
- BCNF: every non-trivial determinant (`id`, `username`, `email`, `post_id`,
  `(user_id, post_id)`, `(follower_id, followed_id)`) is a candidate key.

## Business rules as constraints

- Double like: UNIQUE(user_id, post_id) on `post_likes`.
- Double follow: UNIQUE(follower_id, followed_id) on `follows`.
- Self-follow: CHECK plus serializer validation (clean 400 to the client).
- Posts/comments always reference valid users: NOT NULL FKs to `users`.
- No orphans: ON DELETE CASCADE on every child table.
- At most one image per post: UNIQUE(post_id) on `post_images`.
- Counts never disagree with rows: nothing cached, always aggregated.

## Target DDL (reference; Django migrations generate the real schema)

```sql
CREATE TABLE users (
  id           BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  username     VARCHAR(150) NOT NULL,
  email        VARCHAR(254) NOT NULL,
  password     VARCHAR(128) NOT NULL,
  first_name   VARCHAR(150) NOT NULL DEFAULT '',
  last_name    VARCHAR(150) NOT NULL DEFAULT '',
  is_active    TINYINT(1)    NOT NULL DEFAULT 1,
  is_staff     TINYINT(1)    NOT NULL DEFAULT 0,
  date_joined  DATETIME(6)   NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  last_login   DATETIME(6)   NULL,
  UNIQUE KEY uq_users_username (username),
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE user_profiles (
  id                BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id           BIGINT UNSIGNED NOT NULL,
  bio               VARCHAR(500) NULL,
  avatar_public_id  VARCHAR(255) NULL,
  created_at        DATETIME(6) NOT NULL,
  updated_at        DATETIME(6) NOT NULL,
  UNIQUE KEY uq_profiles_user (user_id),
  CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE posts (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  author_id   BIGINT UNSIGNED NOT NULL,
  caption     TEXT NOT NULL,
  created_at  DATETIME(6) NOT NULL,
  updated_at  DATETIME(6) NULL,
  CONSTRAINT fk_posts_author FOREIGN KEY (author_id) REFERENCES users (id) ON DELETE CASCADE,
  INDEX idx_posts_author_created (author_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE post_images (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  post_id     BIGINT UNSIGNED NOT NULL,
  public_id   VARCHAR(255) NOT NULL,
  created_at  DATETIME(6) NOT NULL,
  UNIQUE KEY uq_images_post (post_id),
  CONSTRAINT fk_images_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE post_likes (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id     BIGINT UNSIGNED NOT NULL,
  post_id     BIGINT UNSIGNED NOT NULL,
  created_at  DATETIME(6) NOT NULL,
  UNIQUE KEY uq_likes_user_post (user_id, post_id),
  CONSTRAINT fk_likes_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_likes_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE comments (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  post_id     BIGINT UNSIGNED NOT NULL,
  author_id   BIGINT UNSIGNED NOT NULL,
  content     TEXT NOT NULL,
  created_at  DATETIME(6) NOT NULL,
  updated_at  DATETIME(6) NULL,
  CONSTRAINT fk_comments_post    FOREIGN KEY (post_id)   REFERENCES posts (id) ON DELETE CASCADE,
  CONSTRAINT fk_comments_author  FOREIGN KEY (author_id) REFERENCES users (id) ON DELETE CASCADE,
  INDEX idx_comments_post_created (post_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE follows (
  id           BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  follower_id  BIGINT UNSIGNED NOT NULL,
  followed_id  BIGINT UNSIGNED NOT NULL,
  created_at   DATETIME(6) NOT NULL,
  UNIQUE KEY uq_follows_pair (follower_id, followed_id),
  CONSTRAINT chk_no_self_follow CHECK (follower_id <> followed_id),
  CONSTRAINT fk_follows_follower FOREIGN KEY (follower_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_follows_followed FOREIGN KEY (followed_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE notifications (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  recipient_id  BIGINT UNSIGNED NOT NULL,
  actor_id      BIGINT UNSIGNED NOT NULL,
  verb          ENUM('like','comment','follow') NOT NULL,
  post_id       BIGINT UNSIGNED NULL,
  is_read       TINYINT(1) NOT NULL DEFAULT 0,
  created_at    DATETIME(6) NOT NULL,
  CONSTRAINT fk_notifications_recipient FOREIGN KEY (recipient_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_notifications_actor     FOREIGN KEY (actor_id)     REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_notifications_post      FOREIGN KEY (post_id)      REFERENCES posts (id) ON DELETE CASCADE,
  INDEX idx_notifications_recipient_unread (recipient_id, is_read, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
```

## Indexing strategy

| Query | Index |
|---|---|
| Login/register by username or email | unique indexes on `users.username`, `users.email` |
| Profile post listing, newest first | `posts(author_id, created_at)` composite |
| Feed join (follows → posts) | `follows(follower_id, …)` prefix + posts composite |
| Pair like lookup / per-post counts | UNIQUE(user_id, post_id) + FK index on `post_id` |
| Comment thread per post | `comments(post_id, created_at)` composite |
| Following list / feed source | `follows(follower_id, followed_id)` prefix |
| Follower list | FK index on `follows.followed_id` |
| Username prefix search | unique index on `users.username` (range scan) |
| Unread notifications | `notifications(recipient_id, is_read, created_at)` |
| Post image lookup | UNIQUE(post_id) doubles as the index |

Composite indexes exist because those queries always filter by user/author and
sort by recency; the composite returns rows in rendering order without a
filesort. Excess indexing is deliberately avoided: likes and follows are the
hottest write tables, and every extra index taxes every like/unlike and
follow/unfollow.

## Django mapping notes

Each table becomes one model. Composite uniques become
`Meta.constraints.UniqueConstraint(fields=[...], name=...)`. `post_likes` and
`follows` are plain models (not `ManyToManyField.through`) so API views control
them explicitly. Approved open decisions: delete a comment's notification when
the comment is deleted; add UNIQUE(recipient_id, actor_id, verb, post_id) to
dedupe notification spam; login by username.
