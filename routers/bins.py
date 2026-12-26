"""
Bins and bin reports (SRS 4.5), by Fizza.

Student page:  /report-bin (Report Full Bin)
Admin pages:   /admin/bins (Manage Bins), /admin/reports (Resolve Bin Report)
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, is_admin, render
from models import BIN_STATUSES, BIN_TYPES, ISSUE_TYPES, Bin, BinReport, PickupRequest

router = APIRouter()

MAX_DESCRIPTION = 255          # FR-BIN-02
DEFAULT_PARTNER = "GreenCycle Lahore"


def to_login():
    return RedirectResponse(url="/login", status_code=303)


def to_dashboard():
    return RedirectResponse(url="/dashboard", status_code=303)


# ---------- Report Full Bin (student) ----------

def report_page(request, user, db, error=None, form=None, status_code=200):
    bins = db.query(Bin).order_by(Bin.bin_code).all()
    return render(request, "report_bin.html", user, db, status_code=status_code,
                  bins=bins, issues=ISSUE_TYPES, error=error, form=form or {},
                  done=request.query_params.get("done"))


@router.get("/report-bin")
def report_form(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    return report_page(request, user, db)


@router.post("/report-bin")
def report_submit(
    request: Request,
    bin_id: int = Form(...),
    issue: str = Form(...),
    description: str = Form(""),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    description = description.strip()
    form = {"bin_id": bin_id, "issue": issue, "description": description}

    bin_ = db.query(Bin).filter(Bin.id == bin_id).first()
    if not bin_:
        return report_page(request, user, db, "Please choose a bin.", form, 400)
    if issue not in ISSUE_TYPES:
        return report_page(request, user, db, "Please choose what is wrong with the bin.", form, 400)
    if len(description) > MAX_DESCRIPTION:
        return report_page(request, user, db, f"Description must be {MAX_DESCRIPTION} characters or fewer.", form, 400)

    # Only one open report per bin (FR-BIN-03)
    already = db.query(BinReport).filter(BinReport.bin_id == bin_.id, BinReport.status == "open").first()
    if already:
        return RedirectResponse(url="/report-bin?done=already", status_code=303)

    db.add(BinReport(user_id=user.id, bin_id=bin_.id, issue=issue,
                     description=description or None, status="open"))
    db.commit()
    # Admins see it straight away: the count next to "Bin Reports" in their menu goes up
    return RedirectResponse(url="/report-bin?done=1", status_code=303)


# ---------- Manage Bins (admin) ----------

def bins_page(request, user, db, error=None, form=None, status_code=200):
    bins = db.query(Bin).order_by(Bin.bin_code).all()
    return render(request, "admin_bins.html", user, db, status_code=status_code,
                  bins=bins, types=BIN_TYPES, statuses=BIN_STATUSES,
                  error=error, form=form or {}, done=request.query_params.get("done"))


@router.get("/admin/bins")
def bins_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    return bins_page(request, user, db)


@router.post("/admin/bins")
def bin_add(
    request: Request,
    bin_code: str = Form(...),
    location: str = Form(...),
    bin_type: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    bin_code, location = bin_code.strip().upper(), location.strip()
    form = {"bin_code": bin_code, "location": location, "bin_type": bin_type}

    if not bin_code or len(bin_code) > 20:
        return bins_page(request, user, db, "Bin code is required (up to 20 characters).", form, 400)
    if not location or len(location) > 150:
        return bins_page(request, user, db, "Location is required (up to 150 characters).", form, 400)
    if bin_type not in BIN_TYPES:
        return bins_page(request, user, db, "Please choose a bin type.", form, 400)
    if db.query(Bin).filter(Bin.bin_code == bin_code).first():
        return bins_page(request, user, db, f"A bin with code {bin_code} already exists.", form, 400)

    db.add(Bin(bin_code=bin_code, location=location, bin_type=bin_type, status="active"))
    db.commit()
    return RedirectResponse(url="/admin/bins?done=added", status_code=303)


@router.post("/admin/bins/{bin_id}/status")
def bin_status(bin_id: int, request: Request, status: str = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    bin_ = db.query(Bin).filter(Bin.id == bin_id).first()
    if bin_ and status in BIN_STATUSES:
        bin_.status = status
        db.commit()
    return RedirectResponse(url="/admin/bins?done=status", status_code=303)


# ---------- Resolve Bin Report (admin) ----------

@router.get("/admin/reports")
def reports_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    open_reports = (db.query(BinReport).filter(BinReport.status == "open")
                    .order_by(BinReport.reported_at).all())             # oldest first (FR-BIN-05)
    resolved = (db.query(BinReport).filter(BinReport.status == "resolved")
                .order_by(BinReport.resolved_at.desc()).limit(10).all())
    return render(request, "admin_reports.html", user, db, open_reports=open_reports,
                  resolved=resolved, partner=DEFAULT_PARTNER, done=request.query_params.get("done"))


@router.post("/admin/reports/{report_id}/{action}")
def report_action(report_id: int, action: str, request: Request,
                  partner_name: str = Form(DEFAULT_PARTNER), db: Session = Depends(get_db)):
    admin = get_current_user(request, db)
    if not admin:
        return to_login()
    if not is_admin(admin) or action not in ("pickup", "maintenance", "resolve"):
        return to_dashboard()

    report = db.query(BinReport).filter(BinReport.id == report_id).first()
    if not report or report.status != "open":
        return RedirectResponse(url="/admin/reports?done=already", status_code=303)
    bin_ = report.bin

    if action == "pickup":                       # full bin -> ask recycling partner (FR-BIN-07)
        db.add(PickupRequest(bin_id=bin_.id, requested_by=admin.id,
                             partner_name=partner_name.strip()[:100] or DEFAULT_PARTNER,
                             status="requested"))
        bin_.status = "full"
    elif action == "maintenance":                # damaged bin -> out of use until repaired
        bin_.status = "maintenance"
    else:                                        # resolve (FR-BIN-06, FR-BIN-08)
        report.status = "resolved"
        report.resolved_by = admin.id
        report.resolved_at = datetime.now()
        bin_.status = "active"
    db.commit()
    return RedirectResponse(url=f"/admin/reports?done={action}", status_code=303)
