from fastapi import FastAPI, HTTPException, status, Request, Form, File, UploadFile
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from .models import UserSignup, UserLogin, UserResetPassword, HabitCreate
from .db import supabase
from .security import get_password_hash, verify_password
from .stress_scanner import process_stress_scan, get_latest_stress_scan, get_all_stress_scans

app = FastAPI()

# Custom Validation Handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Check if it's a password length error or missing field
    errors = exc.errors()
    for error in errors:
        loc = error.get('loc', [])
        msg = error.get('msg', '')
        
        if 'password' in loc and ('max_length' in error.get('type', '') or 'maximum 10 characters' in str(exc)):
             return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Password must be maximum 10 characters"}
            )
        if error.get('type') == 'value_error.missing':
             return JSONResponse(
                status_code=400,
                content={"success": False, "message": "All fields are required"}
            )
    
    return JSONResponse(
        status_code=400,
        content={"success": False, "message": "All fields are required"}
    )

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
TEMPLATES_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"
PUBLIC_DIR = FRONTEND_DIR / "public"

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/public", StaticFiles(directory=str(PUBLIC_DIR)), name="public")

# Jinja2 Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# --- HTML Routes ---
@app.get("/", response_class=HTMLResponse, name="index")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/signup", response_class=HTMLResponse, name="signup")
async def read_signup(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})

@app.get("/forgot-password.html", response_class=HTMLResponse, name="forgot_password")
async def read_forgot_password(request: Request):
    return templates.TemplateResponse("forgot-password.html", {"request": request})

@app.get("/reset-password", response_class=HTMLResponse, name="reset_password")
async def read_reset_password(request: Request):
    return templates.TemplateResponse("reset_password.html", {"request": request})

@app.get("/homepage.html", response_class=HTMLResponse, name="homepage")
async def read_homepage(request: Request):
    return templates.TemplateResponse("homepage.html", {"request": request})

@app.get("/chatbot.html", response_class=HTMLResponse, name="chatbot")
async def read_chatbot(request: Request):
    return templates.TemplateResponse("chatbot.html", {"request": request})

@app.get("/verify-otp", response_class=HTMLResponse, name="verify_otp")
async def read_verify_otp(request: Request):
    return templates.TemplateResponse("verify-otp.html", {"request": request})

@app.get("/habit-tracker", response_class=HTMLResponse, name="habit_tracker")
async def read_habit_tracker(request: Request):
    return templates.TemplateResponse("habit-tracker.html", {"request": request})

@app.get("/stress-scanner", response_class=HTMLResponse, name="stress_scanner")
async def read_stress_scanner(request: Request):
    return templates.TemplateResponse("stress-scanner.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse, name="dashboard")
async def read_dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

# --- API Endpoints ---

@app.post("/signup")
async def signup(user: UserSignup):
    try:
        res = supabase.table("users").select("*").eq("email", user.email).execute()
        if res.data:
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "User already exists, please sign in"}
            )
        
        hashed_pwd = get_password_hash(user.password)
        data = {
            "full_name": user.full_name,
            "email": user.email,
            "password": hashed_pwd
        }
        supabase.table("users").insert(data).execute()
        return {"success": True, "message": "Signup successful"}
    except Exception as e:
        print(f"Signup error: {e}")
        if "Password must be maximum 10 characters" in str(e):
             return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Password must be maximum 10 characters"}
            )
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Internal server error"}
        )

@app.post("/login")
async def login(user: UserLogin):
    try:
        res = supabase.table("users").select("*").eq("email", user.email).execute()
        if not res.data:
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Email does not exist, please signup first"}
            )
        
        db_user = res.data[0]
        if not verify_password(user.password, db_user["password"]):
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Wrong password"}
            )
            
        return {
            "success": True, 
            "message": "Login successful",
            "redirect": "/homepage.html",
            "user": {"email": db_user["email"], "full_name": db_user.get("full_name")}
        }
    except Exception as e:
        print(f"Login error: {e}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Internal server error"}
        )

@app.post("/reset-password")
async def reset_password(data: UserResetPassword):
    try:
        res = supabase.table("users").select("*").eq("email", data.email).execute()
        if not res.data:
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Email not registered, please signup first"}
            )

        hashed_pwd = get_password_hash(data.new_password)
        supabase.table("users").update({"password": hashed_pwd}).eq("email", data.email).execute()
        return {"success": True, "message": "Password reset successful, please sign in"}
    except ValueError as e:
         return JSONResponse(
            status_code=400,
            content={"success": False, "message": str(e)}
        )
    except Exception as e:
        print(f"Reset pwd error: {e}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Internal server error"}
        )

@app.post("/submit-habits")
async def submit_habits(habit: HabitCreate):
    try:
        data = habit.dict()
        supabase.table("habits").insert(data).execute()
        return {"success": True, "message": "Habits saved successfully"}
    except Exception as e:
        print(f"Habit submission error: {e}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Failed to save habits"}
        )

@app.get("/api/habits")
async def get_habits(email: str):
    try:
        res = supabase.table("habits").select("*").eq("email", email).order("timestamp", desc=True).execute()
        return {"success": True, "data": res.data}
    except Exception as e:
        print(f"Fetch habits error: {e}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Failed to fetch habits"}
        )

@app.post("/scan")
async def scan_stress(email: str = Form(...), images: list[UploadFile] = File(...)):
    if not email:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "User email is missing"}
        )
    
    try:
        analysis = await process_stress_scan(email, images)
        return {"success": True, "data": analysis}
    except ValueError as e:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": str(e)}
        )
    except Exception as e:
        print(f"Scan error: {e}")
        return JSONResponse(
            status_code=500, 
            content={"success": False, "message": "Internal processing error"}
        )

@app.get("/api/latest-scan")
async def get_latest_scan_endpoint(email: str):
    try:
        data = await get_latest_stress_scan(email)
        return {"success": True, "data": data}
    except Exception as e:
        print(f"Fetch latest scan error: {e}")
        return JSONResponse(status_code=500, content={"success": False, "message": "Failed to fetch scan"})

@app.get("/api/scans")
async def get_scans_endpoint(email: str, limit: int = 5):
    try:
        data = await get_all_stress_scans(email, limit)
        return {"success": True, "data": data}
    except Exception as e:
        print(f"Fetch scans error: {e}")
        return JSONResponse(status_code=500, content={"success": False, "message": "Failed to fetch scans"})
