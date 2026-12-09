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

locations_collection = database["locations"]
forecasts_collection = database["forecasts"]

try:
    client.admin.command("ping")
    print("Weather Service connected to MongoDB!")
except Exception as e:
    raise ConnectionError(f"MongoDB connection failed: {e}")