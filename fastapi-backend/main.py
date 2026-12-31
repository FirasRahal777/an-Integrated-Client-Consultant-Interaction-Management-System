import os
import random
import string
from datetime import datetime
from typing import List, Literal, Optional

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from pymongo import MongoClient

from security import (
    create_token,
    current_user,
    ensure_self_or_consultant,
    hash_password,
    require_consultant,
    verify_password,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:4200").split(","),
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

client = MongoClient(os.getenv("MONGO_URL", "mongodb://localhost:27017/"))

db = client["cl_cons"]
users_collection = db["users"]
devices_collection = db["devices"]
tickets_collection = db["tickets"]
cons_collection = db["cons"]
map_collection = db["map"]
responses_collection = db["responses"]

TicketStatus = Literal["Créé", "Vu", "Traitement", "Répondu"]


# ---------- Models ----------

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class DeviceCreate(BaseModel):
    device_name: str
    device_id: Optional[str] = None
    type: str
    index: str
    construction: str
    model: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    ip: str
    station: str
    usine: str
    user_email: EmailStr


class ResponseModel(BaseModel):
    device_id: str
    message: str
    youtube_link: Optional[str] = None
    consultant_email: Optional[str] = None


class Ticket(BaseModel):
    breve_description: str
    info_complementaires: Optional[str] = ""
    device_name: str
    device_id: str
    type_probleme: Literal["hardware", "software"]
    user_email: EmailStr


class StatusUpdate(BaseModel):
    status: TicketStatus


class ClientCreate(BaseModel):
    username: str
    password: str = ""
    firstname: str
    lastname: str
    email: EmailStr
    job: Optional[str] = ""
    phone: Optional[str] = ""
    address: Optional[str] = ""
    super_user_id: Optional[str] = ""
    status: Optional[bool] = True
    device_reserved: Optional[int] = 0
    device_installed: Optional[int] = 0
    device_connected: Optional[int] = 0


class Dot(BaseModel):
    id: int
    lat: float
    lng: float
    color: str


class SaveDotsPayload(BaseModel):
    email: EmailStr
    dots: List[Dot]


# ---------- Helpers ----------

def serialize(document: dict) -> dict:
    """Make a MongoDB document JSON-safe and never expose password fields."""
    clean = {}
    for key, value in document.items():
        if key in ("password", "password_hash"):
            continue
        if isinstance(value, ObjectId):
            value = str(value)
        elif isinstance(value, datetime):
            value = value.isoformat()
        clean[key] = value
    return clean


def object_id(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=400, detail="Invalid id")
    return ObjectId(value)


def validate_password(password: str) -> None:
    strong = (
        len(password) >= 8
        and any(c.islower() for c in password)
        and any(c.isupper() for c in password)
        and any(c.isdigit() for c in password)
    )
    if not strong:
        raise HTTPException(
            status_code=422,
            detail="Password needs 8+ characters with lowercase, uppercase and a number",
        )


def validate_client(data: dict) -> None:
    phone = (data.get("phone") or "").strip()
    if not phone.isdigit() or len(phone) != 10:
        raise HTTPException(status_code=422, detail="Phone must be a 10-digit number")
    data["phone"] = phone
    if len(data.get("username", "")) < 3:
        raise HTTPException(status_code=422, detail="Username must be at least 3 characters")


def authenticate(collection, req: LoginRequest, role: str) -> dict:
    account = collection.find_one({"email": req.email})
    stored = account.get("password_hash") if account else None
    if not verify_password(stored, req.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {
        "message": "Login successful",
        "user_id": str(account["_id"]),
        "email": account["email"],
        "token": create_token(account["email"], role),
    }


# ---------- Authentication ----------

@app.post("/login")
def login(req: LoginRequest):
    return authenticate(users_collection, req, "client")


@app.post("/cons_login")
def cons_login(req: LoginRequest):
    return authenticate(cons_collection, req, "consultant")


@app.get("/is_consultant")
def is_consultant(user: dict = Depends(current_user)):
    return {"is_consultant": user["role"] == "consultant"}


# ---------- Clients (consultants only) ----------

@app.get("/users")
def get_clients(user: dict = Depends(require_consultant)):
    return [serialize(c) for c in users_collection.find()]


@app.post("/users")
def add_client(new_client: ClientCreate, user: dict = Depends(require_consultant)):
    data = new_client.model_dump()
    validate_client(data)
    password = data.pop("password")
    validate_password(password)
    if users_collection.find_one({"email": data["email"]}):
        raise HTTPException(status_code=409, detail="A client with this email already exists")

    now = datetime.utcnow()
    data.update(password_hash=hash_password(password), created_at=now, updated_at=now)
    result = users_collection.insert_one(data)
    return {"message": "Client added", "id": str(result.inserted_id)}


@app.put("/users/{user_id}")
def update_client(user_id: str, updated: ClientCreate, user: dict = Depends(require_consultant)):
    data = updated.model_dump(exclude_unset=True)
    validate_client(data)
    password = data.pop("password", "")
    if password:
        validate_password(password)
        data["password_hash"] = hash_password(password)
    data["updated_at"] = datetime.utcnow()

    result = users_collection.update_one({"_id": object_id(user_id)}, {"$set": data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"message": "Client updated"}


@app.delete("/users/{user_id}")
def delete_client(user_id: str, user: dict = Depends(require_consultant)):
    result = users_collection.delete_one({"_id": object_id(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"message": "Client deleted"}


# ---------- Devices ----------

@app.get("/devices")
def get_devices(user_email: str, user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, user_email)
    return [serialize(d) for d in devices_collection.find({"user_email": user_email})]


def generate_unique_device_id() -> str:
    while True:
        new_id = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if not devices_collection.find_one({"device_id": new_id}):
            return new_id


@app.post("/devices")
def create_device(device: DeviceCreate, user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, device.user_email)
    owner = users_collection.find_one({"email": device.user_email})
    if not owner:
        raise HTTPException(status_code=404, detail="User not found")

    data = device.model_dump(exclude_none=True)
    data["device_id"] = data["device_id"].upper() if data.get("device_id") else generate_unique_device_id()
    if devices_collection.find_one({"device_id": data["device_id"]}):
        raise HTTPException(status_code=409, detail="Device ID already in use")

    now = datetime.utcnow()
    data.update(user_id=owner["_id"], created_at=now, updated_at=now)
    result = devices_collection.insert_one(data)
    return {"message": "Device added", "device_id": str(result.inserted_id)}


# ---------- Tickets ----------

@app.post("/tickets")
def create_ticket(ticket: Ticket, user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, ticket.user_email)
    device_id = ticket.device_id.upper()
    if not devices_collection.find_one({"device_id": device_id, "user_email": ticket.user_email}):
        raise HTTPException(status_code=404, detail="Device with this ID not found")

    data = ticket.model_dump()
    data.update(device_id=device_id, id_ticket=device_id, status="Créé", created_at=datetime.utcnow())
    result = tickets_collection.insert_one(data)
    return {"message": "Ticket created successfully", "ticket_id": str(result.inserted_id)}


@app.get("/tickets")
def get_tickets(user: dict = Depends(current_user)):
    query = {} if user["role"] == "consultant" else {"user_email": user["email"]}
    return [serialize(t) for t in tickets_collection.find(query)]


@app.get("/tickets/unresolved_count")
def count_unresolved_tickets(user: dict = Depends(require_consultant)):
    return {"unresolved_count": tickets_collection.count_documents({"status": {"$ne": "Répondu"}})}


@app.put("/tickets/{ticket_id}")
def update_ticket_status(ticket_id: str, update: StatusUpdate, user: dict = Depends(require_consultant)):
    result = tickets_collection.update_one(
        {"_id": object_id(ticket_id)}, {"$set": {"status": update.status}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"message": "Ticket updated"}


@app.delete("/tickets")
def delete_user_tickets(user_email: str = Query(...), user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, user_email)
    result = tickets_collection.delete_many({"user_email": user_email})
    return {"message": f"{result.deleted_count} ticket(s) deleted"}


# ---------- Statistics ----------

@app.get("/device_stats")
def get_device_stats(email: EmailStr, user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, email)
    if user["role"] == "consultant":
        accounts = list(users_collection.find())
    else:
        accounts = list(users_collection.find({"email": email}))

    reserved = sum(a.get("device_reserved", 0) for a in accounts)
    installed = sum(a.get("device_installed", 0) for a in accounts)
    connected = sum(a.get("device_connected", 0) for a in accounts)
    return {
        "device_reserved": reserved,
        "device_installed": installed,
        "device_connected": connected,
        "percentage_reserved": round(reserved / installed * 100) if installed else 0,
        "percentage_connected": round(connected / installed * 100) if installed else 0,
    }


# ---------- Map ----------

@app.get("/map/load")
def load_map_dots(email: EmailStr = Query(...), user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, email)
    if user["role"] == "consultant":
        return {"dots": [dot for doc in map_collection.find() for dot in doc.get("dots", [])]}
    doc = map_collection.find_one({"email": email})
    return {"dots": doc.get("dots", []) if doc else []}


@app.post("/map/save")
def save_map_dots(payload: SaveDotsPayload, user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, payload.email)
    map_collection.update_one(
        {"email": payload.email},
        {"$set": {"dots": [dot.model_dump() for dot in payload.dots]}},
        upsert=True,
    )
    return {"message": "Map dots saved successfully"}


# ---------- Consultant responses ----------

@app.post("/responses")
def create_response(response: ResponseModel, user: dict = Depends(require_consultant)):
    data = response.model_dump()
    data["device_id"] = data["device_id"].upper()
    data["consultant_email"] = user["email"]
    data["created_at"] = datetime.utcnow()
    result = responses_collection.insert_one(data)
    return {"inserted_id": str(result.inserted_id)}


@app.get("/responses")
def get_all_responses(user: dict = Depends(require_consultant)):
    return [serialize(r) for r in responses_collection.find()]


def device_ids_of(email: str) -> list:
    return [d["device_id"] for d in devices_collection.find({"user_email": email}, {"device_id": 1})]


@app.get("/responses/by_user")
def get_responses_by_user(email: EmailStr = Query(...), user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, email)
    query = {"device_id": {"$in": device_ids_of(email)}}
    return [serialize(r) for r in responses_collection.find(query)]


@app.delete("/responses/by_user")
def delete_responses_by_user(email: EmailStr = Query(...), user: dict = Depends(current_user)):
    ensure_self_or_consultant(user, email)
    result = responses_collection.delete_many({"device_id": {"$in": device_ids_of(email)}})
    return {"deleted_count": result.deleted_count}


@app.get("/responses/{device_id}")
def get_responses_by_device(device_id: str, user: dict = Depends(require_consultant)):
    return [serialize(r) for r in responses_collection.find({"device_id": device_id.upper()})]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
