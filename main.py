from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from database import get_db
from models import Venue, Seat, Booking, BookingStatus
import schemas

# initialize fastapi app
app = FastAPI(
    title="High-Concurrency Seat Booking API",
    description="An API designed to handle simultaneous seat booking requests safely"
)

@app.get("/")
async def root():
    return {"message": "Welcome to the Seat Booking API"}

@app.get("/venues", response_model=list[schemas.VenueResponse])
async def get_venues(db: AsyncSession = Depends(get_db)):
    # prevent n+1 queries by loading seats alongside the venue
    result = await db.execute(select(Venue).options(selectinload(Venue.seats)))
    venues = result.scalars().all()
    return venues

@app.get("/venues/{venue_id}/seats", response_model=list[schemas.SeatResponse])
async def get_available_seats(venue_id: int, db: AsyncSession = Depends(get_db)):
    # fetch only available seats for the specific venue
    result = await db.execute(
        select(Seat).where(Seat.venue_id == venue_id, Seat.is_available == True)
    )
    seats = result.scalars().all()
    
    if not seats:
        raise HTTPException(status_code=404, detail="no available seats found for this venue")
        
    return seats

@app.post("/bookings", response_model=schemas.BookingResponse)
async def create_booking(booking_data: schemas.BookingCreate, db: AsyncSession = Depends(get_db)):
    # fetch seat by id
    result = await db.execute(select(Seat).where(Seat.id == booking_data.seat_id))
    seat = result.scalar_one_or_none()
    
    # validate seat exists and is available
    if not seat or not seat.is_available:
        raise HTTPException(status_code=400, detail="seat unavailable")
    
    # create booking and update seat status
    new_booking = Booking(seat_id=seat.id, status=BookingStatus.CONFIRMED)
    seat.is_available = False
    
    db.add(new_booking)
    await db.commit()
    await db.refresh(new_booking)
    
    return new_booking