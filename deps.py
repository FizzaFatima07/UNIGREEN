"""
Things every page file needs: the templates folder, the login cookie name,
and helpers that find the logged-in user and show a page.
"""
from fastapi import Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from auth import decode_access_token
from models import User, UserRole, RecycleLog, BinReport

templates = Jinja2Templates(directory="templates")

COOKIE_NAME = "unigreen_session"


def get_current_user(request: Request, db: Session) -> User | None:
    """Look at the session cookie and return the logged-in user, or None."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    return db.query(User).filter(User.id == int(payload["sub"])).first()


def is_admin(user: User | None) -> bool:
    return user is not None and user.role == UserRole.admin


def render(request: Request, name: str, user: User, db: Session, status_code: int = 200, **context):
    """Show a page that uses layout.html. For admins it also counts
    pending entries and open bin reports, shown next to the menu links."""
    if is_admin(user):
        context["pending_count"] = db.query(RecycleLog).filter(RecycleLog.status == "pending").count()
        context["open_reports_count"] = db.query(BinReport).filter(BinReport.status == "open").count()
    context["user"] = user
    return templates.TemplateResponse(request, name, context, status_code=status_code)
