from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os

# Work from this project folder, so templates/, static/ and the SQLite file are
# found even when a host starts the app from another folder (e.g. PythonAnywhere).
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from database import Base, engine, get_db
from models import User, UserRole
from auth import (
    hash_password,
    verify_password,
    create_access_token,
)
from deps import templates, COOKIE_NAME, get_current_user, render
from models import DEPARTMENTS
from routers import recycling, bins, rewards, admin, reports

# Create the database tables if they don't exist yet.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="UniGreen")

os.makedirs("static/uploads", exist_ok=True)   # photo proofs are saved here
app.mount("/static", StaticFiles(directory="static"), name="static")

# Feature pages, each in its own file under routers/
app.include_router(recycling.router)   # Log Bottles, Points History, Guide, Verify Entries (Fizza)
app.include_router(bins.router)        # Report Bin, Manage Bins, Bin Reports (Fizza)
app.include_router(rewards.router)     # Rewards, Coupons, Confirm Coupons, Leaderboard (Charisma)
app.include_router(admin.router)       # Admin dashboard, Users, Events, Pickups, Bin Map (Irta)
app.include_router(reports.router)     # Waste Report
# --- Public pages ---

@app.get("/", response_class=HTMLResponse)
def welcome(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)     # logged in? show "My dashboard" instead of "Log in"
    return templates.TemplateResponse(request, "welcome.html",
                                      {"title": "UniGreen", "user": user, **rewards.welcome_data(db)})


# --- Signup ---

@app.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return templates.TemplateResponse(request, "signup.html", {"departments": DEPARTMENTS})


@app.post("/signup")
def signup_submit(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    department: str = Form(""),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()
    if not (email.endswith("@student.uet.edu.pk") or email.endswith("@uet.edu.pk")):
        return templates.TemplateResponse(
            request,
            "signup.html",
            {"error": "Please use your UET email (ending in @student.uet.edu.pk).",
             "departments": DEPARTMENTS},
            status_code=400,
        )

    if department not in DEPARTMENTS:
        return templates.TemplateResponse(
            request,
            "signup.html",
            {"error": "Please choose your department.", "departments": DEPARTMENTS},
            status_code=400,
        )

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return templates.TemplateResponse(
            request,
            "signup.html",
            {"error": "An account with this email already exists.", "departments": DEPARTMENTS},
            status_code=400,
        )

    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=UserRole.student,
        department=department,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role.value)
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(COOKIE_NAME, token, httponly=True, max_age=60 * 60 * 24)
    return response


# --- Login ---

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {})


@app.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Incorrect email or password."},
            status_code=401,
        )

    token = create_access_token(user.id, user.role.value)
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(COOKIE_NAME, token, httponly=True, max_age=60 * 60 * 24)
    return response


# --- Logout ---

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie(COOKIE_NAME)
    return response


# --- Dashboard (protected) ---

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login")
    return render(request, "dashboard.html", user, db, **rewards.dashboard_data(user, db))

