// These types intentionally mirror app/schemas/*.py on the backend field-for-field.
// If you add/change a field on a Pydantic schema, update the matching type here.

export interface UserPublic {
  id: number;
  name: string;
  house_no: string;
  reliability_score: number;
}

export interface UserProfile extends UserPublic {
  phone: string;
  email: string | null;
  is_order_restricted: boolean;
}

export type MealStatus = "active" | "order_closed" | "completed" | "cancelled";

export interface Meal {
  id: number;
  dish_name: string;
  description: string | null;
  price: number;
  quantity_available: number;
  quantity_ordered: number;
  order_window_close: string; // ISO datetime string
  pickup_start: string;
  pickup_end: string;
  status: MealStatus;
  cook: UserPublic;
}

export interface MealCreateInput {
  dish_name: string;
  description?: string;
  price: number;
  quantity_available: number;
  order_window_close: string; // ISO datetime string
  pickup_start: string;
  pickup_end: string;
}

export type OrderStatus = "placed" | "reconfirmed" | "picked_up" | "cancelled" | "no_show";

export interface Order {
  id: number;
  meal_id: number;
  quantity: number;
  status: OrderStatus;
  buyer: UserPublic;
  reconfirmed_at: string | null;
  picked_up_at: string | null;
  cancelled_at: string | null;
  created_at: string;
}

export type RatingDirection = "buyer_to_cook" | "cook_to_buyer";

export interface RatingCreateInput {
  order_id: number;
  direction: RatingDirection;
  score: number;
  comment?: string;
}

export interface RegisterInput {
  name: string;
  phone: string;
  email?: string;
  password: string;
  house_no: string;
  society_id: number;
}

export interface LoginInput {
  phone: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

/** Shape of every error response from the backend's global exception handler. */
export interface ApiErrorBody {
  detail: string;
}
