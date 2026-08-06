import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { postMeal } from "../api/meals";
import { ApiError } from "../api/client";

/** Combine a date input value and a time input value into an ISO datetime string. */
function toIsoString(dateStr: string, timeStr: string): string {
  return new Date(`${dateStr}T${timeStr}`).toISOString();
}

function todayDateString(): string {
  return new Date().toISOString().slice(0, 10);
}

export function PostMealPage() {
  const navigate = useNavigate();

  const [dishName, setDishName] = useState("");
  const [description, setDescription] = useState("");
  const [price, setPrice] = useState("");
  const [quantity, setQuantity] = useState("5");

  const [orderCloseDate, setOrderCloseDate] = useState(todayDateString());
  const [orderCloseTime, setOrderCloseTime] = useState("10:00");
  const [pickupStartTime, setPickupStartTime] = useState("12:30");
  const [pickupEndTime, setPickupEndTime] = useState("13:30");

  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const priceNum = Number(price);
    const quantityNum = Number(quantity);

    if (!priceNum || priceNum <= 0) {
      setError("Enter a valid price.");
      return;
    }
    if (!quantityNum || quantityNum <= 0) {
      setError("Enter how many portions you're making.");
      return;
    }

    setIsSubmitting(true);
    try {
      // Pickup happens the same day as the order window closes, in this simple form.
      await postMeal({
        dish_name: dishName,
        description: description || undefined,
        price: priceNum,
        quantity_available: quantityNum,
        order_window_close: toIsoString(orderCloseDate, orderCloseTime),
        pickup_start: toIsoString(orderCloseDate, pickupStartTime),
        pickup_end: toIsoString(orderCloseDate, pickupEndTime),
      });
      navigate("/my-meals");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't post the meal. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1 className="page-title">What are you cooking?</h1>
        <p className="page-subtitle">Post today's meal for your neighbors to order</p>
      </header>

      <form className="page-content" onSubmit={handleSubmit}>
        {error && <div className="error-banner">{error}</div>}

        <div className="field">
          <label htmlFor="dishName">Dish name</label>
          <input
            id="dishName"
            required
            value={dishName}
            onChange={(e) => setDishName(e.target.value)}
            placeholder="Chole Bhature"
          />
        </div>

        <div className="field">
          <label htmlFor="description">Description (optional)</label>
          <textarea
            id="description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Homemade, mildly spiced, served with pickle"
          />
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="price">Price per portion (₹)</label>
            <input
              id="price"
              type="number"
              min={1}
              step="0.01"
              required
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="90"
            />
          </div>
          <div className="field">
            <label htmlFor="quantity">Portions available</label>
            <input
              id="quantity"
              type="number"
              min={1}
              max={200}
              required
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="orderCloseDate">Date</label>
          <input
            id="orderCloseDate"
            type="date"
            required
            value={orderCloseDate}
            onChange={(e) => setOrderCloseDate(e.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="orderCloseTime">Orders close at</label>
          <input
            id="orderCloseTime"
            type="time"
            required
            value={orderCloseTime}
            onChange={(e) => setOrderCloseTime(e.target.value)}
          />
          <span className="field-hint">Must be before your pickup window starts.</span>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="pickupStartTime">Pickup from</label>
            <input
              id="pickupStartTime"
              type="time"
              required
              value={pickupStartTime}
              onChange={(e) => setPickupStartTime(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="pickupEndTime">Pickup until</label>
            <input
              id="pickupEndTime"
              type="time"
              required
              value={pickupEndTime}
              onChange={(e) => setPickupEndTime(e.target.value)}
            />
          </div>
        </div>

        <button type="submit" className="btn btn--primary btn--full" disabled={isSubmitting}>
          {isSubmitting ? "Posting…" : "Post this meal"}
        </button>
      </form>
    </div>
  );
}
