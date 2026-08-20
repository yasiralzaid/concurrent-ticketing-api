import asyncio
from database import async_session_maker
from models import Venue, Seat

async def seed_data():
    async with async_session_maker() as session:
        async with session.begin():
            venue = Venue(name="Royal Albert Hall")
            session.add(venue)
            await session.flush() 

            rows = ["A", "B", "C", "D", "E"]
            seats = []
            for row in rows:
                for num in range(1, 11):
                    seats.append(
                        Seat(
                            venue_id=venue.id,
                            seat_identifier=f"{row}{num}",
                            is_available=True,
                            version=1
                        )
                    )
            session.add_all(seats)
        print("success")

if __name__ == "__main__":
    asyncio.run(seed_data())