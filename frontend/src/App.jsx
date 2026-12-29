import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";

import ChangePasswordPage  from "./pages/ChangePasswordPage";
import CreatePostPage      from "./pages/CreatePostPage";
import EditProfilePage     from "./pages/EditProfilePage";
import ExplorePage         from "./pages/ExplorePage";
import FollowListPage      from "./pages/FollowListPage";
import FollowRequestsPage  from "./pages/FollowRequestsPage";
import HashtagPage         from "./pages/HashtagPage";
import HomePage            from "./pages/HomePage";
import LoginPage           from "./pages/LoginPage";
import NotificationsPage   from "./pages/NotificationsPage";
import ProfilePage         from "./pages/ProfilePage";
import RecentlyViewedPage  from "./pages/RecentlyViewedPage";
import RegisterPage        from "./pages/RegisterPage";
import SavedPostsPage      from "./pages/SavedPostsPage";
import SearchPage          from "./pages/SearchPage";
import SettingsPage        from "./pages/SettingsPage";
import SuggestionsPage     from "./pages/SuggestionsPage";
import TwoFactorSetupPage  from "./pages/TwoFactorSetupPage";

const P = ({ children }) => <ProtectedRoute>{children}</ProtectedRoute>;

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen text-gray-900" style={{ background: "#f8f8f8" }}>
          <Navbar />
          <main className="mx-auto max-w-xl px-4 py-6">
            <Routes>
              <Route path="/login"    element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              <Route path="/"                        element={<P><HomePage /></P>} />
              <Route path="/explore"                 element={<P><ExplorePage /></P>} />
              <Route path="/posts/new"               element={<P><CreatePostPage /></P>} />
              <Route path="/posts/saved"             element={<P><SavedPostsPage /></P>} />
              <Route path="/profile/edit"            element={<P><EditProfilePage /></P>} />
              <Route path="/change-password"         element={<P><ChangePasswordPage /></P>} />
              <Route path="/settings"                element={<P><SettingsPage /></P>} />
              <Route path="/2fa-setup"               element={<P><TwoFactorSetupPage /></P>} />
              <Route path="/follow-requests"         element={<P><FollowRequestsPage /></P>} />
              <Route path="/suggestions"             element={<P><SuggestionsPage /></P>} />
              <Route path="/recently-viewed"         element={<P><RecentlyViewedPage /></P>} />
              <Route path="/users/:userId"           element={<P><ProfilePage /></P>} />
              <Route path="/users/:userId/followers" element={<P><FollowListPage mode="followers" /></P>} />
              <Route path="/users/:userId/following" element={<P><FollowListPage mode="following" /></P>} />
              <Route path="/search"                  element={<P><SearchPage /></P>} />
              <Route path="/notifications"           element={<P><NotificationsPage /></P>} />
              <Route path="/hashtag/:tag"            element={<P><HashtagPage /></P>} />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
