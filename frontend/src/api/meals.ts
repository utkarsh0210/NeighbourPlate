import { apiClient } from "./client";
import type { Meal, MealCreateInput } from "../types";

/** The home feed: active meals in the buyer's own society with an open order window. */
export async function listMeals(): Promise<Meal[]> {
  const { data } = await apiClient.get<Meal[]>("/api/v1/meals");
  return data;
}

export async function listMyMeals(): Promise<Meal[]> {
  const { data } = await apiClient.get<Meal[]>("/api/v1/meals/mine");
  return data;
}

export async function getMeal(mealId: number): Promise<Meal> {
  const { data } = await apiClient.get<Meal>(`/api/v1/meals/${mealId}`);
  return data;
}

export async function postMeal(input: MealCreateInput): Promise<Meal> {
  const { data } = await apiClient.post<Meal>("/api/v1/meals", input);
  return data;
}
