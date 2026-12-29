"""
Rewards, coupons and leaderboard (SRS 4.8 - 4.11), by Charisma.

Student pages:  /rewards (REWARD), /rewards/{id}/redeem (confirm + GENERATE COUPON CODE),
                /coupons/{id} (show a coupon), /leaderboard (VIEW LEADER BOARD)
Admin pages:    /admin/rewards (MANAGE REWARDS), /admin/coupons (CONFIRM COUPONS)
"""
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, is_admin, render
from models import RecycleLog, Redemption, Reward, User, UserRole

router = APIRouter()

COUPON_DAYS = 7                                  # a coupon is valid for 7 days (FR-9.7)
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I, so codes are easy to read out
MAX_TITLE, MAX_CAFE = 120, 100                   # same sizes as the rewards table


def to_login():
    return RedirectResponse(url="/login", status_code=303)


def to_dashboard():
    return RedirectResponse(url="/dashboard", status_code=303)


def expires_at(r: Redemption) -> datetime:
    """There is no expiry column: a coupon expires 7 days after it was redeemed."""
    return r.redeemed_at + timedelta(days=COUPON_DAYS)


def expire_old_coupons(db: Session):
    """Mark every 'issued' coupon older than 7 days as 'expired' (FR-10.7, the TIME actor)."""
    cutoff = datetime.now() - timedelta(days=COUPON_DAYS)
    changed = (db.query(Redemption)
               .filter(Redemption.status == "issued", Redemption.redeemed_at < cutoff)
               .update({"status": "expired"}, synchronize_session=False))
    if changed:
        db.commit()


def generate_coupon_code(db: Session) -> str:
    """GENERATE COUPON CODE: make a random code like UGC-7KQ2M and
    try again until no other coupon has it (FR-9.6)."""
    while True:
        code = "UGC-" + "".join(secrets.choice(CODE_LETTERS) for _ in range(5))
        if not db.query(Redemption).filter(Redemption.coupon_code == code).first():
            return code


# =====================================================================
# REWARD (Redeem Reward) - students
# =====================================================================

@router.get("/rewards")
def rewards_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if is_admin(user):                       # admins manage rewards instead
        return RedirectResponse(url="/admin/rewards", status_code=303)
    expire_old_coupons(db)
    rewards = (db.query(Reward).filter(Reward.is_active == True)   # FR-8.7, FR-9.1
               .order_by(Reward.points_cost).all())
    coupons = (db.query(Redemption)
               .filter(Redemption.user_id == user.id, Redemption.status == "issued")
               .order_by(Redemption.redeemed_at.desc()).all())
    return render(request, "rewards.html", user, db, rewards=rewards, coupons=coupons,
                  expires_at=expires_at, msg=request.query_params.get("msg"))


@router.get("/rewards/{reward_id}/redeem")
def redeem_confirm(reward_id: int, request: Request, db: Session = Depends(get_db)):
    """Step 1: show the cost and the Green Points left after, and ask to confirm (FR-9.3)."""
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if is_admin(user):
        return to_dashboard()
    reward = db.query(Reward).filter(Reward.id == reward_id, Reward.is_active == True).first()
    if not reward:
        return RedirectResponse(url="/rewards?msg=gone", status_code=303)
    return render(request, "redeem_confirm.html", user, db, reward=reward)


@router.post("/rewards/{reward_id}/redeem")
def redeem_submit(reward_id: int, request: Request, db: Session = Depends(get_db)):
    """Step 2: check stock and Green Points, then make the coupon (FR-9.4 - FR-9.7)."""
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if is_admin(user):
        return to_dashboard()

    # Lock the reward and the student rows so two clicks can't spend the same points twice
    reward = db.query(Reward).filter(Reward.id == reward_id).with_for_update().first()
    student = db.query(User).filter(User.id == user.id).with_for_update().first()

    if not reward or not reward.is_active:
        db.rollback()
        return RedirectResponse(url="/rewards?msg=gone", status_code=303)
    if reward.stock <= 0:                                     # FR-9.4
        db.rollback()
        return RedirectResponse(url="/rewards?msg=stock", status_code=303)
    if student.green_points < reward.points_cost:             # FR-9.5
        db.rollback()
        return RedirectResponse(url="/rewards?msg=points", status_code=303)

    redemption = Redemption(
        user_id=student.id,
        reward_id=reward.id,
        coupon_code=generate_coupon_code(db),                 # «include» GENERATE COUPON CODE
        points_spent=reward.points_cost,
        status="issued",
        redeemed_at=datetime.now(),
    )
    student.green_points -= reward.points_cost
    reward.stock -= 1
    db.add(redemption)
    db.commit()                                               # all in one transaction (FR-9.7)
    return RedirectResponse(url=f"/coupons/{redemption.id}?new=1", status_code=303)


