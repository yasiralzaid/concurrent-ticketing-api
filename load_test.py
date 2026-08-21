import asyncio
import httpx

# test parameters
API_URL = "http://127.0.0.1:8000"
SEAT_ID = 5     # change to any unlocked seat for testing 
CONCURRENT_USERS = 200

async def attempt_booking(client, user_id):
    # try to get redis lock
    lock_resp = await client.post(f"{API_URL}/bookings/lock", json={"seat_id": SEAT_ID})
    
    if lock_resp.status_code != 200:
        return f"user {user_id}: failed to lock ({lock_resp.status_code})"
        
    data = lock_resp.json()
    hold_token = data.get("hold_token")
    
    # if lock acquired, attempt final booking
    book_resp = await client.post(
        f"{API_URL}/bookings", 
        json={"seat_id": SEAT_ID, "hold_token": hold_token}
    )
    
    if book_resp.status_code == 200:
        return f"user {user_id}: successfully booked the seat"
    else:
        return f"user {user_id}: failed at checkout ({book_resp.status_code})"

async def main():
    print(f"starting load test with {CONCURRENT_USERS} simultaneous users...")
    
    async with httpx.AsyncClient() as client:
        # spawn 200 tasks to run concurrently
        tasks = [attempt_booking(client, i) for i in range(CONCURRENT_USERS)]
        results = await asyncio.gather(*tasks)
        
        # print first 15 results to see the chaos
        for res in results[:15]:
            print(res)
            
        # summarize final outcome
        successes = [r for r in results if "successfully" in r]
        print(f"\n total successes: {len(successes)} (should be exactly 1)")
        print(f"total failures: {len(results) - len(successes)}")

if __name__ == "__main__":
    asyncio.run(main())