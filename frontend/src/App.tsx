import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { BottomNav } from "./components/BottomNav";

import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { HomeFeedPage } from "./pages/HomeFeedPage";
import { MealDetailPage } from "./pages/MealDetailPage";
import { PostMealPage } from "./pages/PostMealPage";
import { MyOrdersPage } from "./pages/MyOrdersPage";
import { MyMealsPage } from "./pages/MyMealsPage";
import { MyMealDetailPage } from "./pages/MyMealDetailPage";
import { ProfilePage } from "./pages/ProfilePage";

import "./styles/components.css";
import "./styles/bottom-nav.css";
import "./styles/auth.css";
import "./styles/meal-detail.css";
import "./styles/orders.css";
import "./styles/profile.css";

function AppShell() {
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  // Bottom nav only makes sense once logged in, and not on the auth pages themselves.
  const showBottomNav = isAuthenticated && !["/login", "/register"].includes(location.pathname);

  return (
    <>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route
          path="/"
          element={
            <ProtectedRoute>
              <HomeFeedPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/meals/:mealId"
          element={
            <ProtectedRoute>
              <MealDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/post"
          element={
            <ProtectedRoute>
              <PostMealPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/orders"
          element={
            <ProtectedRoute>
              <MyOrdersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/my-meals"
          element={
            <ProtectedRoute>
              <MyMealsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/my-meals/:mealId"
          element={
            <ProtectedRoute>
              <MyMealDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>

      {showBottomNav && <BottomNav />}
    </>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
