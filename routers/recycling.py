"""
Recycling and Green Points (SRS 4.2 - 4.4), by Fizza.

Student pages:  /log (Log Bottles), /history (Points History), /guide (Recycling Guide)
Admin pages:    /admin/entries (Verify Recycling Entry)
"""
import os
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, is_admin, render
from models import Bin, GreenEvent, RecycleLog, Redemption, User

router = APIRouter()

# Green Points for one item of each type (SRS 4.2)
POINTS_PER_ITEM = {"plastic_bottle": 10, "can": 10, "glass": 15, "paper": 5}
ITEM_LABELS = {"plastic_bottle": "Plastic bottle", "can": "Can", "glass": "Glass", "paper": "Paper"}

MAX_QUANTITY = 50                      # FR-REC-03
MAX_PHOTO_BYTES = 5 * 1024 * 1024      # FR-REC-04: 5 MB
PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png"}
UPLOAD_DIR = os.path.join("static", "uploads")

def to_login():
    return RedirectResponse(url="/login", status_code=303)


# ---------- Log Bottles (Recycle Waste at Bin) ----------

def log_page(request, user, db, error=None, form=None, status_code=200):
    bins = db.query(Bin).filter(Bin.status == "active").order_by(Bin.bin_code).all()   # FR-REC-02
    return render(request, "log.html", user, db, status_code=status_code,
                  bins=bins, items=ITEM_LABELS, points=POINTS_PER_ITEM,
                  error=error, form=form or {}, done=request.query_params.get("done"))


