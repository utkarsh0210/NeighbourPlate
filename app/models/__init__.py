"""
Import all models here so that `Base.metadata` is aware of every table
when Alembic autogenerates migrations, or when create_all() is used
in local/dev bootstrapping.
"""

from app.models.user import Society, User          # noqa: F401
from app.models.meal import Meal, MealStatus        # noqa: F401
from app.models.order import Order, OrderStatus      # noqa: F401
from app.models.rating import Rating, RatingDirection  # noqa: F401
