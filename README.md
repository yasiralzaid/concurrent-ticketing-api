# High-Concurrency Seat Booking API

This is an asynchronous REST API built with FastAPI, PostgreSQL, and Redis. It's designed to handle concurrent booking requests and prevent race conditions (like double-booking a single seat) during high traffic.

## Concurrency Handling

Without proper locks, multiple users attempting to book the same seat at the exact same time can result in a race condition where the database confirms both bookings. To solve this, the API uses two mechanisms:

1. Temporary holds (Redis): When a user selects a seat, Redis places a 60-second lock on it and generates a hold token. This simulates a temporary checkout window.
2. Optimistic locking (PostgreSQL): As a fallback for database-level integrity, the system uses version-based optimistic locking. If multiple requests somehow bypass the Redis lock (e.g. a race condition on the cache itself), the final PostgreSQL transaction checks the row version before committing. If the version has changed, the transaction is rejected.

## Tech Stack

* FastAPI (Python 3.13)
* PostgreSQL (asyncpg, SQLAlchemy 2.0)
* Redis
* Docker & Docker Compose
* Alembic for migrations

## Running Locally

The easiest way to run the project is using Docker. You don't need Python or Postgres installed locally.

1. Clone the repository and navigate into it.
2. Start the containers:
   ```
   docker compose up --build
3. The API will be available at http://localhost:8000/docs (Swagger UI).

Note: The Docker setup automatically applies Alembic migrations and seeds the database with a 50-seat venue on startup.

## Load Testing
I included a load testing script to verify the concurrency controls. It fires off 200 simultaneous booking requests for the exact same seat.

With the Docker containers running, open a new terminal and run:
```
pip install httpx
python load_test.py
```
Expected result: You should see exactly 1 successful booking and 199 rejected requests.