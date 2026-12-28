// Renders one post with its author block, optional image, like button and
// expandable comments. The post owner additionally sees edit/delete controls.

import { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import Avatar from "./Avatar";
import CommentSection from "./CommentSection";
import LikeButton from "./LikeButton";

export default function PostCard({ post, currentUser, onPostRemoved }) {
  const [caption, setCaption] = useState(post.caption);
  const [editing, setEditing] = useState(false);
  const [draftCaption, setDraftCaption] = useState(post.caption);
  const [showComments, setShowComments] = useState(false);

  const isOwner = currentUser && post.author.id === currentUser.id;

  async function saveCaption() {
    try {
      await api(`/posts/${post.id}/`, {
        method: "PATCH",
        json: { caption: draftCaption },
      });
      setCaption(draftCaption);
      setEditing(false);
    } catch {
      alert("The post could not be updated.");
    }
  }

  async function deletePost() {
    if (!window.confirm("Delete this post?")) return;
    try {
      await api(`/posts/${post.id}/`, { method: "DELETE" });
      onPostRemoved(post.id);
    } catch {
      alert("The post could not be deleted.");
    }
  }

  return (
    <article className="mb-4 rounded-lg border border-gray-200 bg-white">
      <header className="flex items-center gap-3 px-4 py-3">
        <Link to={`/users/${post.author.id}`}>
          <Avatar user={post.author} className="h-10 w-10" />
        </Link>
        <div className="flex-1">
          <Link
            to={`/users/${post.author.id}`}
            className="font-medium text-gray-900 hover:underline"
          >
            {post.author.username}
          </Link>
          <p className="text-xs text-gray-400">
            {new Date(post.created_at).toLocaleString()}
          </p>
        </div>
        {isOwner && (
          <div className="flex gap-2 text-xs">
            <button
              type="button"
              onClick={() => {
                setDraftCaption(caption);
                setEditing(true);
              }}
              className="rounded-md border border-gray-300 px-2 py-1 font-medium text-gray-700"
            >
              Edit
            </button>
            <button
              type="button"
              onClick={deletePost}
              className="rounded-md border border-red-200 px-2 py-1 font-medium text-red-600"
            >
              Delete
            </button>
          </div>
        )}
      </header>

      {editing ? (
        <div className="px-4 pb-3">
          <textarea
            value={draftCaption}
            onChange={(event) => setDraftCaption(event.target.value)}
            rows={3}
            className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
          <div className="mt-2 flex gap-2">
            <button
              type="button"
              onClick={saveCaption}
              className="rounded-md bg-blue-600 px-3 py-1 text-sm font-medium text-white"
            >
              Save
            </button>
            <button
              type="button"
              onClick={() => setEditing(false)}
              className="rounded-md border border-gray-300 px-3 py-1 text-sm font-medium text-gray-700"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        caption && <p className="px-4 pb-3 text-sm">{caption}</p>
      )}

      {post.image_url && (
        <img
          src={post.image_url}
          alt="Post"
          className="max-h-[512px] w-full object-cover"
        />
      )}

      <footer className="flex items-center gap-2 px-4 py-2">
        <LikeButton
          postId={post.id}
          likedByMe={post.liked_by_me}
          likeCount={post.like_count}
        />
        <button
          type="button"
          onClick={() => setShowComments((visible) => !visible)}
          className="rounded-md px-2 py-1 text-sm font-medium text-gray-600 hover:text-gray-900"
        >
          💬 {post.comments_count}
        </button>
      </footer>

      {showComments && <CommentSection postId={post.id} />}
    </article>
  );
}
