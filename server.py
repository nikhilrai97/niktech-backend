from fastapi import FastAPI, HTTPException
from database import users_collection, attendance_collection
from models import user_model, attendance_model
from auth import hash_password, verify_password, create_token
from bson import ObjectId
from datetime import datetime

app = FastAPI()

# -------------------------
# REGISTER USER
# -------------------------
@app.post("/register")
def register(user: dict):
    if users_collection.find_one({"email": user["email"]}):
        raise HTTPException(status_code=400, detail="Email already exists")

    user["password"] = hash_password(user["password"])
    users_collection.insert_one(user)
    return {"message": "User registered"}

# -------------------------
# LOGIN
# -------------------------
@app.post("/login")
def login(data: dict):
    user = users_collection.find_one({"email": data["email"]})

    if not user or not verify_password(data["password"], user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token({"id": str(user["_id"])})
    return {"token": token, "user": user_model(user)}

# -------------------------
# GET USERS (ADMIN)
# -------------------------
@app.get("/users")
def get_users():
    users = users_collection.find()
    return [user_model(u) for u in users]

# -------------------------
# CHECK IN (ESP32 / APP)
# -------------------------
@app.post("/checkin")
def check_in(data: dict):
    fingerprint_id = data["fingerprint_id"]

    user = users_collection.find_one({"fingerprint_id": fingerprint_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    record = {
        "user_id": str(user["_id"]),
        "check_in": datetime.now(),
        "status": "present"
    }

    attendance_collection.insert_one(record)
    return {"message": "Checked in"}

# -------------------------
# CHECK OUT
# -------------------------
@app.post("/checkout")
def check_out(data: dict):
    record = attendance_collection.find_one({"_id": ObjectId(data["attendance_id"])})

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    attendance_collection.update_one(
        {"_id": record["_id"]},
        {"$set": {"check_out": datetime.now()}}
    )

    return {"message": "Checked out"}

# -------------------------
# TODAY ATTENDANCE
# -------------------------
@app.get("/attendance/today")
def today_attendance():
    today = datetime.now().date()

    records = attendance_collection.find()

    result = []
    for r in records:
        if r["check_in"].date() == today:
            result.append(attendance_model(r))

    return result

# -------------------------
# TODAY STATS
# -------------------------
@app.get("/stats/today")
def today_stats():
    today = datetime.now().date()
    records = attendance_collection.find()

    present = 0
    for r in records:
        if r["check_in"].date() == today:
            present += 1

    total = users_collection.count_documents({})

    return {
        "present_today": present,
        "absent_today": total - present,
        "total_employees": total
    }