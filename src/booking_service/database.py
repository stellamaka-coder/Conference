import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError("MONGO_URI is not configured")

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=10000
)

database = client["conference_booking"]

bookings_collection = database["bookings"]
rooms_collection = database["rooms"]
locations_collection = database["locations"]
users_collection = database["users"]

try:
    client.admin.command("ping")
    print("Booking Service connected to MongoDB!")
except Exception as e:
    raise ConnectionError(f"MongoDB connection failed: {e}")

