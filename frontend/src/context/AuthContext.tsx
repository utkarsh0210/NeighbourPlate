import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import * as authApi from "../api/auth";
import * as usersApi from "../api/users";
import { clearStoredToken, setStoredToken, getStoredToken, ApiError } from "../api/client";
import type { LoginInput, RegisterInput, UserProfile } from "../types";

interface AuthContextValue {
  user: UserProfile | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (input: LoginInput) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  // Starts true: on first load we don't yet know if a stored token is valid.
  const [isLoading, setIsLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setIsLoading(false);
      return;
    }
    try {
      const profile = await usersApi.getMyProfile();
      setUser(profile);
    } catch (err) {
      // Token was invalid/expired — the client interceptor already cleared it.
      if (err instanceof ApiError) {
        setUser(null);
      }
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = useCallback(
    async (input: LoginInput) => {
      const { access_token } = await authApi.login(input);
      setStoredToken(access_token);
      await refreshProfile();
    },
    [refreshProfile]
  );

  const register = useCallback(
    async (input: RegisterInput) => {
      const { access_token } = await authApi.register(input);
      setStoredToken(access_token);
      await refreshProfile();
    },
    [refreshProfile]
  );

  const logout = useCallback(() => {
    clearStoredToken();
    setUser(null);
  }, []);

  const value: AuthContextValue = {
    user,
    isLoading,
    isAuthenticated: user !== null,
    login,
    register,
    logout,
    refreshProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
