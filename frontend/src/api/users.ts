import { apiClient } from "./client";
import type { UserProfile } from "../types";

export async function getMyProfile(): Promise<UserProfile> {
  const { data } = await apiClient.get<UserProfile>("/api/v1/users/me");
  return data;
}
