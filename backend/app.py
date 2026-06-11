"""
VivaProPadel — Flask backend.

Run:
    cd backend
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
    pip install -r requirements.txt
    python app.py

Then open http://localhost:5000  (the frontend is served from ../ )

JSON API
    GET  /api/courts                      -> list courts
    GET  /api/availability?court=c3&date=2026-06-11
                                          -> { "07": "available", "18": "booked", ... }
    POST /api/quote                       -> server-side price for a slot
    POST /api/bookings                    -> create booking + charge payment
    GET  /api/bookings/<reference>        -> look up a booking
"""
import os
from datetime import date, datetime, timedelta

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from models import db, Court, Booking, seed_courts
import payments

# The built frontend (VivaProPadel.dc.html) lives one level up.
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

OPEN_HOUR, CLOSE_HOUR = 7, 23   # last start at 22:00


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///vivapropadel.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    CORS(app)
    db.init_app(app)

    with app.app_context():
        db.create_all()
        seed_courts()

    # ---- API ------------------------------------------------------------

    @app.get("/api/courts")
    def list_courts():
        return jsonify([c.to_dict() for c in Court.query.all()])

    @app.get("/api/availability")
    def availability():
        court_id = request.args.get("court", "c1")
        try:
            day = datetime.strptime(request.args["date"], "%Y-%m-%d").date()
        except (KeyError, ValueError):
            day = date.today()

        # Mark hours booked if an overlapping booking exists.
        booked_hours = set()
        for b in Booking.query.filter_by(court_id=court_id, booking_date=day).all():
            span = range(b.start_hour, b.start_hour + int(round(b.duration_hours)))
            booked_hours.update(span)

        slots = {}
        for h in range(OPEN_HOUR, CLOSE_HOUR):
            slots[f"{h:02d}"] = "booked" if h in booked_hours else "available"
        return jsonify({"court": court_id, "date": day.isoformat(), "slots": slots})

    @app.post("/api/quote")
    def quote():
        data = request.get_json(force=True)
        court = Court.query.get(data.get("court_id", "c1"))
        if not court:
            return jsonify({"error": "Unknown court"}), 404
        return jsonify(payments.quote(
            int(data["start_hour"]), float(data["duration"]), court.is_premium))

    @app.post("/api/bookings")
    def create_booking():
        data = request.get_json(force=True)
        court = Court.query.get(data.get("court_id"))
        if not court:
            return jsonify({"error": "Unknown court"}), 404

        start_hour = int(data["start_hour"])
        duration = float(data["duration"])

        # Resolve the date: the frontend sends a 0-based index from today.
        day = date.today() + timedelta(days=int(data.get("date_index", 0)))

        # Re-check availability so two people can't grab the same slot.
        wanted = set(range(start_hour, start_hour + int(round(duration))))
        for b in Booking.query.filter_by(court_id=court.id, booking_date=day).all():
            existing = set(range(b.start_hour, b.start_hour + int(round(b.duration_hours))))
            if wanted & existing:
                return jsonify({"error": "Slot no longer available"}), 409

        # Price server-side, then charge.
        priced = payments.quote(start_hour, duration, court.is_premium)
        try:
            receipt = payments.charge(
                priced["total_cents"],
                data.get("method", "card"),
                data.get("card"),
            )
        except payments.PaymentError as e:
            return jsonify({"error": str(e)}), 402

        booking = Booking(
            reference=data.get("reference") or payments.new_reference(),
            court_id=court.id,
            booking_date=day,
            start_hour=start_hour,
            duration_hours=duration,
            total_cents=priced["total_cents"],
            pay_method=data.get("method", "card"),
        )
        db.session.add(booking)
        db.session.commit()

        return jsonify({"booking": booking.to_dict(), "payment": receipt}), 201

    @app.get("/api/bookings/<reference>")
    def get_booking(reference):
        b = Booking.query.filter_by(reference=reference).first()
        if not b:
            return jsonify({"error": "Not found"}), 404
        return jsonify(b.to_dict())

    # ---- serve the frontend --------------------------------------------

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "VivaProPadel.dc.html")

    @app.get("/<path:filename>")
    def assets(filename):
        return send_from_directory(FRONTEND_DIR, filename)

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    create_app().run(host="0.0.0.0", debug=False, port=port)
