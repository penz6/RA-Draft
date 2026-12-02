"""Private date preferences for duty picking and swaps."""

from calendar import Calendar, SUNDAY
from datetime import date, timedelta

from flask import abort, flash, redirect, render_template, request, url_for

from core import app, current_user, date_label, db, login_required, require_csrf
from runtime_policy import school_today


def busy_dates_for(user_id):
    return {row[0] for row in db().execute(
        "SELECT duty_date FROM busy_dates WHERE user_id=?", (user_id,)
    )}


@app.route("/settings/busy-days", methods=["GET", "POST"])
@login_required
def busy_days():
    user = current_user()
    if request.method == "GET":
        today = school_today()
        try:
            month = date.fromisoformat(f"{request.args.get('month', '')}-01")
        except ValueError:
            month = today.replace(day=1)
        previous_month = month - timedelta(days=1) if month > date.min else None
        next_month = month.replace(day=28) + timedelta(days=4) if month < date(9999, 12, 1) else None
        return render_template(
            "busy_days.html",
            me=user,
            dates=busy_dates_for(user["id"]),
            weeks=Calendar(firstweekday=SUNDAY).monthdayscalendar(month.year, month.month),
            month_label=month.strftime("%B %Y"),
            selected_month=month.isoformat()[:7],
            previous_month=previous_month.isoformat()[:7] if previous_month else None,
            next_month=next_month.isoformat()[:7] if next_month else None,
            today=today.isoformat(),
        )

    require_csrf()
    action = request.form.get("action")
    conn = db()
    if action == "dismiss":
        conn.execute("UPDATE users SET busy_banner_dismissed=1 WHERE id=?", (user["id"],))
        conn.commit()
        return redirect(url_for("dashboard"))
    if action not in {"add", "remove"}:
        abort(400)
    try:
        day = date.fromisoformat(request.form.get("day", "")).isoformat()
    except ValueError:
        abort(400)
    if action == "add":
        conn.execute("INSERT OR IGNORE INTO busy_dates(user_id,duty_date) VALUES(?,?)", (user["id"], day))
        message = f"{date_label(day)} marked busy."
    else:
        conn.execute("DELETE FROM busy_dates WHERE user_id=? AND duty_date=?", (user["id"], day))
        message = f"{date_label(day)} cleared."
    conn.commit()
    if request.headers.get("X-RA-Draft-Async") == "1":
        return {"busy": action == "add", "message": message}
    flash(message, "success")
    return redirect(url_for("busy_days", month=day[:7]))
