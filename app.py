"""MindCare - Mental Health Awareness and Helpline Directory Flask Application."""

from datetime import timedelta
from functools import wraps
import os
from pathlib import Path
import re
import secrets
from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import (
    CUSTOM_CONTACT_PRIORITIES,
    DATABASE_PATH,
    HELPLINE_CATEGORIES,
    PRIORITY_EMERGENCY_CONTACTS,
    RESOURCE_MODULES,
    get_db_connection,
    init_db,
)


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the MindCare Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("MINDCARE_SECRET_KEY", "mindcare-dev-secret-key-change-me"),
        DATABASE_PATH=Path(os.environ.get("MINDCARE_DB_PATH", str(DATABASE_PATH))),
        ADMIN_USERNAME=os.environ.get("MINDCARE_ADMIN_USER", "admin"),
        ADMIN_PASSWORD=os.environ.get("MINDCARE_ADMIN_PASS", "mindcare123"),
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )

    if test_config:
        app.config.update(test_config)

    # Ensure database tables and verified initial data exist on startup
    init_db(
        db_path=Path(app.config["DATABASE_PATH"]),
        admin_username=app.config["ADMIN_USERNAME"],
        admin_password=app.config["ADMIN_PASSWORD"],
    )

    def db():
        """Get a per-request SQLite connection stored in Flask's g object."""
        if "db_conn" not in g:
            g.db_conn = get_db_connection(Path(app.config["DATABASE_PATH"]))
        return g.db_conn

    @app.teardown_appcontext
    def close_db(exception=None):
        """Close the SQLite connection automatically after each request."""
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()

    def login_required(view):
        """Protect admin routes so only signed-in administrators can access them."""
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if not session.get("admin_logged_in"):
                flash("Please sign in to access the Admin Dashboard.", "warning")
                return redirect(url_for("admin_login"))
            return view(*args, **kwargs)
        return wrapped_view

    def parse_tips(tips_text: str) -> list[str]:
        """Split pipe-delimited tip strings into a clean list for templates."""
        return [tip.strip() for tip in (tips_text or "").split("|") if tip.strip()]

    def fetch_module_resources(module_name: str) -> list[dict]:
        """Load educational resources for a given module with parsed bullet tips."""
        rows = db().execute(
            "SELECT * FROM resources WHERE module = ? ORDER BY id ASC",
            (module_name,),
        ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["tip_list"] = parse_tips(item["tips"])
            results.append(item)
        return results

    def query_helplines(search_term: str = "", category: str = "") -> list[dict]:
        """Filter helplines by keyword and category safely using parameterized SQL."""
        sql = "SELECT * FROM helplines WHERE 1=1"
        params: list[str] = []

        if category and category != "All":
            sql += " AND category = ?"
            params.append(category)

        if search_term:
            like = f"%{search_term.strip()}%"
            sql += (
                " AND (name LIKE ? OR description LIKE ? OR languages LIKE ? "
                "OR category LIKE ? OR phone LIKE ?)"
            )
            params.extend([like, like, like, like, like])

        sql += " ORDER BY is_emergency DESC, id ASC"
        rows = db().execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def _get_sos_owner_key(create: bool = False) -> str | None:
        """Scope personal emergency contacts to the signed-in admin or browser session."""
        if session.get("admin_logged_in"):
            username = session.get("admin_username", "admin")
            return f"admin:{username}"

        owner_id = session.get("sos_owner_id")
        if not owner_id and create:
            owner_id = f"session:{secrets.token_hex(16)}"
            session["sos_owner_id"] = owner_id
            session.permanent = True
        return owner_id

    def _fetch_custom_contacts(owner_key: str | None) -> list[dict]:
        """Return personal emergency contacts ordered by priority and creation order."""
        if not owner_key:
            return []
        rows = db().execute(
            """
            SELECT id, name, relationship, phone, dial_number, priority, notes, created_at, updated_at
            FROM custom_emergency_contacts
            WHERE owner_key = ?
            ORDER BY priority ASC, id ASC
            """,
            (owner_key,),
        ).fetchall()
        contacts = []
        for row in rows:
            item = dict(row)
            item["priority_label"] = CUSTOM_CONTACT_PRIORITIES.get(
                item["priority"], f"Priority {item['priority']}"
            )
            contacts.append(item)
        return contacts

    @app.context_processor
    def inject_globals():
        """Make shared navigation and safety data available to every HTML template."""
        return {
            "helpline_categories": HELPLINE_CATEGORIES,
            "resource_modules": RESOURCE_MODULES,
            "is_admin": bool(session.get("admin_logged_in")),
            "sos_default_number": "112",
        }

    # -------------------- Public Pages --------------------

    @app.route("/")
    def index():
        conn = db()
        featured_helplines = conn.execute(
            "SELECT * FROM helplines ORDER BY is_emergency DESC, id ASC LIMIT 3"
        ).fetchall()
        counts = {
            "helplines": conn.execute("SELECT COUNT(*) FROM helplines").fetchone()[0],
            "resources": conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0],
        }
        return render_template(
            "index.html",
            featured_helplines=featured_helplines,
            counts=counts,
        )

    @app.route("/helplines")
    def helplines():
        search_query = request.args.get("q", "").strip()
        selected_category = request.args.get("category", "All").strip() or "All"
        results = query_helplines(search_query, selected_category)
        return render_template(
            "helplines.html",
            helplines=results,
            search_query=search_query,
            selected_category=selected_category,
        )

    @app.route("/api/helplines")
    def api_helplines():
        search_query = request.args.get("q", "").strip()
        selected_category = request.args.get("category", "All").strip() or "All"
        return jsonify({"helplines": query_helplines(search_query, selected_category)})

    @app.route("/awareness")
    def awareness():
        resources = fetch_module_resources("Awareness")
        return render_template("awareness.html", resources=resources)

    @app.route("/self-care")
    def self_care():
        return quiet_corner()

    @app.route("/quiet-corner")
    def quiet_corner():
        resources = fetch_module_resources("Self-Care")
        return render_template("quiet_corner.html", resources=resources)

    @app.route("/mood-space")
    def mood_space():
        return render_template("mood_space.html")

    @app.route("/breathe")
    def breathe():
        return render_template("breathe.html")

    @app.route("/stigma")
    def stigma():
        return myth_buster()

    @app.route("/myth-buster")
    def myth_buster():
        resources = fetch_module_resources("Break the Stigma")
        return render_template("stigma.html", resources=resources)

    @app.route("/student-corner")
    def student_corner():
        return student_sanctuary()

    @app.route("/student-sanctuary")
    def student_sanctuary():
        resources = fetch_module_resources("Student Corner")
        student_helplines = db().execute(
            """
            SELECT * FROM helplines
            WHERE category IN ('Student & Youth', 'Government & National')
            ORDER BY is_emergency DESC, id ASC
            """
        ).fetchall()
        return render_template(
            "student_corner.html",
            resources=resources,
            student_helplines=student_helplines,
        )

    @app.route("/feedback", methods=["GET", "POST"])
    def feedback():
        if request.method == "POST":
            name = request.form.get("name", "").strip() or "Anonymous"
            email = request.form.get("email", "").strip()
            category = request.form.get("category", "General Feedback").strip()
            message = request.form.get("message", "").strip()
            rating_raw = request.form.get("rating", "5").strip()

            try:
                rating = max(1, min(5, int(rating_raw)))
            except ValueError:
                rating = 5

            if len(message) < 5:
                flash("Please write a short message (at least 5 characters).", "error")
                return render_template("feedback.html"), 400

            conn = db()
            conn.execute(
                """
                INSERT INTO feedback (name, email, category, rating, message)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, email, category, rating, message),
            )
            conn.commit()
            flash(
                "Thank you! Your feedback has been saved to help improve MindCare.",
                "success",
            )
            return redirect(url_for("feedback"))

        return render_template("feedback.html")

    # -------------------- Admin Authentication & Dashboard --------------------

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if session.get("admin_logged_in"):
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            admin_row = db().execute(
                "SELECT * FROM admins WHERE username = ?", (username,)
            ).fetchone()

            if admin_row and check_password_hash(admin_row["password_hash"], password):
                session["admin_logged_in"] = True
                session["admin_username"] = admin_row["username"]
                flash("Welcome back to the MindCare Admin Dashboard.", "success")
                return redirect(url_for("admin_dashboard"))

            flash("Invalid username or password. Please try again.", "error")
            return render_template("admin_login.html"), 401

        return render_template("admin_login.html")

    @app.route("/admin/logout", methods=["POST"])
    def admin_logout():
        session.clear()
        flash("You have been signed out safely.", "success")
        return redirect(url_for("index"))

    @app.route("/admin")
    @login_required
    def admin_dashboard():
        conn = db()
        all_helplines = conn.execute(
            "SELECT * FROM helplines ORDER BY is_emergency DESC, id ASC"
        ).fetchall()
        all_resources = conn.execute(
            "SELECT * FROM resources ORDER BY module ASC, id ASC"
        ).fetchall()
        all_feedback = conn.execute(
            "SELECT * FROM feedback ORDER BY created_at DESC, id DESC"
        ).fetchall()
        stats = {
            "helplines": len(all_helplines),
            "resources": len(all_resources),
            "feedback": len(all_feedback),
            "new_feedback": sum(1 for row in all_feedback if row["status"] == "New"),
        }
        return render_template(
            "admin.html",
            helplines=all_helplines,
            resources=all_resources,
            feedback_list=all_feedback,
            stats=stats,
        )

    # -------------------- Admin Helpline CRUD --------------------

    @app.route("/admin/helplines/add", methods=["POST"])
    @login_required
    def admin_add_helpline():
        fields = _extract_helpline_form(request.form)
        if not fields:
            flash("Please complete all required helpline fields including source and verification date.", "error")
            return redirect(url_for("admin_dashboard"))

        conn = db()
        conn.execute(
            """
            INSERT INTO helplines (
                name, category, phone, hours, languages, description,
                source_name, source_url, verified_date, is_emergency
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            fields,
        )
        conn.commit()
        flash("Verified helpline added successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/helplines/<int:helpline_id>/edit", methods=["POST"])
    @login_required
    def admin_edit_helpline(helpline_id: int):
        fields = _extract_helpline_form(request.form)
        if not fields:
            flash("Please fill in all required fields before saving.", "error")
            return redirect(url_for("admin_dashboard"))

        conn = db()
        conn.execute(
            """
            UPDATE helplines
            SET name = ?, category = ?, phone = ?, hours = ?, languages = ?,
                description = ?, source_name = ?, source_url = ?,
                verified_date = ?, is_emergency = ?
            WHERE id = ?
            """,
            (*fields, helpline_id),
        )
        conn.commit()
        flash("Helpline updated successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/helplines/<int:helpline_id>/delete", methods=["POST"])
    @login_required
    def admin_delete_helpline(helpline_id: int):
        conn = db()
        conn.execute("DELETE FROM helplines WHERE id = ?", (helpline_id,))
        conn.commit()
        flash("Helpline removed from directory.", "success")
        return redirect(url_for("admin_dashboard"))

    # -------------------- Admin Resource CRUD --------------------

    @app.route("/admin/resources/add", methods=["POST"])
    @login_required
    def admin_add_resource():
        fields = _extract_resource_form(request.form)
        if not fields:
            flash("Please fill in title, module, category, summary, and content.", "error")
            return redirect(url_for("admin_dashboard"))

        conn = db()
        conn.execute(
            """
            INSERT INTO resources (title, module, category, summary, content, tips, source_note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            fields,
        )
        conn.commit()
        flash("Educational resource added successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/resources/<int:resource_id>/edit", methods=["POST"])
    @login_required
    def admin_edit_resource(resource_id: int):
        fields = _extract_resource_form(request.form)
        if not fields:
            flash("Please fill in all required resource fields.", "error")
            return redirect(url_for("admin_dashboard"))

        conn = db()
        conn.execute(
            """
            UPDATE resources
            SET title = ?, module = ?, category = ?, summary = ?,
                content = ?, tips = ?, source_note = ?
            WHERE id = ?
            """,
            (*fields, resource_id),
        )
        conn.commit()
        flash("Educational resource updated.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/resources/<int:resource_id>/delete", methods=["POST"])
    @login_required
    def admin_delete_resource(resource_id: int):
        conn = db()
        conn.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
        conn.commit()
        flash("Educational resource deleted.", "success")
        return redirect(url_for("admin_dashboard"))

    # -------------------- Admin Feedback Actions --------------------

    @app.route("/admin/feedback/<int:feedback_id>/status", methods=["POST"])
    @login_required
    def admin_toggle_feedback_status(feedback_id: int):
        new_status = request.form.get("status", "Reviewed").strip()
        if new_status not in ("New", "Reviewed"):
            new_status = "Reviewed"
        conn = db()
        conn.execute(
            "UPDATE feedback SET status = ? WHERE id = ?",
            (new_status, feedback_id),
        )
        conn.commit()
        flash(f"Feedback marked as {new_status}.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/feedback/<int:feedback_id>/delete", methods=["POST"])
    @login_required
    def admin_delete_feedback(feedback_id: int):
        conn = db()
        conn.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))
        conn.commit()
        flash("Feedback entry deleted.", "success")
        return redirect(url_for("admin_dashboard"))

    # -------------------- Emergency SOS & Custom Contacts --------------------

    @app.route("/emergency-sos")
    @app.route("/sos")
    def emergency_sos():
        owner_key = _get_sos_owner_key(create=False)
        custom_contacts = _fetch_custom_contacts(owner_key)
        return render_template(
            "emergency_sos.html",
            priority_contacts=PRIORITY_EMERGENCY_CONTACTS,
            custom_contacts=custom_contacts,
            priority_choices=CUSTOM_CONTACT_PRIORITIES,
            storage_mode="admin-sqlite" if session.get("admin_logged_in") else "session-sqlite",
        )

    @app.route("/api/sos/contacts", methods=["GET", "POST"])
    def api_sos_contacts():
        if request.method == "GET":
            owner_key = _get_sos_owner_key(create=False)
            return jsonify(
                {
                    "priority_contacts": PRIORITY_EMERGENCY_CONTACTS,
                    "custom_contacts": _fetch_custom_contacts(owner_key),
                    "storage_mode": "admin-sqlite" if session.get("admin_logged_in") else "session-sqlite",
                }
            )

        payload = request.get_json(silent=True)
        if payload is None:
            payload = request.form
        clean, error = _extract_custom_contact_payload(payload)
        if error:
            return jsonify({"error": error}), 400

        owner_key = _get_sos_owner_key(create=True)
        conn = db()
        cursor = conn.execute(
            """
            INSERT INTO custom_emergency_contacts (
                owner_key, name, relationship, phone, dial_number, priority, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                owner_key,
                clean["name"],
                clean["relationship"],
                clean["phone"],
                clean["dial_number"],
                clean["priority"],
                clean["notes"],
            ),
        )
        conn.commit()
        contacts = _fetch_custom_contacts(owner_key)
        created = next((c for c in contacts if c["id"] == cursor.lastrowid), None)
        return jsonify({"contact": created, "custom_contacts": contacts}), 201

    @app.route("/api/sos/contacts/<int:contact_id>", methods=["PUT", "DELETE"])
    def api_sos_contact_detail(contact_id: int):
        owner_key = _get_sos_owner_key(create=False)
        if not owner_key:
            return jsonify({"error": "Contact not found."}), 404

        conn = db()
        existing = conn.execute(
            "SELECT id FROM custom_emergency_contacts WHERE id = ? AND owner_key = ?",
            (contact_id, owner_key),
        ).fetchone()
        if existing is None:
            return jsonify({"error": "Contact not found."}), 404

        if request.method == "DELETE":
            conn.execute(
                "DELETE FROM custom_emergency_contacts WHERE id = ? AND owner_key = ?",
                (contact_id, owner_key),
            )
            conn.commit()
            return jsonify({"deleted": True, "custom_contacts": _fetch_custom_contacts(owner_key)})

        payload = request.get_json(silent=True) or {}
        clean, error = _extract_custom_contact_payload(payload)
        if error:
            return jsonify({"error": error}), 400

        conn.execute(
            """
            UPDATE custom_emergency_contacts
            SET name = ?, relationship = ?, phone = ?, dial_number = ?,
                priority = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND owner_key = ?
            """,
            (
                clean["name"],
                clean["relationship"],
                clean["phone"],
                clean["dial_number"],
                clean["priority"],
                clean["notes"],
                contact_id,
                owner_key,
            ),
        )
        conn.commit()
        contacts = _fetch_custom_contacts(owner_key)
        updated = next((c for c in contacts if c["id"] == contact_id), None)
        return jsonify({"contact": updated, "custom_contacts": contacts})

    @app.route("/emergency-sos/contacts/add", methods=["POST"])
    def sos_add_contact():
        clean, error = _extract_custom_contact_payload(request.form)
        if error:
            flash(error, "error")
            return redirect(url_for("emergency_sos"))

        owner_key = _get_sos_owner_key(create=True)
        conn = db()
        conn.execute(
            """
            INSERT INTO custom_emergency_contacts (
                owner_key, name, relationship, phone, dial_number, priority, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                owner_key,
                clean["name"],
                clean["relationship"],
                clean["phone"],
                clean["dial_number"],
                clean["priority"],
                clean["notes"],
            ),
        )
        conn.commit()
        flash(f"Emergency contact '{clean['name']}' saved.", "success")
        return redirect(url_for("emergency_sos"))

    @app.route("/emergency-sos/contacts/<int:contact_id>/edit", methods=["POST"])
    def sos_edit_contact(contact_id: int):
        owner_key = _get_sos_owner_key(create=False)
        if not owner_key:
            flash("Contact not found.", "error")
            return redirect(url_for("emergency_sos"))

        clean, error = _extract_custom_contact_payload(request.form)
        if error:
            flash(error, "error")
            return redirect(url_for("emergency_sos"))

        conn = db()
        cursor = conn.execute(
            """
            UPDATE custom_emergency_contacts
            SET name = ?, relationship = ?, phone = ?, dial_number = ?,
                priority = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND owner_key = ?
            """,
            (
                clean["name"],
                clean["relationship"],
                clean["phone"],
                clean["dial_number"],
                clean["priority"],
                clean["notes"],
                contact_id,
                owner_key,
            ),
        )
        conn.commit()
        if cursor.rowcount == 0:
            flash("Contact not found.", "error")
        else:
            flash(f"Emergency contact '{clean['name']}' updated.", "success")
        return redirect(url_for("emergency_sos"))

    @app.route("/emergency-sos/contacts/<int:contact_id>/delete", methods=["POST"])
    def sos_delete_contact(contact_id: int):
        owner_key = _get_sos_owner_key(create=False)
        if not owner_key:
            flash("Contact not found.", "error")
            return redirect(url_for("emergency_sos"))

        conn = db()
        cursor = conn.execute(
            "DELETE FROM custom_emergency_contacts WHERE id = ? AND owner_key = ?",
            (contact_id, owner_key),
        )
        conn.commit()
        if cursor.rowcount == 0:
            flash("Contact not found.", "error")
        else:
            flash("Emergency contact deleted.", "success")
        return redirect(url_for("emergency_sos"))

    # -------------------- PWA Manifest, Service Worker & Offline Page --------------------

    @app.route("/manifest.json")
    @app.route("/manifest.webmanifest")
    def pwa_manifest():
        return send_from_directory(
            app.static_folder,
            "manifest.json",
            mimetype="application/manifest+json",
        )

    @app.route("/sw.js")
    def pwa_service_worker():
        response = send_from_directory(
            app.static_folder,
            "sw.js",
            mimetype="application/javascript",
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.route("/offline")
    def pwa_offline():
        return render_template(
            "offline.html",
            priority_contacts=PRIORITY_EMERGENCY_CONTACTS,
        )

    return app


def _extract_helpline_form(form) -> tuple | None:
    """Validate and normalize helpline form fields."""
    name = form.get("name", "").strip()
    category = form.get("category", "").strip()
    phone = form.get("phone", "").strip()
    hours = form.get("hours", "").strip()
    languages = form.get("languages", "").strip()
    description = form.get("description", "").strip()
    source_name = form.get("source_name", "").strip()
    source_url = form.get("source_url", "").strip()
    verified_date = form.get("verified_date", "").strip()
    is_emergency = 1 if form.get("is_emergency") == "on" else 0

    required = [name, category, phone, hours, languages, description, source_name, source_url, verified_date]
    if any(not val for val in required):
        return None
    return (
        name,
        category,
        phone,
        hours,
        languages,
        description,
        source_name,
        source_url,
        verified_date,
        is_emergency,
    )


def _extract_resource_form(form) -> tuple | None:
    """Validate and normalize educational resource form fields."""
    title = form.get("title", "").strip()
    module = form.get("module", "").strip()
    category = form.get("category", "").strip()
    summary = form.get("summary", "").strip()
    content = form.get("content", "").strip()
    tips = form.get("tips", "").strip()
    source_note = form.get("source_note", "").strip() or "Educational mental health literacy resource (non-diagnostic)."

    if any(not val for val in [title, module, category, summary, content]):
        return None
    return (title, module, category, summary, content, tips, source_note)


def validate_phone_number(raw_phone: str, allow_short_code: bool = False) -> tuple[bool, str, str]:
    """Validate and normalize a phone number for safe tel: dialling."""
    cleaned = (raw_phone or "").strip()
    if not cleaned:
        return False, "", "Phone number is required."

    if not re.fullmatch(r"\+?[\d\s\-()]+", cleaned):
        return (
            False,
            "",
            "Phone number may contain only digits, spaces, hyphens, parentheses, and an optional leading +.",
        )

    dial_number = re.sub(r"[\s\-()]", "", cleaned)
    digits = dial_number.lstrip("+")
    if not digits or len(set(digits)) == 1 and digits[0] == "0":
        return False, "", "Please enter a valid non-zero phone number."

    min_len = 3 if allow_short_code else 7
    if not (min_len <= len(digits) <= 15):
        return (
            False,
            "",
            f"Phone number must contain between {min_len} and 15 digits.",
        )

    return True, dial_number, ""


def _extract_custom_contact_payload(data) -> tuple[dict | None, str | None]:
    """Validate and normalize custom emergency contact fields from form or JSON."""
    name = str(data.get("name", "")).strip()
    relationship = str(data.get("relationship", "")).strip() or "Trusted Contact"
    phone = str(data.get("phone", "")).strip()
    notes = str(data.get("notes", "")).strip()
    priority_raw = str(data.get("priority", "1")).strip()

    if len(name) < 2 or len(name) > 80:
        return None, "Contact name must be between 2 and 80 characters."

    if len(relationship) < 2 or len(relationship) > 40:
        return None, "Relationship must be between 2 and 40 characters."

    valid_phone, dial_number, phone_err = validate_phone_number(phone, allow_short_code=False)
    if not valid_phone:
        return None, phone_err

    try:
        priority = int(priority_raw)
    except ValueError:
        return None, "Priority must be a number between 1 and 4."

    if priority not in CUSTOM_CONTACT_PRIORITIES:
        return None, "Priority must be between 1 (Critical) and 4 (Standard)."

    if len(notes) > 160:
        notes = notes[:160]

    return {
        "name": name,
        "relationship": relationship,
        "phone": phone,
        "dial_number": dial_number,
        "priority": priority,
        "notes": notes,
    }, None


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    host = os.environ.get("HOST", "127.0.0.1")
    app.run(debug=debug_mode, host=host, port=port)
