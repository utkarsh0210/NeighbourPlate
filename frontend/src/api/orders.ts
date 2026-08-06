import { apiClient } from "./client";
import type { Order } from "../types";

export async function placeOrder(mealId: number, quantity: number = 1): Promise<Order> {
  const { data } = await apiClient.post<Order>("/api/v1/orders", { meal_id: mealId, quantity });
  return data;
}

export async function listMyOrders(): Promise<Order[]> {
  const { data } = await apiClient.get<Order[]>("/api/v1/orders/mine");
  return data;
}

/** Cook-side: orders placed on one of the cook's own meals. */
export async function listOrdersForMeal(mealId: number): Promise<Order[]> {
  const { data } = await apiClient.get<Order[]>(`/api/v1/orders/for-meal/${mealId}`);
  return data;
}

export async function reconfirmOrder(orderId: number): Promise<Order> {
  const { data } = await apiClient.post<Order>(`/api/v1/orders/${orderId}/reconfirm`);
  return data;
}

export async function cancelOrder(orderId: number): Promise<Order> {
  const { data } = await apiClient.post<Order>(`/api/v1/orders/${orderId}/cancel`);
  return data;
}

/** Cook-side: confirm the buyer collected their order. */
export async function markPickedUp(orderId: number): Promise<Order> {
  const { data } = await apiClient.post<Order>(`/api/v1/orders/${orderId}/mark-picked-up`);
  return data;
}

/** Cook-side: buyer never showed up during the pickup window. */
export async function markNoShow(orderId: number): Promise<Order> {
  const { data } = await apiClient.post<Order>(`/api/v1/orders/${orderId}/mark-no-show`);
  return data;
}
