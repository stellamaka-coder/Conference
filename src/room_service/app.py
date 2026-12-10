from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from room_service.database import (
    locations_collection,
    rooms_collection
)

app = FastAPI(
    title="Room and Location Service",
    description="Manages conference locations and rooms",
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


# ROOM DATA MODEL

class RoomCreate(BaseModel):
    name: str
    location_id: str
    capacity: int = Field(gt=0)
    base_price: float = Field(ge=0)


# INITIALISE DATABASE AND SEED DATA

def initialize_database():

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

        location = locations_collection.find_one({
            "name": location_name
        })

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


# HOME

@app.get("/")
def home():
    return {"message": "Room and Location Service is running"}


# ADD LOCATION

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


# VIEW LOCATIONS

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


# ADD ROOM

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


# VIEW ROOMS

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

    # VIEW ONE ROOM

@app.get("/rooms/{room_id}")
def get_room(room_id: str):

    try:
        room_object_id = ObjectId(room_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail="Invalid room ID"
        )

    room = rooms_collection.find_one({
        "_id": room_object_id
    })

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    location = locations_collection.find_one({
        "_id": room["location_id"]
    })

    if not location:
        raise HTTPException(
            status_code=404,
            detail="Room location not found"
        )

    return {
        "id": str(room["_id"]),
        "name": room["name"],
        "location_id": str(location["_id"]),
        "location": location["name"],
        "capacity": room["capacity"],
        "base_price": room["base_price"]
    }