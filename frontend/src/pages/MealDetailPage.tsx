import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getMeal } from "../api/meals";
import { placeOrder } from "../api/orders";
import { useFetch } from "../hooks/useFetch";
import { ApiError } from "../api/client";
import { formatDateTime, formatPickupWindow, formatPrice } from "../utils/format";

export function MealDetailPage() {
  const { mealId } = useParams<{ mealId: string }>();
  const navigate = useNavigate();
  const id = Number(mealId);

  const { data: meal, isLoading, error } = useFetch(() => getMeal(id), [id]);

  const [quantity, setQuantity] = useState(1);
  const [isOrdering, setIsOrdering] = useState(false);
  const [orderError, setOrderError] = useState<string | null>(null);
  const [orderSuccess, setOrderSuccess] = useState(false);

  async function handlePlaceOrder() {
    setOrderError(null);
    setIsOrdering(true);
    try {
      await placeOrder(id, quantity);
      setOrderSuccess(true);
    } catch (err) {
      setOrderError(err instanceof ApiError ? err.message : "Couldn't place the order. Please try again.");
    } finally {
      setIsOrdering(false);
    }
  }

  if (isLoading) {
    return <div className="loading-state">Loading meal…</div>;
  }

  if (error || !meal) {
    return (
      <div className="page-content">
        <div className="error-banner">{error ?? "Meal not found."}</div>
        <button className="btn btn--secondary" onClick={() => navigate(-1)}>
          Go back
        </button>
      </div>
    );
  }

  const remaining = meal.quantity_available - meal.quantity_ordered;
  const isSoldOut = remaining <= 0;
  const maxOrderable = Math.min(remaining, 10);

  return (
    <div className="page">
      <header className="page-header">
        <button className="back-btn" onClick={() => navigate(-1)} aria-label="Go back">
          ← Back
        </button>
      </header>

      <div className="page-content">
        <div className="meal-detail">
          <div className="meal-detail__seam" aria-hidden="true" />
          <div className="meal-detail__body">
            <h1 className="meal-detail__dish">{meal.dish_name}</h1>
            {meal.description && <p className="meal-detail__description">{meal.description}</p>}

            <div className="meal-detail__cook-row">
              <div className="meal-card__cook-badge" aria-hidden="true">
                {meal.cook.house_no}
              </div>
              <div>
                <p className="meal-detail__cook-name">{meal.cook.name}</p>
                <p className="meal-detail__cook-meta">
                  House {meal.cook.house_no} · ★ {meal.cook.reliability_score.toFixed(1)} reliability
                </p>
              </div>
            </div>

            <dl className="meal-detail__facts">
              <div className="meal-detail__fact">
                <dt>Price</dt>
                <dd>{formatPrice(meal.price)} per portion</dd>
              </div>
              <div className="meal-detail__fact">
                <dt>Pickup window</dt>
                <dd>{formatPickupWindow(meal.pickup_start, meal.pickup_end)}</dd>
              </div>
              <div className="meal-detail__fact">
                <dt>Orders close</dt>
                <dd>{formatDateTime(meal.order_window_close)}</dd>
              </div>
              <div className="meal-detail__fact">
                <dt>Available</dt>
                <dd>{isSoldOut ? "Sold out" : `${remaining} portion${remaining === 1 ? "" : "s"} left`}</dd>
              </div>
            </dl>
          </div>
        </div>

        {orderSuccess ? (
          <div className="order-success">
            <h3>Order placed 🎉</h3>
            <p>Head to House {meal.cook.house_no} at your pickup time. Pay in person when you collect it.</p>
            <button className="btn btn--primary btn--full" onClick={() => navigate("/orders")}>
              View my orders
            </button>
          </div>
        ) : (
          <div className="order-panel">
            {orderError && <div className="error-banner">{orderError}</div>}

            {!isSoldOut && (
              <div className="field">
                <label htmlFor="quantity">Quantity</label>
                <input
                  id="quantity"
                  type="number"
                  min={1}
                  max={maxOrderable}
                  value={quantity}
                  onChange={(e) => setQuantity(Math.max(1, Math.min(maxOrderable, Number(e.target.value))))}
                />
              </div>
            )}

            <button
              className="btn btn--primary btn--full"
              disabled={isSoldOut || isOrdering}
              onClick={handlePlaceOrder}
            >
              {isSoldOut ? "Sold out" : isOrdering ? "Placing order…" : `Order · ${formatPrice(meal.price * quantity)}`}
            </button>
            <p className="field-hint order-panel__note">
              Pay in cash or UPI when you pick up — no payment happens in the app.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