@router.get("/coupons/{redemption_id}")
def coupon_page(redemption_id: int, request: Request, db: Session = Depends(get_db)):
    """Show one coupon big enough to show at the café (FR-9.8). Students only see their own."""
    user = get_current_user(request, db)
    if not user:
        return to_login()
    expire_old_coupons(db)
    r = db.query(Redemption).filter(Redemption.id == redemption_id).first()
    if not r or (r.user_id != user.id and not is_admin(user)):
        return RedirectResponse(url="/rewards", status_code=303)
    return render(request, "coupon.html", user, db, r=r, expires=expires_at(r),
                  new=request.query_params.get("new"))


# =====================================================================
# MANAGE REWARDS - admin
# =====================================================================

def check_reward_form(title, cafe_name, points_cost, stock):
    """Return an error message, or None if the details are fine (FR-8.5)."""
    if not title or not cafe_name:
        return "Title and café name can't be empty."
    if len(title) > MAX_TITLE or len(cafe_name) > MAX_CAFE:
        return f"Title must be {MAX_TITLE} characters or less, café name {MAX_CAFE} or less."
    if points_cost is None or points_cost <= 0:
        return "Points cost must be more than 0."
    if stock is None or stock < 0:
        return "Stock can't be below 0."
    return None


def to_int(value: str):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def manage_page(request, user, db, error=None, form=None, status_code=200):
    rewards = db.query(Reward).order_by(Reward.is_active.desc(), Reward.points_cost).all()
    issued = dict(db.query(Redemption.reward_id, func.count(Redemption.id))
                  .group_by(Redemption.reward_id).all())
    return render(request, "admin_rewards.html", user, db, status_code=status_code,
                  rewards=rewards, issued=issued, error=error, form=form or {},
                  done=request.query_params.get("done"))


@router.get("/admin/rewards")
def rewards_admin(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):                     # FR-8.1
        return to_dashboard()
    return manage_page(request, user, db)


