from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.time_utils import ensure_aware
from app.core.exceptions import (
    BuyerRestrictedError,
    InvalidOrderStateError,
    MealUnavailableError,
    NotFoundError,
    OrderWindowClosedError,
    PermissionDeniedError,
)
from app.database import get_db
from app.models.meal import Meal, MealStatus
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.schemas.order import OrderCreate, OrderOut
from app.services import reliability

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=201)
def place_order(
    payload: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if reliability.is_currently_restricted(current_user):
        db.add(current_user)
        db.commit()
        raise BuyerRestrictedError()

    meal = db.query(Meal).filter(Meal.id == payload.meal_id).first()
    if meal is None:
        raise NotFoundError("Meal not found.")

    now = datetime.now(timezone.utc)
    if meal.status != MealStatus.ACTIVE or ensure_aware(meal.order_window_close) <= now:
        raise OrderWindowClosedError()

    if meal.quantity_remaining < payload.quantity:
        raise MealUnavailableError()

    order = Order(meal_id=meal.id, buyer_id=current_user.id, quantity=payload.quantity)
    meal.quantity_ordered += payload.quantity

    db.add_all([order, meal])
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/reconfirm", response_model=OrderOut)
def reconfirm_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Buyer confirms they're still coming, shortly before pickup. This is the
    step that turns a silent no-show risk into visible, actionable signal
    for the cook (see product design: pre-pickup reconfirmation).
    """
    order = _get_order_owned_by(db, order_id, current_user.id)
    if order.status != OrderStatus.PLACED:
        raise InvalidOrderStateError("Only a placed order can be reconfirmed.")

    order.status = OrderStatus.RECONFIRMED
    order.reconfirmed_at = datetime.now(timezone.utc)
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = _get_order_owned_by(db, order_id, current_user.id)
    if order.status in (OrderStatus.PICKED_UP, OrderStatus.CANCELLED, OrderStatus.NO_SHOW):
        raise InvalidOrderStateError("This order can no longer be cancelled.")

    meal = order.meal
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.now(timezone.utc)
    meal.quantity_ordered = max(0, meal.quantity_ordered - order.quantity)

    reliability.record_cancellation(db, order, meal.pickup_start)

    db.add_all([order, meal])
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/mark-picked-up", response_model=OrderOut)
def mark_picked_up(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cook-side action: confirm the buyer collected their order."""
    order = _get_order_for_cook(db, order_id, current_user.id)
    if order.status not in (OrderStatus.PLACED, OrderStatus.RECONFIRMED):
        raise InvalidOrderStateError("Order isn't in a pickable state.")

    order.status = OrderStatus.PICKED_UP
    order.picked_up_at = datetime.now(timezone.utc)
    reliability.record_pickup_completed(db, order)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/mark-no-show", response_model=OrderOut)
def mark_no_show(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cook-side action: buyer never showed up during the pickup window."""
    order = _get_order_for_cook(db, order_id, current_user.id)
    if order.status not in (OrderStatus.PLACED, OrderStatus.RECONFIRMED):
        raise InvalidOrderStateError("Order isn't in a state that can be marked no-show.")

    order.status = OrderStatus.NO_SHOW
    reliability.record_no_show(db, order)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/for-meal/{meal_id}", response_model=list[OrderOut])
def list_orders_for_meal(
    meal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    meal = db.query(Meal).filter(Meal.id == meal_id).first()
    if meal is None:
        raise NotFoundError("Meal not found.")
    if meal.cook_id != current_user.id:
        raise PermissionDeniedError("This isn't your meal.")

    return (
        db.query(Order)
        .filter(Order.meal_id == meal_id)
        .order_by(Order.created_at.desc())
        .all()
    )


@router.get("/mine", response_model=list[OrderOut])
def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Order)
        .filter(Order.buyer_id == current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )


# --- helpers ---

def _get_order_owned_by(db: Session, order_id: int, buyer_id: int) -> Order:
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise NotFoundError("Order not found.")
    if order.buyer_id != buyer_id:
        raise PermissionDeniedError("This isn't your order.")
    return order


def _get_order_for_cook(db: Session, order_id: int, cook_id: int) -> Order:
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise NotFoundError("Order not found.")
    if order.meal.cook_id != cook_id:
        raise PermissionDeniedError("This order isn't for a meal you cooked.")
    return order
