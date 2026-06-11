"""
VivaProPadel — database models.

Two tables:
  - Court    : the physical courts (seeded on first run)
  - Booking  : a confirmed reservation tied to a court + time + payment ref
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Court(db.Model):
    __tablename__ = "courts"

    id = db.Column(db.String(8), primary_key=True)       # e.g. "c3"
    name = db.Column(db.String(40), nullable=False)       # "Court 3"
    surface = db.Column(db.String(40), nullable=False)    # "Outdoor · Center"
    color = db.Column(db.String(16), nullable=False)      # hex used in the UI
    is_premium = db.Column(db.Boolean, default=False)

    bookings = db.relationship("Booking", backref="court", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "surface": self.surface,
            "color": self.color,
            "premium": self.is_premium,
        }


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(16), unique=True, nullable=False)
    court_id = db.Column(db.String(8), db.ForeignKey("courts.id"), nullable=False)

    # We store the booking date + start hour explicitly so availability
    # queries are trivial. start_hour is 24h (e.g. 18 == 18:00).
    booking_date = db.Column(db.Date, nullable=False)
    start_hour = db.Column(db.Integer, nullable=False)
    duration_hours = db.Column(db.Float, nullable=False)   # 1, 1.5 or 2

    total_cents = db.Column(db.Integer, nullable=False)    # money in cents
    pay_method = db.Column(db.String(16), nullable=False)  # card / apple / google / bizum
    status = db.Column(db.String(16), default="confirmed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "reference": self.reference,
            "court_id": self.court_id,
            "court": self.court.name if self.court else None,
            "date": self.booking_date.isoformat(),
            "start_hour": self.start_hour,
            "duration_hours": self.duration_hours,
            "total": self.total_cents / 100,
            "pay_method": self.pay_method,
            "status": self.status,
        }


# --- seed data ------------------------------------------------------------

SEED_COURTS = [
    ("c1", "Court 1", "Outdoor · Open Air",   "#2b7fff", False),
    ("c2", "Court 2", "Outdoor · Panoramic",  "#8b5cf6", False),
    ("c3", "Court 3", "Outdoor · Center",     "#ff5a3c", True),
]


def seed_courts():
    """Insert the courts once, if the table is empty."""
    if Court.query.first():
        return
    for cid, name, surface, color, premium in SEED_COURTS:
        db.session.add(Court(id=cid, name=name, surface=surface,
                             color=color, is_premium=premium))
    db.session.commit()
