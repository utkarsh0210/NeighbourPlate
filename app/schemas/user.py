from pydantic import BaseModel, ConfigDict


class UserPublic(BaseModel):
    """Safe-to-expose subset of a user's profile — shown on meal cards, order details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    house_no: str
    reliability_score: float


class UserProfile(UserPublic):
    """Full profile, only returned for the logged-in user themselves."""

    phone: str
    email: str | None
    is_order_restricted: bool
