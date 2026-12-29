// Circular avatar — shows the Cloudinary photo or a coloured initial.
// Pass ring={true} to show the gradient border (used on profile headers).

const GRADIENT_COLORS = [
  "from-orange-400 to-pink-500",
  "from-purple-500 to-indigo-500",
  "from-pink-500 to-rose-500",
  "from-teal-400 to-cyan-500",
  "from-amber-400 to-orange-500",
];

function colorFor(username = "") {
  const code = (username.charCodeAt(0) || 0) + (username.charCodeAt(1) || 0);
  return GRADIENT_COLORS[code % GRADIENT_COLORS.length];
}

export default function Avatar({ user, className = "h-10 w-10", ring = false }) {
  const inner = user?.avatar_url ? (
    <img
      src={user.avatar_url}
      alt={user?.username}
      className={`${className} rounded-full object-cover`}
    />
  ) : (
    <div
      className={`${className} flex items-center justify-center rounded-full bg-gradient-to-br ${colorFor(user?.username)} font-semibold text-white text-sm select-none`}
    >
      {(user?.username || "?").slice(0, 1).toUpperCase()}
    </div>
  );

  if (ring) {
    return (
      <div className="avatar-ring" style={{ display: "inline-block" }}>
        {inner}
      </div>
    );
  }
  return inner;
}
