from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.database import get_db
from app.models.meal import Meal, MealStatus
from app.models.user import User
from app.schemas.meal import MealCreate, MealOut

router = APIRouter(prefix="/api/v1/meals", tags=["meals"])


@router.post("", response_model=MealOut, status_code=201)
def post_meal(
    payload: MealCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Any resident can post a meal they're cooking — this is the 'become a cook for today' action."""
    meal = Meal(
        cook_id=current_user.id,
        society_id=current_user.society_id,
        **payload.model_dump(),
    )
    db.add(meal)
    db.commit()
    db.refresh(meal)
    return meal


@router.get("", response_model=list[MealOut])
def list_meals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    The home feed: active meals in the buyer's own society only, with an
    open order window. Scoping to society_id is what keeps this hyperlocal
    and trust-based rather than an open marketplace.
    """
    now = datetime.now(timezone.utc)
    return (
        db.query(Meal)
        .filter(
            Meal.society_id == current_user.society_id,
            Meal.status == MealStatus.ACTIVE,
            Meal.order_window_close > now,
        )
        .order_by(Meal.pickup_start.asc())
        .all()
    )


@router.get("/mine", response_model=list[MealOut])
def list_my_meals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Meal).filter(Meal.cook_id == current_user.id).order_by(Meal.created_at.desc()).all()


@router.get("/{meal_id}", response_model=MealOut)
def get_meal(
    meal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    meal = db.query(Meal).filter(Meal.id == meal_id).first()
    if meal is None:
        raise NotFoundError("Meal not found.")
    if meal.society_id != current_user.society_id:
        # Residents should only ever see meals from their own society.
        raise PermissionDeniedError("This meal isn't in your society.")
    return meal
