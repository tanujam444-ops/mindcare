"""MindCare - Mental Health Awareness and Helpline Directory Flask Application."""

from functools import wraps
import os
from pathlib import Path
from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import (
    DATABASE_PATH,
    HELPLINE_CATEGORIES,
    RESOURCE_MODULES,
    get_db_connection,
    init_db,
)


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the MindCare Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("MINDCARE_SECRET_KEY", "mindcare-dev-secret-key-change-me"),
        DATABASE_PATH=DATABASE_PATH,
        ADMIN_USERNAME=os.environ.get("MINDCARE_ADMIN_USER", "admin"),
        ADMIN_PASSWORD=os.environ.get("MINDCARE_ADMIN_PASS", "mindcare123"),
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

    @app.context_processor
    def inject_globals():
        """Make shared navigation and safety data available to every HTML template."""
        return {
            "helpline_categories": HELPLINE_CATEGORIES,
            "resource_modules": RESOURCE_MODULES,
            "is_admin": bool(session.get("admin_logged_in")),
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


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    host = os.environ.get("HOST", "127.0.0.1")
    app.run(debug=debug_mode, host=host, port=port)
