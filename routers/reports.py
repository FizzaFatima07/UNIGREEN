"""Waste report (GENERATE WASTE REPORT use case): how much the campus recycled,
by item type, month, bin and department. Admins only. Also used for the charts
on the admin dashboard."""
import csv
import io
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session, joinedload

from database import get_db
from deps import get_current_user, is_admin, render
from models import PickupRequest, RecycleLog
from routers.recycling import ITEM_LABELS

router = APIRouter()

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def last_months(n=6, today=None):
    """The last n months as (year, month) pairs, oldest first."""
    today = today or date.today()
    y, m, out = today.year, today.month, []
    for _ in range(n):
        out.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out[::-1]


def recycling_summary(db: Session, months=6):
    """Totals of VERIFIED entries only, so the report matches the Green Points."""
    logs = (db.query(RecycleLog)
            .options(joinedload(RecycleLog.user), joinedload(RecycleLog.bin))
            .filter(RecycleLog.status == "verified").all())

    by_type = {key: 0 for key in ITEM_LABELS}
    by_month = defaultdict(int)
    by_bin = defaultdict(lambda: {"items": 0, "location": ""})
    by_dept = defaultdict(int)
    for log in logs:
        by_type[log.item_type] += log.quantity
        by_month[(log.logged_at.year, log.logged_at.month)] += log.quantity
        b = by_bin[log.bin.bin_code]
        b["items"] += log.quantity
        b["location"] = log.bin.location
        by_dept[log.user.department or "Not set"] += log.quantity

    month_rows = [{"label": f"{MONTHS[m - 1]} {y}", "items": by_month.get((y, m), 0)}
                  for y, m in last_months(months)]
    pickups_done = db.query(PickupRequest).filter(PickupRequest.status == "completed").count()

    return {
        "total_items": sum(by_type.values()),
        "total_points": sum(log.points_awarded for log in logs),
        "entries": len(logs),
        "pickups_done": pickups_done,
        "by_type": [{"label": ITEM_LABELS[k], "items": v} for k, v in
                    sorted(by_type.items(), key=lambda kv: -kv[1])],
        "by_month": month_rows,
        "by_bin": [{"label": code, "location": v["location"], "items": v["items"]} for code, v in
                   sorted(by_bin.items(), key=lambda kv: -kv[1]["items"])],
        "by_dept": [{"label": d, "items": n} for d, n in
                    sorted(by_dept.items(), key=lambda kv: -kv[1])],
    }


def admin_only(request, db):
    user = get_current_user(request, db)
    if not user:
        return None, RedirectResponse(url="/login", status_code=303)
    if not is_admin(user):
        return None, RedirectResponse(url="/dashboard", status_code=303)
    return user, None


@router.get("/admin/waste-report")
def waste_report(request: Request, db: Session = Depends(get_db)):
    user, redirect = admin_only(request, db)
    if redirect:
        return redirect
    return render(request, "admin_waste_report.html", user, db,
                  report=recycling_summary(db), today=date.today())


@router.get("/admin/waste-report.csv")
def waste_report_csv(request: Request, db: Session = Depends(get_db)):
    """The same report as a CSV file that opens in Excel."""
    user, redirect = admin_only(request, db)
    if redirect:
        return redirect
    r = recycling_summary(db, months=12)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["UniGreen waste report", date.today().isoformat()])
    w.writerow(["Items recycled (verified)", r["total_items"]])
    w.writerow(["Green Points given", r["total_points"]])
    w.writerow(["Pickups completed", r["pickups_done"]])
    for title, rows in (("Item type", r["by_type"]), ("Month", r["by_month"]),
                        ("Department", r["by_dept"])):
        w.writerow([])
        w.writerow([title, "Items"])
        for row in rows:
            w.writerow([row["label"], row["items"]])
    w.writerow([])
    w.writerow(["Bin", "Location", "Items"])
    for row in r["by_bin"]:
        w.writerow([row["label"], row["location"], row["items"]])
    name = f"unigreen-waste-report-{date.today().isoformat()}.csv"
    return StreamingResponse(iter([out.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})
