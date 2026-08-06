import { listMyMeals } from "../api/meals";
import { useFetch } from "../hooks/useFetch";
import { formatPickupWindow, formatPrice } from "../utils/format";
import { Link } from "react-router-dom";

const STATUS_LABELS: Record<string, string> = {
  active: "Accepting orders",
  order_closed: "Orders closed",
  completed: "Completed",
  cancelled: "Cancelled",
};

export function MyMealsPage() {
  const { data: meals, isLoading, error, refetch } = useFetch(listMyMeals);

  return (
    <div className="page">
      <header className="page-header">
        <h1 className="page-title">My meals</h1>
        <p className="page-subtitle">What you've posted for your neighbors</p>
      </header>

      <div className="page-content">
        {error && (
          <div className="error-banner">
            {error}{" "}
            <button className="link-btn" onClick={refetch}>
              Try again
            </button>
          </div>
        )}
        {isLoading && <div className="loading-state">Loading your meals…</div>}

        {!isLoading && meals && meals.length === 0 && (
          <div className="empty-state">
            <h3>You haven't posted anything yet</h3>
            <p>Tap the + button below to post what you're cooking today.</p>
          </div>
        )}

        {!isLoading &&
          meals?.map((meal) => {
            const remaining = meal.quantity_available - meal.quantity_ordered;
            return (
              <Link to={`/my-meals/${meal.id}`} key={meal.id} className="my-meal-row">
                <div className="my-meal-row__top">
                  <p className="my-meal-row__dish">{meal.dish_name}</p>
                  <span className="my-meal-row__status">{STATUS_LABELS[meal.status] ?? meal.status}</span>
                </div>
                <p className="my-meal-row__meta">
                  {formatPrice(meal.price)} · {meal.quantity_ordered}/{meal.quantity_available} ordered ·{" "}
                  {formatPickupWindow(meal.pickup_start, meal.pickup_end)}
                </p>
                {remaining <= 0 && <span className="status-badge status-badge--picked_up">Sold out</span>}
              </Link>
            );
          })}
      </div>
    </div>
  );
}
