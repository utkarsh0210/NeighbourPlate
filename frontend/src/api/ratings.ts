import { apiClient } from "./client";
import type { RatingCreateInput } from "../types";

export async function submitRating(input: RatingCreateInput): Promise<{ id: number; message: string }> {
  const { data } = await apiClient.post("/api/v1/ratings", input);
  return data;
}
