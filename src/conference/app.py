import os
from dotenv import load_dotenv
import random
from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from conference.database import (
    locations_collection,
    rooms_collection,
    forecasts_collection,
    bookings_collection,
    users_collection
)

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from .env")

# AUTHENTICATION SETTINGS

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# PASSWORD HASHING

def hash_password(password: str):
    return password_context.hash(password)


def verify_password(plain_password: str, hashed_password: str):
    return password_context.verify(
        plain_password,
        hashed_password
    )

# CREATE JWT ACCESS TOKEN

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt

# GET CURRENT LOGGED-IN USER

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

# --------------------------------------------------
# WEATHER-BASED ROOM PRICING
# --------------------------------------------------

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

    final_price = base_price * (1 + adjustment)

    return round(final_price, 2)

app = FastAPI(
    title="Conference Room Booking API",
    description="Conference locations, rooms and weather forecasts",
    version="1.0.0"
)


# --------------------------------------------------
# 1. INITIALISE MONGODB AND SEED DATA
# --------------------------------------------------

def initialize_database():

    # Ensure a room cannot be booked twice on the same date
    bookings_collection.create_index(
        [("room_id", 1), ("booking_date", 1)],
        unique=True
    )

    # Ensure usernames and emails are unique
    users_collection.create_index("username", unique=True)
    users_collection.create_index("email", unique=True)

    # Ensure forecasts are unique per location and date
    forecasts_collection.create_index(
        [("location_id", 1), ("date", 1)],
        unique=True
    )

    # Ensure a room name is unique within its location
    rooms_collection.create_index(
        [("location_id", 1), ("name", 1)],
        unique=True
    )

    locations = [
        "London",
        "Manchester",
        "Birmingham",
        "Glasgow",
        "Edinburgh"
    ]

    for name in locations:
        locations_collection.update_one(
            {"name": name},
            {"$setOnInsert": {"name": name}},
            upsert=True
        )

    # Seed rooms for each location
    room_data = [
        ("London", "Room White Rose", 22, 220),
        ("London", "Room Red Rose", 40, 450),
        ("London", "Room Pink Rose", 90, 1000),

        ("Manchester", "Room Star", 15, 180),
        ("Manchester", "Room Celestial", 30, 350),

        ("Birmingham", "Room Justice", 10, 90),
        ("Birmingham", "Room Justitia", 25, 160),

        ("Glasgow", "Room Leanna", 12, 110),
        ("Glasgow", "Room Leonora", 30, 300),

        ("Edinburgh", "Room Emma", 10, 100),
        ("Edinburgh", "Room Ella", 25, 170)
    ]

    for location_name, room_name, capacity, price in room_data:

        location = locations_collection.find_one(
            {"name": location_name}
        )

        rooms_collection.update_one(
            {
                "location_id": location["_id"],
                "name": room_name
            },
            {
                "$setOnInsert": {
                    "name": room_name,
                    "location_id": location["_id"],
                    "capacity": capacity,
                    "base_price": price
                }
            },
            upsert=True
        )


@app.on_event("startup")
def startup():
    initialize_database()


# --------------------------------------------------
# 2. LOCATIONS
# --------------------------------------------------

@app.post("/locations")
def add_location(name: str):

    name = name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Location name is required"
        )

    existing = locations_collection.find_one({
        "name": {"$regex": f"^{name}$", "$options": "i"}
    })

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Location already exists"
        )

    result = locations_collection.insert_one({
        "name": name
    })

    return {
        "status": "success",
        "message": "Location added successfully",
        "id": str(result.inserted_id),
        "name": name
    }


@app.get("/locations")
def get_locations():

    locations = list(
        locations_collection.find().sort("name", 1)
    )

    for location in locations:
        location["_id"] = str(location["_id"])

    return {
        "status": "success",
        "locations": locations
    }


# --------------------------------------------------
# 3. CONFERENCE ROOMS
# --------------------------------------------------

class RoomCreate(BaseModel):
    name: str
    location_id: str
    capacity: int = Field(gt=0)
    base_price: float = Field(ge=0)

class UserCreate(BaseModel):
    username: str
    email: str
    password: str


@app.post("/rooms")
def add_room(room: RoomCreate):

    try:
        location_object_id = ObjectId(room.location_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail="Invalid location ID"
        )

    location = locations_collection.find_one({
        "_id": location_object_id
    })

    if not location:
        raise HTTPException(
            status_code=404,
            detail="Location not found"
        )

    room_name = room.name.strip()

    if not room_name:
        raise HTTPException(
            status_code=400,
            detail="Room name is required"
        )

    new_room = {
        "name": room_name,
        "location_id": location_object_id,
        "capacity": room.capacity,
        "base_price": room.base_price
    }

    try:
        result = rooms_collection.insert_one(new_room)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="A room with this name already exists at this location"
        )

    return {
        "status": "success",
        "message": "Room added successfully",
        "id": str(result.inserted_id),
        "name": room_name,
        "location": location["name"],
        "capacity": room.capacity,
        "base_price": room.base_price
    }


@app.get("/rooms")
def get_rooms():

    rooms = list(
        rooms_collection.find().sort("name", 1)
    )

    locations = {
        str(location["_id"]): location["name"]
        for location in locations_collection.find()
    }

    result = []

    for room in rooms:
        result.append({
            "id": str(room["_id"]),
            "name": room["name"],
            "location": locations.get(
                str(room["location_id"]),
                "Unknown"
            ),
            "capacity": room["capacity"],
            "base_price": room["base_price"]
        })

    return {
        "status": "success",
        "rooms": result
    }


