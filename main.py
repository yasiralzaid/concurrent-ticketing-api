from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from database import get_db
from models import Venue, Seat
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