import random
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException
from pymongo.errors import DuplicateKeyError

from weather_service.database import (
    locations_collection,
    forecasts_collection
)

app = FastAPI(
    title="Weather Service",
    description="Provides and stores conference location weather forecasts",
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

@app.on_event("startup")
def startup():
    forecasts_collection.create_index(
        [("location_id", 1), ("date", 1)],
        unique=True
    )


@app.get("/")
def home():
    return {"message": "Weather Service is running"}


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