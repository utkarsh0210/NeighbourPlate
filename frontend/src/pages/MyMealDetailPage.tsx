import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getMeal } from "../api/meals";
import { listOrdersForMeal, markPickedUp, markNoShow } from "../api/orders";
import { useFetch } from "../hooks/useFetch";
import { ApiError } from "../api/client";
import { formatDateTime, formatPickupWindow, formatPrice } from "../utils/format";
import type { Order, OrderStatus } from "../types";

const STATUS_LABELS: Record<OrderStatus, string> = {
  placed: "Placed",
  reconfirmed: "Reconfirmed",
  picked_up: "Picked up",
  cancelled: "Cancelled",
  no_show: "No-show",
};

export function MyMealDetailPage() {
  const { mealId } = useParams<{ mealId: string }>();
  const navigate = useNavigate();
  const id = Number(mealId);

  const { data: meal, isLoading: mealLoading, error: mealError } = useFetch(() => getMeal(id), [id]);
  const {
    data: orders,
    isLoading: ordersLoading,
    error: ordersError,
    refetch: refetchOrders,
  } = useFetch(() => listOrdersForMeal(id), [id]);

  const [actionError, setActionError] = useState<string | null>(null);
  const [busyOrderId, setBusyOrderId] = useState<number | null>(null);

  async function handleMarkPickedUp(orderId: number) {
    setActionError(null);
    setBusyOrderId(orderId);
    try {
      await markPickedUp(orderId);
      await refetchOrders();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't update this order.");
    } finally {
      setBusyOrderId(null);
    }
  }

  async function handleMarkNoShow(orderId: number) {
    setActionError(null);
    setBusyOrderId(orderId);
    try {
      await markNoShow(orderId);
      await refetchOrders();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't update this order.");
    } finally {
      setBusyOrderId(null);
    }
  }

  if (mealLoading) {
    return <div className="loading-state">Loading…</div>;
  }

  if (mealError || !meal) {
    return (
      <div className="page-content">
        <div className="error-banner">{mealError ?? "Meal not found."}</div>
      </div>
    );
  }

  return (
    <div className="page">
      <header className="page-header">
        <button className="back-btn" onClick={() => navigate(-1)} aria-label="Go back">
          ← Back
        </button>
        <h1 className="page-title">{meal.dish_name}</h1>
        <p className="page-subtitle">
          {formatPrice(meal.price)} · {formatPickupWindow(meal.pickup_start, meal.pickup_end)}
        </p>
      </header>

      <div className="page-content">
        {(ordersError || actionError) && <div className="error-banner">{ordersError ?? actionError}</div>}
        {ordersLoading && <div className="loading-state">Loading orders…</div>}

        {!ordersLoading && orders && orders.length === 0 && (
          <div className="empty-state">
            <h3>No orders yet</h3>
            <p>Orders placed on this meal will show up here.</p>
          </div>
        )}

        {!ordersLoading &&
          orders?.map((order) => (
            <IncomingOrderRow
              key={order.id}
              order={order}
              isBusy={busyOrderId === order.id}
              onMarkPickedUp={() => handleMarkPickedUp(order.id)}
              onMarkNoShow={() => handleMarkNoShow(order.id)}
            />
          ))}
      </div>
    </div>
  );
}

function IncomingOrderRow({
  order,
  isBusy,
  onMarkPickedUp,
  onMarkNoShow,
}: {
  order: Order;
  isBusy: boolean;
  onMarkPickedUp: () => void;
  onMarkNoShow: () => void;
}) {
  const canAct = order.status === "placed" || order.status === "reconfirmed";

  return (
    <div className="order-row">
      <div className="order-row__top">
        <p className="order-row__meal">
          House {order.buyer.house_no} · Qty {order.quantity}
        </p>
        <span className={`status-badge status-badge--${order.status}`}>{STATUS_LABELS[order.status]}</span>
      </div>
      <p className="order-row__meta">
        {order.buyer.name} · ★ {order.buyer.reliability_score.toFixed(1)} · Ordered{" "}
        {formatDateTime(order.created_at)}
        {order.status === "reconfirmed" && " · Reconfirmed"}
      </p>

      {canAct && (
        <div className="order-row__actions">
          <button className="btn btn--primary" disabled={isBusy} onClick={onMarkPickedUp}>
            {isBusy ? "…" : "Picked up"}
          </button>
          <button className="btn btn--danger" disabled={isBusy} onClick={onMarkNoShow}>
            {isBusy ? "…" : "No-show"}
          </button>
        </div>
      )}
    </div>
  );
}
