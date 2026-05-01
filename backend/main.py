from fastapi import FastAPI, APIRouter, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import User, Base
from jose import jwt
from datetime import datetime, timedelta
from pydantic import BaseModel

# ---------------- APP ----------------
app = FastAPI()

# ---------------- CORS ----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- ROUTER ----------------
router = APIRouter()

# ---------------- DB INIT ----------------
Base.metadata.create_all(bind=engine)

# ---------------- HOME ----------------
@app.get("/")
def home():
    return {"message": "API Running 🚀"}

# ---------------- CONFIG ----------------
SECRET_KEY = "mysecretkey123"
ALGORITHM = "HS256"

# ---------------- DB ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------- SCHEMAS ----------------
class LoginRequest(BaseModel):
    email: str
    password: str

class SignupRequest(BaseModel):
    username: str
    email: str
    password: str

# ---------------- JWT ----------------
def create_token(data: dict):
    payload = data.copy()
    payload.update({
        "exp": datetime.utcnow() + timedelta(hours=2)
    })
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# ---------------- SIGNUP ----------------
@router.post("/signup")
def signup(data: SignupRequest, db: Session = Depends(get_db)):

    user_exists = db.query(User).filter(User.email == data.email).first()

    if user_exists:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        username=data.username,
        email=data.email,
        password=data.password
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User created successfully"}

# ---------------- LOGIN ----------------
@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):

    user = db.query(User).filter(
        User.email == data.email,
        User.password == data.password
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token({"email": user.email})

    return {
        "access_token": token,
        "token_type": "bearer"
    }

# ---------------- AUTH ----------------
def get_current_user(authorization: str = Header(None)):

    if not authorization:
        raise HTTPException(status_code=401, detail="Token missing")

    token = authorization.replace("Bearer ", "")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

# ---------------- ADMIN DASHBOARD ----------------
@router.get("/admin/dashboard")
def admin_dashboard(
    user=Depends(get_current_user),
    db: Session = Depends(get_db)
):

    #  Only admin allowed
    if user["email"] != "admin@gmail.com":
        raise HTTPException(status_code=403, detail="Not authorized")

    users = db.query(User).all()

    return {
        "total_users": len(users),
        "total_logins": len(users),
        "login_history": [
            {
                "username": u.username,
                "email": u.email,
                "login_time": "N/A"
            }
            for u in users
        ]
    }

# ---------------- INCLUDE ROUTER (LAST LINE) ----------------
app.include_router(router)