@router.get("/log")
def log_form(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    return log_page(request, user, db)


@router.post("/log")
async def log_submit(
    request: Request,
    bin_id: int = Form(...),
    item_type: str = Form(...),
    quantity: int = Form(...),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return to_login()

    form = {"bin_id": bin_id, "item_type": item_type, "quantity": quantity}

    def fail(message):
        return log_page(request, user, db, error=message, form=form, status_code=400)

    bin_ = db.query(Bin).filter(Bin.id == bin_id).first()
    if not bin_ or bin_.status != "active":
        return fail("Please choose a bin that is in use.")
    if item_type not in POINTS_PER_ITEM:
        return fail("Please choose an item type.")
    if not 1 <= quantity <= MAX_QUANTITY:
        return fail(f"Quantity must be a whole number from 1 to {MAX_QUANTITY}.")

    # Optional photo proof (FR-REC-04)
    photo_path = None
    if photo is not None and photo.filename:
        if photo.content_type not in PHOTO_TYPES:
            return fail("The photo must be a JPG or PNG image.")
        data = await photo.read()
        if len(data) > MAX_PHOTO_BYTES:
            return fail("The photo must be 5 MB or smaller.")
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        filename = uuid.uuid4().hex + PHOTO_TYPES[photo.content_type]
        with open(os.path.join(UPLOAD_DIR, filename), "wb") as f:
            f.write(data)
        photo_path = f"uploads/{filename}"

    # Save as pending with 0 points; points come after admin verification (FR-REC-05)
    db.add(RecycleLog(user_id=user.id, bin_id=bin_.id, item_type=item_type,
                      quantity=quantity, photo_proof=photo_path, status="pending", points_awarded=0))
    db.commit()
    # 303 redirect so refreshing the page does not submit the form again (COM-05)
    return RedirectResponse(url="/log?done=1", status_code=303)


# ---------- Points History ----------

@router.get("/history")
def history(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    # Only this student's own records, newest first (FR-HIS-03, FR-HIS-06)
    entries = (db.query(RecycleLog).filter(RecycleLog.user_id == user.id)
               .order_by(RecycleLog.logged_at.desc()).all())
    redemptions = (db.query(Redemption).filter(Redemption.user_id == user.id)
                   .order_by(Redemption.redeemed_at.desc()).all())
    return render(request, "history.html", user, db,
                  entries=entries, redemptions=redemptions, items=ITEM_LABELS)


# ---------- Recycling Guide ----------

GUIDE = {
    "plastic": {
        "name": "Plastic bottles", "bin": "Plastic",
        "tips": ["Empty the bottle before you throw it.",
                 "Crush it to save space in the bin.",
                 "Keep the cap on so it is recycled too.",
                 "Wrappers and plastic bags do not go in this bin."],
    },
    "paper": {
        "name": "Paper", "bin": "Paper",
        "tips": ["Keep paper dry; wet paper cannot be recycled.",
                 "Flatten boxes and folders.",
                 "Remove plastic covers and spiral bindings.",
                 "Tissues and food-stained paper go in general waste."],
    },
    "metal": {
        "name": "Cans", "bin": "Metal",
        "tips": ["Rinse cans to remove leftover drink.",
                 "Crush cans if you can.",
                 "Foil trays can go in too if they are clean."],
    },
    "glass": {
        "name": "Glass", "bin": "Mixed",
        "tips": ["Put glass in a mixed bin; there is no separate glass bin.",
                 "Rinse bottles and jars first.",
                 "Never put broken glass loose in a bin; tell a staff member.",
                 "Mirrors and window glass are not recyclable here."],
    },
}


@router.get("/guide")
def guide(request: Request, c: str | None = None, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    selected = c if c in GUIDE else None
    return render(request, "guide.html", user, db, guide=GUIDE, selected=selected)


# ---------- Admin: Verify Recycling Entry ----------

def points_for(entry: RecycleLog, db: Session) -> tuple[int, GreenEvent | None]:
    """Points = quantity x points per item, x bonus if a green event
    was running on the day of the entry (FR-REC-06, FR-REC-07)."""
    points = entry.quantity * POINTS_PER_ITEM[entry.item_type]
    day = entry.logged_at.date()
    event = (db.query(GreenEvent)
             .filter(GreenEvent.start_date <= day, GreenEvent.end_date >= day)
             .order_by(GreenEvent.bonus_multiplier.desc()).first())
    if event:
        points = round(points * float(event.bonus_multiplier))
    return points, event


@router.get("/admin/entries")
def entries_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):                       # FR-ACC-10
        return RedirectResponse(url="/dashboard", status_code=303)
    pending = (db.query(RecycleLog).filter(RecycleLog.status == "pending")
               .order_by(RecycleLog.logged_at).all())
    rows = [(e, points_for(e, db)) for e in pending]
    recent = (db.query(RecycleLog).filter(RecycleLog.status != "pending")
              .order_by(RecycleLog.id.desc()).limit(10).all())
    return render(request, "admin_entries.html", user, db, rows=rows, recent=recent,
                  items=ITEM_LABELS, done=request.query_params.get("done"))


@router.post("/admin/entries/{entry_id}/{action}")
def entry_decide(entry_id: int, action: str, request: Request, db: Session = Depends(get_db)):
    admin = get_current_user(request, db)
    if not admin:
        return to_login()
    if not is_admin(admin) or action not in ("verify", "reject"):
        return RedirectResponse(url="/dashboard", status_code=303)

    # Lock the row so two admins cannot decide the same entry at once
    entry = db.query(RecycleLog).filter(RecycleLog.id == entry_id).with_for_update().first()
    if not entry or entry.status != "pending":   # FR-REC-10: decide only once
        return RedirectResponse(url="/admin/entries?done=already", status_code=303)

    entry.verified_by = admin.id
    if action == "verify":
        points, event = points_for(entry, db)
        entry.status = "verified"
        entry.points_awarded = points
        entry.event_id = event.id if event else None
        student = db.query(User).filter(User.id == entry.user_id).with_for_update().first()
        student.green_points += points
    else:
        entry.status = "rejected"                # FR-REC-09
        entry.points_awarded = 0
    db.commit()                                  # one transaction (FR-REC-08)
    return RedirectResponse(url=f"/admin/entries?done={action}", status_code=303)
