import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt
from pymongo.errors import DuplicateKeyError

from auth_service.database import users_collection

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from .env")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

app = FastAPI(
    title="Authentication Service",
    description="Handles registration, login and authentication",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# USER MODEL

class UserCreate(BaseModel):
    username: str
    email: str
    password: str


# PASSWORD HASHING

def hash_password(password: str):
    return password_context.hash(password)


def verify_password(plain_password: str, hashed_password: str):
    return password_context.verify(
        plain_password,
        hashed_password
    )


# CREATE JWT TOKEN

def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


@app.on_event("startup")
def startup():

    users_collection.create_index(
        "username",
        unique=True
    )

    users_collection.create_index(
        "email",
        unique=True
    )


@app.get("/")
def home():
    return {"message": "Authentication Service is running"}


# REGISTER USER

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
    "password": hash_password(user.password),
    "role": "user"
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


# LOGIN USER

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

    role = user.get("role", "user")

    access_token = create_access_token(
        data={
            "sub": user["username"],
            "role": role
        }
    )

    return {
        "status": "success",
        "message": "Login successful",
        "username": user["username"],
        "role": user.get("role", "user"),
        "access_token": access_token,
        "token_type": "bearer"
    }