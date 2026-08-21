from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import update

from database import get_db
from models import Venue, Seat, Booking, BookingStatus
import schemas
from redis_client import get_redis, redis_db
import uuid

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

@app.post("/bookings/lock", response_model=dict)
async def lock_seat(booking_data: schemas.LockRequest, db: AsyncSession = Depends(get_db)):
    # check if already locked in redis
    lock_key = f"seat_lock:{booking_data.seat_id}"
    is_locked = await redis_db.get(lock_key)
    
    if is_locked:
        raise HTTPException(status_code=409, detail="seat is currently held by another user")
        
    # check if already booked in postgres
    result = await db.execute(select(Seat).where(Seat.id == booking_data.seat_id))
    seat = result.scalar_one_or_none()
    
    if not seat or not seat.is_available:
        raise HTTPException(status_code=400, detail="seat is permanently booked")
        
    # create temporary hold token
    hold_token = str(uuid.uuid4())
    
    # set lock in redis with 60 sec expiration
    await redis_db.set(lock_key, hold_token, ex=60)
    
    return {
        "message": "seat temporarily held for 60 seconds",
        "seat_id": booking_data.seat_id,
        "hold_token": hold_token
    }

@app.post("/bookings", response_model=schemas.BookingResponse)
async def create_booking(booking_data: schemas.BookingCreate, db: AsyncSession = Depends(get_db)):
    # verify hold token in redis
    lock_key = f"seat_lock:{booking_data.seat_id}"
    current_token = await redis_db.get(lock_key)
    
    if not current_token or current_token != booking_data.hold_token:
        raise HTTPException(status_code=400, detail="invalid or expired hold token")

    # fetch seat by id
    result = await db.execute(select(Seat).where(Seat.id == booking_data.seat_id))
    seat = result.scalar_one_or_none()
    
    if not seat or not seat.is_available:
        raise HTTPException(status_code=400, detail="seat unavailable")
    
    # optimistic locking update
    current_version = seat.version
    update_stmt = (
        update(Seat)
        .where(Seat.id == seat.id, Seat.version == current_version)
        .values(is_available=False, version=current_version + 1)
        .execution_options(synchronize_session=False)
    )
    
    update_result = await db.execute(update_stmt)
    
    if update_result.rowcount == 0:
        await db.rollback()
        raise HTTPException(status_code=409, detail="seat was just booked by another user")
    
    # create booking record
    new_booking = Booking(seat_id=seat.id, status=BookingStatus.CONFIRMED)
    db.add(new_booking)
    
    await db.commit()
    await db.refresh(new_booking)
    
    # clean up redis lock early so it doesn't clutter memory
    await redis_db.delete(lock_key)
    
    return new_booking