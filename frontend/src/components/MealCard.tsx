import { useNavigate } from "react-router-dom";
import type { Meal } from "../types";
import { formatPickupWindow, formatPrice } from "../utils/format";

interface MealCardProps {
  meal: Meal;
}

/**
 * The app's signature visual element: a meal card styled like a stacked
 * tiffin tin — a thin embossed "lid seam" near the top, and a stepped
 * shadow beneath suggesting another tin stacked underneath.
 */
export function MealCard({ meal }: MealCardProps) {
  const navigate = useNavigate();
  const remaining = meal.quantity_available - meal.quantity_ordered;
  const isSoldOut = remaining <= 0;

  return (
    <button
      className="meal-card"
      onClick={() => navigate(`/meals/${meal.id}`)}
      aria-label={`${meal.dish_name}, ${formatPrice(meal.price)}, by ${meal.cook.name}`}
    >
      <div className="meal-card__seam" aria-hidden="true" />
      <div className="meal-card__body">
        <div className="meal-card__header">
          <div className="meal-card__cook-badge" aria-hidden="true">
            {meal.cook.house_no}
          </div>
          <div className="meal-card__title-block">
            <h3 className="meal-card__dish">{meal.dish_name}</h3>
            <p className="meal-card__cook-line">
              House {meal.cook.house_no} · ★ {meal.cook.reliability_score.toFixed(1)}
            </p>
          </div>
          <p className="meal-card__price">{formatPrice(meal.price)}</p>
        </div>

        <div className="meal-card__footer">
          <p className="meal-card__pickup">{formatPickupWindow(meal.pickup_start, meal.pickup_end)}</p>
          <span className={`meal-card__stock ${isSoldOut ? "meal-card__stock--sold-out" : ""}`}>
            {isSoldOut ? "Sold out" : `${remaining} left`}
          </span>
        </div>
      </div>
    </button>
  );
}
