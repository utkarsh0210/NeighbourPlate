from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import ConflictError, InvalidOrderStateError, NotFoundError, PermissionDeniedError
from app.database import get_db
from app.models.order import Order, OrderStatus
from app.models.rating import Rating, RatingDirection
from app.models.user import User
from app.schemas.rating import RatingCreate

router = APIRouter(prefix="/api/v1/ratings", tags=["ratings"])


@router.post("", status_code=201)
def submit_rating(
    payload: RatingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == payload.order_id).first()
    if order is None:
        raise NotFoundError("Order not found.")
    if order.status != OrderStatus.PICKED_UP:
        raise InvalidOrderStateError("Only completed (picked up) orders can be rated.")

    if payload.direction == RatingDirection.BUYER_TO_COOK:
        if order.buyer_id != current_user.id:
            raise PermissionDeniedError("Only the buyer can rate the cook for this order.")
        to_user_id = order.meal.cook_id
    else:
        if order.meal.cook_id != current_user.id:
            raise PermissionDeniedError("Only the cook can rate the buyer for this order.")
        to_user_id = order.buyer_id

    rating = Rating(
        order_id=order.id,
        from_user_id=current_user.id,
        to_user_id=to_user_id,
        direction=payload.direction,
        score=payload.score,
        comment=payload.comment,
    )
    db.add(rating)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("This order has already been rated in this direction.") from exc

    db.refresh(rating)
    return {"id": rating.id, "message": "Rating submitted."}
