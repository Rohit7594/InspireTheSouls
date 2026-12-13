import json
import os
import re
import secrets
from datetime import date, datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, redirect, render_template, request, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from utils.recommendations import INTENTIONS, recommend

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["SHOP_URL"] = os.environ.get("SHOP_URL", "https://inspirethesouls.com").rstrip("/") + "/"
IST = timezone(timedelta(hours=5, minutes=30))
READING_TTL = 60 * 60
# A shared key allows a reading to survive worker changes and restarts.
cipher = Fernet(os.environ.get("FINDER_KEY") or Fernet.generate_key())


@app.after_request
def response_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.is_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'self'"
    )
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(404)
@app.errorhandler(413)
@app.errorhandler(500)
def error_page(error):
    return render_template("error.html", code=error.code), error.code


def validate(values, today):
    errors = {}
    birth = None
    intention = INTENTIONS.get(values["intention"])
    if not intention:
        errors["intention"] = "Choose one intention to get your match."
    elif values["focus"] and values["focus"] not in intention["choices"]:
        errors["focus"] = "Choose a focus for this intention or leave it open."

    if len(values["name"]) > 40:
        errors["name"] = "Use up to 40 characters or leave your first name blank."
    if values["dob"]:
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", values["dob"]):
                raise ValueError
            birth = date.fromisoformat(values["dob"])
            if birth > today:
                errors["dob"] = "Choose today or an earlier date."
            elif birth < date(1900, 1, 1):
                errors["dob"] = "Choose a year from 1900 onwards or skip this field."
        except ValueError:
            errors["dob"] = "Check the day, month and year or leave the date blank."
    return birth, errors


@app.route("/", methods=["GET", "POST"])
def index():
    today = datetime.now(IST).date()
    values = {key: request.form.get(key, "").strip()
              for key in ("intention", "focus", "name", "dob")}
    errors = {}
    if request.method == "POST":
        _, errors = validate(values, today)
        if not errors:
            # Back and Reload must revisit a GET, never repeat the form POST.
            reading_id = secrets.token_urlsafe(18)
            path = url_for("reading", reading_id=reading_id)
            response = redirect(path, code=303)
            payload = json.dumps([reading_id, values]).encode()
            # Scope each cookie to one reading so tabs and earlier results stay independent.
            response.set_cookie(
                "finder_reading", cipher.encrypt(payload).decode("ascii"),
                path=path, max_age=READING_TTL, httponly=True,
                secure=request.is_secure, samesite="Lax",
            )
            return response
    return render_template(
        "index.html", intentions=INTENTIONS, values=values, errors=errors,
        today=today.isoformat(), result=None,
    ), 422 if errors else 200


@app.get("/reading/<reading_id>")
def reading(reading_id):
    token = request.cookies.get("finder_reading", "")
    try:
        saved_id, values = json.loads(cipher.decrypt(token, ttl=READING_TTL))
    except InvalidToken:
        return redirect(url_for("index", expired=1), code=303)

    today = datetime.now(IST).date()
    birth, errors = validate(values, today)
    if saved_id != reading_id or errors:
        return redirect(url_for("index", expired=1), code=303)

    return render_template(
        "index.html", intentions=INTENTIONS, values=values, errors={},
        today=today.isoformat(),
        result=recommend(values["intention"], birth, values["focus"]),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)),
            debug=os.environ.get("FLASK_ENV") == "development")
