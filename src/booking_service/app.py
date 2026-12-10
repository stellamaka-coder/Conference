import os
import httpx
from dotenv import load_dotenv
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt, JWTError
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

from booking_service.database import (
    bookings_collection,
    rooms_collection,
    locations_collection,
    users_collection
)

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
WEATHER_SERVICE_URL = os.getenv(
    "WEATHER_SERVICE_URL",
    "http://127.0.0.1:8001"
)
ROOM_SERVICE_URL = os.getenv(
    "ROOM_SERVICE_URL",
    "http://127.0.0.1:8002"
)

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from .env")

ALGORITHM = "HS256"

AUTH_SERVICE_PUBLIC_URL = os.getenv(
    "AUTH_SERVICE_PUBLIC_URL"
)

if not AUTH_SERVICE_PUBLIC_URL:
    raise RuntimeError(
        "AUTH_SERVICE_PUBLIC_URL is missing from .env"
    )

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{AUTH_SERVICE_PUBLIC_URL}/login"
)

app = FastAPI(
    title="Booking Service",
    description="Manages conference room bookings and pricing",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://didactic-space-dollop-r7665rp9p9g5cwvx5-5173.app.github.dev"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# BOOKING DATA MODEL

class BookingCreate(BaseModel):
    room_id: str
    booking_date: str


# DATABASE INITIALISATION

@app.on_event("startup")
def startup():
    bookings_collection.create_index(
        [("room_id", 1), ("booking_date", 1)],
        unique=True
    )


# AUTHENTICATION

def get_current_user(token: str = Depends(oauth2_scheme)):

    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if username is None:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = users_collection.find_one({
        "username": username
    })

    if user is None:
        raise credentials_exception

    return user


# WEATHER-BASED PRICING

def calculate_weather_price(base_price: float, temperature: int):

    temperature_difference = abs(temperature - 20)

    if temperature_difference <= 2:
        adjustment = 0
    elif temperature_difference <= 5:
        adjustment = 0.10
    elif temperature_difference <= 10:
        adjustment = 0.20
    elif temperature_difference <= 20:
        adjustment = 0.30
    else:
        adjustment = 0.50

    return round(base_price * (1 + adjustment), 2)


# REQUEST FORECAST FROM WEATHER SERVICE

def get_weather_temperature(location_id: str, booking_date: str):

    try:
        response = httpx.get(
            f"{WEATHER_SERVICE_URL}/forecast",
            params={
                "location": location_id,
                "date": booking_date
            },
            timeout=10.0
        )

        response.raise_for_status()

        return response.json()["temp"]

    except httpx.HTTPStatusError as e:
        if e.response.status_code in (400, 404):
            raise HTTPException(
                status_code=e.response.status_code,
                detail="Weather Service: " + str(e.response.json().get("detail", "Forecast unavailable"))
            )

        raise HTTPException(
            status_code=502,
            detail="Weather Service returned an error"
        )

    except (httpx.RequestError, KeyError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Could not communicate with Weather Service"
        )

# REQUEST ROOM DETAILS FROM ROOM SERVICE

def get_room_details(room_id: str):

    try:
        response = httpx.get(
            f"{ROOM_SERVICE_URL}/rooms/{room_id}",
            timeout=10.0
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as e:

        if e.response.status_code in (400, 404):
            raise HTTPException(
                status_code=e.response.status_code,
                detail="Room Service: " + str(
                    e.response.json().get("detail", "Room unavailable")
                )
            )

        raise HTTPException(
            status_code=502,
            detail="Room Service returned an error"
        )

    except (httpx.RequestError, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Could not communicate with Room Service"
        )

# HOME

@app.get("/")
def home():
    return {"message": "Booking Service is running"}


# CREATE BOOKING

@app.post("/bookings")
def create_booking(
    booking: BookingCreate,
    current_user: dict = Depends(get_current_user)
):

    # Validate room ID
    try:
        room_object_id = ObjectId(booking.room_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail="Invalid room ID"
        )

    # Get room details from Room Service
    room = get_room_details(booking.room_id)

    # Validate booking date
    try:
        booking_date = datetime.strptime(
            booking.booking_date, "%Y-%m-%d"
        ).date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid date. Use YYYY-MM-DD format."
        )

    if booking_date < datetime.today().date():
        raise HTTPException(
            status_code=400,
            detail="Booking date cannot be in the past."
        )

    # Get location details returned by Room Service
    location_name = room["location"]
    location_id = room["location_id"]

    # Ask Weather Service for the temperature
    temperature = get_weather_temperature(
        location_id,
        booking.booking_date
    )

    # Calculate final price
    final_price = calculate_weather_price(
        room["base_price"],
        temperature
    )

    # Save booking
    new_booking = {
        "room_id": ObjectId(room["id"]),
        "user_id": current_user["_id"],
        "booking_date": booking.booking_date,
        "base_price": room["base_price"],
        "temperature": temperature,
        "final_price": final_price
    }

    try:
        result = bookings_collection.insert_one(new_booking)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="This room is already booked for that date."
        )

    return {
        "status": "success",
        "message": "Room booked successfully",
        "booking_id": str(result.inserted_id),
        "room": room["name"],
        "location": location_name,
        "booking_date": booking.booking_date,
        "temperature": temperature,
        "base_price": room["base_price"],
        "final_price": final_price
    }


# VIEW THE LOGGED-IN USER'S BOOKINGS

@app.get("/bookings")
def get_all_bookings(
    current_user: dict = Depends(get_current_user)
):

    bookings = list(
        bookings_collection.find({
            "user_id": current_user["_id"]
        }).sort("booking_date", 1)
    )

    rooms = {
        str(room["_id"]): room["name"]
        for room in rooms_collection.find()
    }

    locations = {
        str(location["_id"]): location["name"]
        for location in locations_collection.find()
    }

    result = []

    for booking in bookings:

        room_record = rooms_collection.find_one({
            "_id": booking["room_id"]
        })

        location_name = "Unknown"

        if room_record:
            location_name = locations.get(
                str(room_record["location_id"]),
                "Unknown"
            )

        result.append({
            "booking_id": str(booking["_id"]),
            "room": rooms.get(
                str(booking["room_id"]),
                "Unknown"
            ),
            "location": location_name,
            "booking_date": booking["booking_date"],
            "base_price": booking["base_price"],
            "temperature": booking["temperature"],
            "final_price": booking["final_price"]
        })

    return {
        "status": "success",
        "total_bookings": len(result),
        "bookings": result
    }
