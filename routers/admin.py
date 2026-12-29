"""Admin dashboard and Manage Users, by Irta."""
from datetime import date

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, is_admin, render
from routers.reports import recycling_summary
from models import (Bin, BinReport, GreenEvent, PickupRequest, RecycleLog,
                    Redemption, User, UserRole)
router = APIRouter()


# ---------- Admin dashboard ----------

@router.get("/admin")
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)

    today = date.today()
    stats = {
        "Students": db.query(User).filter(User.role == UserRole.student).count(),
        "Entries to verify": db.query(RecycleLog).filter(RecycleLog.status == "pending").count(),
        "Open bin reports": db.query(BinReport).filter(BinReport.status == "open").count(),
        "Unfinished pickups": db.query(PickupRequest).filter(PickupRequest.status != "completed").count(),
        "Active events": db.query(GreenEvent).filter(GreenEvent.start_date <= today,
                                                     GreenEvent.end_date >= today).count(),
        "Unused coupons": db.query(Redemption).filter(Redemption.status == "issued").count(),
    }
    links = {"Students": "/admin/users", "Entries to verify": "/admin/entries",
             "Open bin reports": "/admin/reports", "Unfinished pickups": "/admin/pickups",
             "Active events": "/admin/events", "Unused coupons": "/admin/coupons"}
    return render(request, "admin_dashboard.html", user, db, stats=stats, links=links,
                  report=recycling_summary(db))


# ---------- Manage Users ----------

@router.get("/admin/users")
def users_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)
    users = db.query(User).order_by(User.full_name).all()
    return render(request, "admin_users.html", user, db, users=users)


@router.post("/admin/users/{user_id}/role")
def change_role(user_id: int, request: Request, role: str = Form(...),
                db: Session = Depends(get_db)):
    admin = get_current_user(request, db)
    if not admin:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(admin):
        return RedirectResponse(url="/dashboard", status_code=303)

    target = db.query(User).filter(User.id == user_id).first()
    # You can't change your own role, so there is always at least one admin
    if target and target.id != admin.id and role in ("student", "admin"):
        target.role = UserRole(role)
        db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)

# ---------- Green Events ----------

def events_page(request, user, db, error=None, status_code=200):
    events = db.query(GreenEvent).order_by(GreenEvent.start_date.desc()).all()
    return render(request, "admin_events.html", user, db, status_code=status_code,
                  events=events, error=error, today=date.today())


@router.get("/admin/events")
def events_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)
    return events_page(request, user, db)


@router.post("/admin/events")
def event_add(request: Request, title: str = Form(...), description: str = Form(""),
              start_date: date = Form(...), end_date: date = Form(...),
              bonus_multiplier: float = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)

    title = title.strip()
    if not title or len(title) > 120:
        return events_page(request, user, db, "Title is required (up to 120 characters).", 400)
    if end_date < start_date:
        return events_page(request, user, db, "End date can't be before the start date.", 400)
    if not 1 < bonus_multiplier <= 5:
        return events_page(request, user, db, "Multiplier must be above 1 and at most 5.", 400)

    db.add(GreenEvent(title=title, description=description.strip() or None,
                      start_date=start_date, end_date=end_date,
                      bonus_multiplier=bonus_multiplier, created_by=user.id))
    db.commit()
    return RedirectResponse(url="/admin/events", status_code=303)

# ---------- Pickups ----------

def pickups_page(request, user, db, error=None, status_code=200):
    pickups = db.query(PickupRequest).order_by(PickupRequest.requested_at.desc()).all()
    return render(request, "admin_pickups.html", user, db, status_code=status_code,
                  pickups=pickups, error=error, today=date.today())


@router.get("/admin/pickups")
def pickups_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)
    return pickups_page(request, user, db)


@router.post("/admin/pickups/{pickup_id}/schedule")
def pickup_schedule(pickup_id: int, request: Request, pickup_date: date = Form(...),
                    db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)
    if pickup_date < date.today():
        return pickups_page(request, user, db, "Pickup date can't be in the past.", 400)

    pickup = db.query(PickupRequest).filter(PickupRequest.id == pickup_id).first()
    if pickup and pickup.status == "requested":
        pickup.status = "scheduled"
        pickup.pickup_date = pickup_date
        db.commit()
    return RedirectResponse(url="/admin/pickups", status_code=303)


@router.post("/admin/pickups/{pickup_id}/complete")
def pickup_complete(pickup_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return RedirectResponse(url="/dashboard", status_code=303)

    pickup = db.query(PickupRequest).filter(PickupRequest.id == pickup_id).first()
    if pickup and pickup.status == "scheduled":
        pickup.status = "completed"
        if pickup.bin.status == "full":     # the bin has been emptied
            pickup.bin.status = "active"
        db.commit()
    return RedirectResponse(url="/admin/pickups", status_code=303)

# ---------- Bin Map (students and admins) ----------

@router.get("/map")
def bin_map(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    places = {}
    for b in db.query(Bin).order_by(Bin.location, Bin.bin_code).all():
        places.setdefault(b.location, []).append(b)
    return render(request, "map.html", user, db, places=places)