from pydantic import BaseModel, ConfigDict
from datetime import datetime
from models import BookingStatus

class SeatResponse(BaseModel):
    id: int
    venue_id: int
    seat_identifier: str
    is_available: bool
    version: int

    model_config = ConfigDict(from_attributes=True)

class VenueResponse(BaseModel):
    id: int
    name: str
    seats: list[SeatResponse] = []

    model_config = ConfigDict(from_attributes=True)

class LockRequest(BaseModel):
    seat_id: int

class BookingCreate(BaseModel):
    seat_id: int
    hold_token: str

class BookingResponse(BaseModel):
    id: int
    seat_id: int
    status: BookingStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)