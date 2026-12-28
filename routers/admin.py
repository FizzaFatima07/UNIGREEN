"""Admin dashboard and Manage Users, by Irta."""
from datetime import date

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, is_admin, render
from models import (BinReport, GreenEvent, PickupRequest, RecycleLog,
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
    return render(request, "admin_dashboard.html", user, db, stats=stats)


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