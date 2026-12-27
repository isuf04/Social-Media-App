export default function Navbar() {
  return (
    <header className="sticky top-0 border-b border-gray-200 bg-white">
      <nav className="mx-auto flex h-14 max-w-2xl items-center justify-between px-4">
        <span className="text-lg font-semibold tracking-tight">MiniSocial</span>
        <div className="flex items-center gap-3 text-sm">
          {/* Login and Register buttons arrive with the authentication phase. */}
          <span className="text-gray-400">Auth coming next</span>
        </div>
      </nav>
    </header>
  );
}
