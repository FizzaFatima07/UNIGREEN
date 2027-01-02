"""
Database models: one Python class per MySQL table.
The column names and allowed values match unigreen_mysql.sql exactly.
"""
import enum

from sqlalchemy import text
from sqlalchemy import (
    Boolean, Column, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class UserRole(str, enum.Enum):
    student = "student"
    admin = "admin"


# Allowed values for the ENUM columns (same as in the SQL file)
BIN_TYPES = ("plastic", "paper", "metal", "mixed")
BIN_STATUSES = ("active", "full", "maintenance")
ITEM_TYPES = ("plastic_bottle", "can", "paper", "glass")
ENTRY_STATUSES = ("pending", "verified", "rejected")
ISSUE_TYPES = ("full", "damaged", "misplaced", "other")
REPORT_STATUSES = ("open", "resolved")
PICKUP_STATUSES = ("requested", "scheduled", "completed")
COUPON_STATUSES = ("issued", "used", "expired")

# UET Lahore departments a student can pick at signup
DEPARTMENTS = (
    "Architecture",
    "Chemical Engineering",
    "Civil Engineering",
    "Computer Engineering",
    "Computer Science",
    "Electrical Engineering",
    "Mechanical Engineering",
    "Mechatronics Engineering",
)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.student, nullable=False)
    department = Column(String(60), nullable=True)   # empty for admins
    green_points = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # foreign_keys is needed because recycle_logs has two links to users
    entries = relationship("RecycleLog", foreign_keys="RecycleLog.user_id", back_populates="user")
    redemptions = relationship("Redemption", foreign_keys="Redemption.user_id", back_populates="user")


class Bin(Base):
    __tablename__ = "bins"

    id = Column(Integer, primary_key=True)
    bin_code = Column(String(20), unique=True, nullable=False)
    location = Column(String(150), nullable=False)
    bin_type = Column(Enum(*BIN_TYPES), nullable=False)
    status = Column(Enum(*BIN_STATUSES), nullable=False, default="active")
    created_at = Column(DateTime, server_default=func.now())


class GreenEvent(Base):
    __tablename__ = "green_events"

    id = Column(Integer, primary_key=True)
    title = Column(String(120), nullable=False)
    description = Column(Text)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    bonus_multiplier = Column(Numeric(3, 1), nullable=False, default=2.0)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)


class RecycleLog(Base):
    """One recycling entry. Starts as 'pending' until an admin verifies it."""
    __tablename__ = "recycle_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bin_id = Column(Integer, ForeignKey("bins.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("green_events.id"), nullable=True)
    item_type = Column(Enum(*ITEM_TYPES), nullable=False)
    quantity = Column(Integer, nullable=False)
    points_awarded = Column(Integer, nullable=False, default=0)
    photo_proof = Column(String(255), nullable=True)
    status = Column(Enum(*ENTRY_STATUSES), nullable=False, default="pending")
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    logged_at = Column(DateTime, nullable=False, server_default=func.now())

    user = relationship("User", foreign_keys=[user_id], back_populates="entries")
    bin = relationship("Bin")
    event = relationship("GreenEvent")


class Reward(Base):
    __tablename__ = "rewards"

    id = Column(Integer, primary_key=True)
    title = Column(String(120), nullable=False)
    cafe_name = Column(String(100), nullable=False)
    points_cost = Column(Integer, nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("1"))


class Redemption(Base):
    __tablename__ = "redemptions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reward_id = Column(Integer, ForeignKey("rewards.id"), nullable=False)
    coupon_code = Column(String(20), unique=True, nullable=False)
    points_spent = Column(Integer, nullable=False)
    status = Column(Enum(*COUPON_STATUSES), nullable=False, default="issued")
    confirmed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    redeemed_at = Column(DateTime, nullable=False, server_default=func.now())
    used_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id], back_populates="redemptions")
    reward = relationship("Reward")


class BinReport(Base):
    __tablename__ = "bin_reports"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bin_id = Column(Integer, ForeignKey("bins.id"), nullable=False)
    issue = Column(Enum(*ISSUE_TYPES), nullable=False)
    description = Column(String(255))
    status = Column(Enum(*REPORT_STATUSES), nullable=False, default="open")
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reported_at = Column(DateTime, nullable=False, server_default=func.now())
    resolved_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id])
    bin = relationship("Bin")


class PickupRequest(Base):
    __tablename__ = "pickup_requests"

    id = Column(Integer, primary_key=True)
    bin_id = Column(Integer, ForeignKey("bins.id"), nullable=False)
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    partner_name = Column(String(100), nullable=False)
    status = Column(Enum(*PICKUP_STATUSES), nullable=False, default="requested")
    pickup_date = Column(Date, nullable=True)
    requested_at = Column(DateTime, nullable=False, server_default=func.now())

    bin = relationship("Bin")
