// Shows a user's Cloudinary avatar, or their username initial when they
// have not uploaded one. Used by the navbar, cards and profile header.

export default function Avatar({ user, className = "h-10 w-10" }) {
  if (user && user.avatar_url) {
    return (
      <img
        src={user.avatar_url}
        alt={user.username}
        className={`${className} rounded-full object-cover`}
      />
    );
  }
  const initial = (user?.username || "?").slice(0, 1).toUpperCase();
  return (
    <div
      className={`${className} flex items-center justify-center rounded-full bg-gray-300 font-semibold text-gray-700`}
      aria-hidden="true"
    >
      {initial}
    </div>
  );
}