# --------------------------------------------------
# 4. BOOKING DATA MODEL
# --------------------------------------------------

class BookingCreate(BaseModel):
    room_id: str
    booking_date: str


# --------------------------------------------------
# 4. WEATHER FORECAST
# --------------------------------------------------

@app.get("/forecast")
def get_forecast(location: str = None, date: str = None):

    if not location or not date:
        raise HTTPException(
            status_code=400,
            detail="Location and date are required."
        )

    # Validate date format
    try:
        forecast_date = datetime.strptime(
            date, "%Y-%m-%d"
        ).date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid date. Use YYYY-MM-DD format."
        )

    # Reject dates in the past
    if forecast_date < datetime.today().date():
        raise HTTPException(
            status_code=400,
            detail="Forecast date cannot be in the past."
        )

    # Find location by MongoDB ID or name
    location_record = None

    try:
        location_record = locations_collection.find_one({
            "_id": ObjectId(location)
        })
    except InvalidId:
        pass

    if location_record is None:
        location_record = locations_collection.find_one({
            "name": {
                "$regex": f"^{location.strip()}$",
                "$options": "i"
            }
        })

    if location_record is None:
        raise HTTPException(
            status_code=404,
            detail=f"Location '{location}' does not exist."
        )

    location_id = location_record["_id"]

    # Check whether a forecast already exists
    existing_forecast = forecasts_collection.find_one({
        "location_id": location_id,
        "date": date
    })

    if existing_forecast:
        temperature = existing_forecast["temperature"]

    else:
        temperature = random.randint(-12, 35)

        try:
            forecasts_collection.insert_one({
                "location_id": location_id,
                "date": date,
                "temperature": temperature
            })
        except DuplicateKeyError:
            # Another request may have saved it first
            pass

        saved_forecast = forecasts_collection.find_one({
            "location_id": location_id,
            "date": date
        })

        temperature = saved_forecast["temperature"]

    return {
        "status": "success",
        "location": location_record["name"],
        "date": date,
        "temp": temperature
    }


# --------------------------------------------------
# 5. VIEW ALL SAVED FORECASTS
# --------------------------------------------------

@app.get("/forecasts")
def get_all_forecasts():

    forecasts = list(
        forecasts_collection.find().sort("date", 1)
    )

    locations = {
        str(location["_id"]): location["name"]
        for location in locations_collection.find()
    }

    result = []

    for forecast in forecasts:
        result.append({
            "location": locations.get(
                str(forecast["location_id"]),
                "Unknown"
            ),
            "date": forecast["date"],
            "temp": forecast["temperature"]
        })

    return {
        "status": "success",
        "forecasts": result
    }


# --------------------------------------------------
# 6. CREATE A BOOKING
# --------------------------------------------------

@app.post("/bookings")
def create_booking(
    booking: BookingCreate,
    current_user: dict = Depends(get_current_user)
):

    # Validate the room ID
    try:
        room_object_id = ObjectId(booking.room_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail="Invalid room ID"
        )

    # Find the requested room
    room = rooms_collection.find_one({
        "_id": room_object_id
    })

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    # Validate the booking date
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

    # Find the location
    location = locations_collection.find_one({
        "_id": room["location_id"]
    })

    if not location:
        raise HTTPException(
            status_code=404,
            detail="Room location not found"
        )

    # Get the weather forecast
    forecast = forecasts_collection.find_one({
        "location_id": location["_id"],
        "date": booking.booking_date
    })

    if not forecast:
        temperature = random.randint(-12, 35)

        forecasts_collection.insert_one({
            "location_id": location["_id"],
            "date": booking.booking_date,
            "temperature": temperature
        })
    else:
        temperature = forecast["temperature"]

    # Calculate the final booking price
    final_price = calculate_weather_price(
        room["base_price"],
        temperature
    )

    # Save the booking
    new_booking = {
        "room_id": room["_id"],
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
        "location": location["name"],
        "booking_date": booking.booking_date,
        "temperature": temperature,
        "base_price": room["base_price"],
        "final_price": final_price
    }


# --------------------------------------------------
# 7. VIEW ALL BOOKINGS
# --------------------------------------------------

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

        room = rooms.get(
            str(booking["room_id"]),
            "Unknown"
        )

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
            "room": room,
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

# --------------------------------------------------
# 8. USER REGISTRATION
# --------------------------------------------------

@app.post("/register")
def register_user(user: UserCreate):

    username = user.username.strip()
    email = user.email.strip().lower()

    if not username or not email or len(user.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Username and email are required. Password must be at least 8 characters."
        )

    new_user = {
        "username": username,
        "email": email,
        "password": hash_password(user.password)
    }

    try:
        result = users_collection.insert_one(new_user)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists"
        )

    return {
        "status": "success",
        "message": "User registered successfully",
        "user_id": str(result.inserted_id),
        "username": username
    }

# --------------------------------------------------
# 9. USER LOGIN
# --------------------------------------------------

@app.post("/login")
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends()
):

    user = users_collection.find_one({
        "username": form_data.username
    })

    if not user or not verify_password(
        form_data.password,
        user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password"
        )

    access_token = create_access_token(
        data={"sub": user["username"]}
    )

    return {
        "status": "success",
        "message": "Login successful",
        "username": user["username"],
        "access_token": access_token,
        "token_type": "bearer"
    }