@router.post("/admin/rewards")
def reward_add(
    request: Request,
    title: str = Form(""),
    cafe_name: str = Form(""),
    points_cost: str = Form(""),
    stock: str = Form(""),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    title, cafe_name = title.strip(), cafe_name.strip()
    cost, qty = to_int(points_cost), to_int(stock)
    form = {"title": title, "cafe_name": cafe_name, "points_cost": points_cost, "stock": stock}
    error = check_reward_form(title, cafe_name, cost, qty)
    if error:
        return manage_page(request, user, db, error=error, form=form, status_code=400)
    db.add(Reward(title=title, cafe_name=cafe_name, points_cost=cost, stock=qty, is_active=True))
    db.commit()
    return RedirectResponse(url="/admin/rewards?done=added", status_code=303)   # FR-8.3


@router.get("/admin/rewards/{reward_id}/edit")
def reward_edit_form(reward_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    reward = db.query(Reward).filter(Reward.id == reward_id).first()
    if not reward:
        return RedirectResponse(url="/admin/rewards", status_code=303)
    form = {"title": reward.title, "cafe_name": reward.cafe_name,
            "points_cost": reward.points_cost, "stock": reward.stock}
    return render(request, "admin_reward_edit.html", user, db, reward=reward, form=form)


@router.post("/admin/rewards/{reward_id}/edit")
def reward_edit_save(
    reward_id: int,
    request: Request,
    title: str = Form(""),
    cafe_name: str = Form(""),
    points_cost: str = Form(""),
    stock: str = Form(""),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    reward = db.query(Reward).filter(Reward.id == reward_id).first()
    if not reward:
        return RedirectResponse(url="/admin/rewards", status_code=303)
    title, cafe_name = title.strip(), cafe_name.strip()
    cost, qty = to_int(points_cost), to_int(stock)
    form = {"title": title, "cafe_name": cafe_name, "points_cost": points_cost, "stock": stock}
    error = check_reward_form(title, cafe_name, cost, qty)
    if error:
        return render(request, "admin_reward_edit.html", user, db, status_code=400,
                      reward=reward, form=form, error=error)
    reward.title, reward.cafe_name, reward.points_cost, reward.stock = title, cafe_name, cost, qty
    db.commit()
    return RedirectResponse(url="/admin/rewards?done=saved", status_code=303)   # FR-8.4


@router.post("/admin/rewards/{reward_id}/toggle")
def reward_toggle(reward_id: int, request: Request, db: Session = Depends(get_db)):
    """Deactivate an active reward, or activate it again (FR-8.6)."""
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    reward = db.query(Reward).filter(Reward.id == reward_id).first()
    if reward:
        reward.is_active = not reward.is_active
        db.commit()
        done = "on" if reward.is_active else "off"
    else:
        done = ""
    return RedirectResponse(url=f"/admin/rewards?done={done}", status_code=303)


# =====================================================================
# CONFIRM COUPONS - admin
# =====================================================================

@router.get("/admin/coupons")
def coupons_admin(request: Request, code: str = "", db: Session = Depends(get_db)):
    """The admin types the code the student shows; we look it up (FR-10.2 - FR-10.5)."""
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):                     # FR-10.1
        return to_dashboard()
    expire_old_coupons(db)
    code = code.strip().upper()
    found, problem = None, None
    if code:
        found = db.query(Redemption).filter(func.upper(Redemption.coupon_code) == code).first()
        if not found:
            problem = "invalid"                            # FR-10.3
        elif found.status != "issued":
            problem = found.status                         # "used" or "expired" (FR-10.4)
    recent = (db.query(Redemption).filter(Redemption.status == "used")
              .order_by(Redemption.used_at.desc()).limit(10).all())
    return render(request, "admin_coupons.html", user, db, code=code, found=found,
                  problem=problem, recent=recent, expires_at=expires_at,
                  done=request.query_params.get("done"))


@router.post("/admin/coupons/{redemption_id}/confirm")
def coupon_confirm(redemption_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if not is_admin(user):
        return to_dashboard()
    expire_old_coupons(db)
    # Lock the row so the same coupon can't be confirmed twice at the same moment
    r = db.query(Redemption).filter(Redemption.id == redemption_id).with_for_update().first()
    if not r or r.status != "issued":
        db.rollback()
        code = r.coupon_code if r else ""
        return RedirectResponse(url=f"/admin/coupons?code={code}", status_code=303)
    r.status = "used"                                      # FR-10.6
    r.used_at = datetime.now()
    r.confirmed_by = user.id
    db.commit()
    return RedirectResponse(url=f"/admin/coupons?done={r.coupon_code}", status_code=303)


# =====================================================================
# VIEW LEADER BOARD - everyone
# =====================================================================

def leaderboard_rows(db: Session):
    """Students ranked by the Green Points they EARNED from verified entries
    (spending points on rewards doesn't drop you down) (FR-11.1, FR-11.2).
    Same points = same rank: 1, 1, 3 ... (FR-11.6)"""
    earned = func.sum(RecycleLog.points_awarded).label("earned")
    rows = (db.query(User, earned)
            .join(RecycleLog, RecycleLog.user_id == User.id)
            .filter(RecycleLog.status == "verified", User.role == UserRole.student)
            .group_by(User.id)
            .having(earned > 0)
            .order_by(earned.desc(), User.full_name)
            .all())
    ranking, last_points, rank = [], None, 0
    for i, (student, points) in enumerate(rows, start=1):
        if points != last_points:
            rank, last_points = i, points
        ranking.append({"rank": rank, "user": student, "points": int(points)})
    return ranking


def department_rows(db: Session):
    """Departments ranked by the Green Points their students earned from
    verified entries. Same points = same rank."""
    earned = func.sum(RecycleLog.points_awarded).label("earned")
    students = func.count(func.distinct(User.id)).label("students")
    rows = (db.query(User.department, earned, students)
            .join(RecycleLog, RecycleLog.user_id == User.id)
            .filter(RecycleLog.status == "verified", User.role == UserRole.student,
                    User.department.isnot(None))
            .group_by(User.department)
            .having(earned > 0)
            .order_by(earned.desc(), User.department)
            .all())
    ranking, last_points, rank = [], None, 0
    for i, (dept, points, count) in enumerate(rows, start=1):
        if points != last_points:
            rank, last_points = i, points
        ranking.append({"rank": rank, "name": dept, "points": int(points), "students": count})
    return ranking


@router.get("/leaderboard")
def leaderboard(request: Request, tab: str = "students", db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return to_login()
    if tab == "departments":
        depts = department_rows(db)
        return render(request, "leaderboard.html", user, db, tab="departments",
                      depts=depts, podium=depts[:3])
    ranking = leaderboard_rows(db)
    me = next((r for r in ranking if r["user"].id == user.id), None)   # FR-11.3
    return render(request, "leaderboard.html", user, db, tab="students",
                  ranking=ranking, podium=ranking[:3], me=me)


# =====================================================================
# Extra numbers for the dashboard and welcome page (Figma design)
# =====================================================================

ITEM_ICONS = {"plastic_bottle": "🧴", "can": "🥫", "paper": "📄", "glass": "🍾"}
ITEM_NAMES = {"plastic_bottle": ("plastic bottle", "plastic bottles"), "can": ("can", "cans"),
              "paper": ("paper", "paper"), "glass": ("glass", "glass")}   # (one, many)


def dashboard_data(user: User, db: Session) -> dict:
    """Rank, next reward, stats and recent activity for the student dashboard."""
    from models import GreenEvent        # imported here so Fizza's models stay untouched
    expire_old_coupons(db)
    today = datetime.now().date()
    event = (db.query(GreenEvent)
             .filter(GreenEvent.start_date <= today, GreenEvent.end_date >= today)
             .order_by(GreenEvent.end_date).first())
    if not event:                                     # show the next one coming up
        event = (db.query(GreenEvent).filter(GreenEvent.start_date > today)
                 .order_by(GreenEvent.start_date).first())
    data = {"event": event, "event_live": bool(event and event.start_date <= today)}
    if is_admin(user):
        return data
    me = next((r for r in leaderboard_rows(db) if r["user"].id == user.id), None)
    next_reward = (db.query(Reward)
                   .filter(Reward.is_active == True, Reward.stock > 0,
                           Reward.points_cost > user.green_points)
                   .order_by(Reward.points_cost).first())
    items = (db.query(func.coalesce(func.sum(RecycleLog.quantity), 0))
             .filter(RecycleLog.user_id == user.id, RecycleLog.status == "verified").scalar())
    coupons = (db.query(Redemption)
               .filter(Redemption.user_id == user.id, Redemption.status == "issued").count())
    recent = (db.query(RecycleLog).filter(RecycleLog.user_id == user.id)
              .order_by(RecycleLog.logged_at.desc()).limit(5).all())
    data.update(rank=me["rank"] if me else None, next_reward=next_reward,
                progress=min(100, round(100 * user.green_points / next_reward.points_cost)) if next_reward else 100,
                items_recycled=int(items or 0), earned=me["points"] if me else 0,
                coupons_ready=coupons, recent=recent, icons=ITEM_ICONS, names=ITEM_NAMES)
    return data


def welcome_data(db: Session) -> dict:
    """Real rewards and the top recyclers for the public welcome page."""
    rewards = (db.query(Reward).filter(Reward.is_active == True)
               .order_by(Reward.points_cost).limit(6).all())
    return {"rewards": rewards, "top": leaderboard_rows(db)[:8]}
