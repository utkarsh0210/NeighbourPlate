import { apiClient } from "./client";
import type { LoginInput, RegisterInput, TokenResponse } from "../types";

export async function register(input: RegisterInput): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/v1/auth/register", input);
  return data;
}

export async function login(input: LoginInput): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/api/v1/auth/login", input);
  return data;
}
