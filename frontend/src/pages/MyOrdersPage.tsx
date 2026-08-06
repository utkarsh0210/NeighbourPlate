import { useState } from "react";
import { listMyOrders, reconfirmOrder, cancelOrder } from "../api/orders";
import { useFetch } from "../hooks/useFetch";
import { ApiError } from "../api/client";
import { formatDateTime } from "../utils/format";
import type { Order, OrderStatus } from "../types";

const STATUS_LABELS: Record<OrderStatus, string> = {
  placed: "Placed",
  reconfirmed: "Reconfirmed",
  picked_up: "Picked up",
  cancelled: "Cancelled",
  no_show: "No-show",
};

export function MyOrdersPage() {
  const { data: orders, isLoading, error, refetch } = useFetch(listMyOrders);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busyOrderId, setBusyOrderId] = useState<number | null>(null);

  async function handleReconfirm(orderId: number) {
    setActionError(null);
    setBusyOrderId(orderId);
    try {
      await reconfirmOrder(orderId);
      await refetch();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't reconfirm the order.");
    } finally {
      setBusyOrderId(null);
    }
  }

  async function handleCancel(orderId: number) {
    setActionError(null);
    setBusyOrderId(orderId);
    try {
      await cancelOrder(orderId);
      await refetch();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : "Couldn't cancel the order.");
    } finally {
      setBusyOrderId(null);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1 className="page-title">My orders</h1>
        <p className="page-subtitle">Meals you've ordered from your neighbors</p>
      </header>

      <div className="page-content">
        {(error || actionError) && <div className="error-banner">{error ?? actionError}</div>}
        {isLoading && <div className="loading-state">Loading your orders…</div>}

        {!isLoading && orders && orders.length === 0 && (
          <div className="empty-state">
            <h3>No orders yet</h3>
            <p>Browse the feed to find something your neighbors are cooking.</p>
          </div>
        )}

        {!isLoading &&
          orders?.map((order) => (
            <OrderRow
              key={order.id}
              order={order}
              isBusy={busyOrderId === order.id}
              onReconfirm={() => handleReconfirm(order.id)}
              onCancel={() => handleCancel(order.id)}
            />
          ))}
      </div>
    </div>
  );
}

function OrderRow({
  order,
  isBusy,
  onReconfirm,
  onCancel,
}: {
  order: Order;
  isBusy: boolean;
  onReconfirm: () => void;
  onCancel: () => void;
}) {
  const canReconfirm = order.status === "placed";
  const canCancel = order.status === "placed" || order.status === "reconfirmed";

  return (
    <div className="order-row">
      <div className="order-row__top">
        <p className="order-row__meal">Order #{order.id}</p>
        <span className={`status-badge status-badge--${order.status}`}>{STATUS_LABELS[order.status]}</span>
      </div>
      <p className="order-row__meta">
        Placed {formatDateTime(order.created_at)} · Qty {order.quantity}
      </p>

      {(canReconfirm || canCancel) && (
        <div className="order-row__actions">
          {canReconfirm && (
            <button className="btn btn--primary" disabled={isBusy} onClick={onReconfirm}>
              {isBusy ? "…" : "I'm coming"}
            </button>
          )}
          {canCancel && (
            <button className="btn btn--danger" disabled={isBusy} onClick={onCancel}>
              {isBusy ? "…" : "Cancel"}
            </button>
          )}
        </div>
      )}

      {order.status === "placed" && (
        <p className="order-row__hint">Tap "I'm coming" shortly before pickup to confirm you'll be there.</p>
      )}
    </div>
  );
}
