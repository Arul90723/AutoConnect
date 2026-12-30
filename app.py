
from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    flash,
    session,
    request,
    g
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from functools import wraps
from flask_wtf.csrf import CSRFProtect

from config import Config
from database import get_db

from forms import (
    RegistrationForm,
    LoginForm,
    DriverSubmissionForm,
    ReviewForm
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)
app.config.from_object(Config)

# Enable global CSRF protection
csrf = CSRFProtect(app)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_database():

    if "db" not in g:
        g.db = get_db()

    return g.db


@app.teardown_appcontext
def close_database(error=None):

    db = g.pop("db", None)

    if db is not None:
        db.close()


# ==========================================
# LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# USER REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if "user_id" in session:
        return redirect(url_for("home"))

    form = RegistrationForm()

    if form.validate_on_submit():

        username = form.username.data.strip()
        email = form.email.data.strip().lower()

        db = get_database()

        existing_user = db.execute(
            """
            SELECT user_id
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if existing_user:

            flash(
                "An account with this email already exists.",
                "danger"
            )

            return render_template(
                "register.html",
                form=form
            )

        password_hash = generate_password_hash(
            form.password.data
        )

        db.execute(
            """
            INSERT INTO users (
                username,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                username,
                email,
                password_hash,
                "user"
            )
        )

        db.commit()

        flash(
            "Registration successful! Please log in.",
            "success"
        )

        return redirect(url_for("login"))

    return render_template(
        "register.html",
        form=form
    )


# ==========================================
# USER LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:

        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("user_dashboard"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()
        password = form.password.data

        db = get_database()

        user = db.execute(
            """
            SELECT
                user_id,
                username,
                email,
                password_hash,
                role
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            session.clear()

            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            flash(
                f"Welcome, {user['username']}!",
                "success"
            )

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("user_dashboard"))

        flash(
            "Invalid email or password.",
            "danger"
        )

    return render_template(
        "login.html",
        form=form
    )


# ==========================================
# USER LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("home"))


# ==========================================
# NORMAL USER DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def user_dashboard():

    if session.get("role") != "user":

        flash("Access denied.", "danger")

        return redirect(url_for("admin_dashboard"))

    db = get_database()
    user_id = session["user_id"]

    submitted_drivers = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM drivers
        WHERE submitted_by = ?
        """,
        (user_id,)
    ).fetchone()["total"]

    total_reviews = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM reviews
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()["total"]

    return render_template(
        "dashboard.html",
        submitted_drivers=submitted_drivers,
        total_reviews=total_reviews
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
@login_required
def admin_dashboard():

    if session.get("role") != "admin":

        flash(
            "Administrator privileges required.",
            "danger"
        )

        return redirect(url_for("user_dashboard"))

    db = get_database()

    total_users = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM users
        WHERE role = ?
        """,
        ("user",)
    ).fetchone()["total"]

    total_drivers = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM drivers
        """
    ).fetchone()["total"]

    pending_drivers = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM drivers
        WHERE status = ?
        """,
        ("pending",)
    ).fetchone()["total"]

    approved_drivers = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM drivers
        WHERE status = ?
        """,
        ("approved",)
    ).fetchone()["total"]

    total_reviews = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM reviews
        """
    ).fetchone()["total"]

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_drivers=total_drivers,
        pending_drivers=pending_drivers,
        approved_drivers=approved_drivers,
        total_reviews=total_reviews
    )


# ==========================================
# DRIVER SEARCH
# ==========================================

@app.route("/drivers")
def drivers():

    area = request.args.get("area", "").strip()

    vehicle_type = request.args.get(
        "vehicle_type", ""
    ).strip()

    if not area:

        flash(
            "Please select an area to search.",
            "warning"
        )

        return redirect(url_for("home"))

    db = get_database()

    query = """
        SELECT
            d.driver_id,
            d.driver_name,
            d.phone_number,
            d.vehicle_type,
            l.location_name,

            COALESCE(
                (
                    SELECT ROUND(AVG(r.rating), 1)
                    FROM reviews AS r
                    WHERE r.driver_id = d.driver_id
                ),
                0
            ) AS average_rating,

            (
                SELECT COUNT(*)
                FROM reviews AS r
                WHERE r.driver_id = d.driver_id
            ) AS review_count

        FROM drivers AS d

        JOIN locations AS l
            ON d.location_id = l.location_id

        WHERE l.location_name = ?
          AND d.status = ?
    """

    parameters = [area, "approved"]

    if vehicle_type in (
        "Auto Rickshaw",
        "Electric Auto"
    ):

        query += " AND d.vehicle_type = ?"
        parameters.append(vehicle_type)

    query += " ORDER BY d.driver_name"

    results = db.execute(
        query,
        tuple(parameters)
    ).fetchall()

    return render_template(
        "drivers.html",
        drivers=results,
        area=area,
        vehicle_type=vehicle_type
    )


# ==========================================
# USER: SUBMIT DRIVER DETAILS
# ==========================================

@app.route("/submit-driver", methods=["GET", "POST"])
@login_required
def submit_driver():

    if session.get("role") != "user":

        flash(
            "Only normal users can submit driver details.",
            "danger"
        )

        return redirect(url_for("admin_dashboard"))

    form = DriverSubmissionForm()
    db = get_database()

    locations = db.execute(
        """
        SELECT location_id, location_name
        FROM locations
        ORDER BY location_name
        """
    ).fetchall()

    form.location_id.choices = [
        (
            location["location_id"],
            location["location_name"]
        )
        for location in locations
    ]

    if form.validate_on_submit():

        db.execute(
            """
            INSERT INTO drivers (
                driver_name,
                phone_number,
                vehicle_type,
                location_id,
                submitted_by,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                form.driver_name.data.strip(),
                form.phone_number.data.strip(),
                form.vehicle_type.data,
                form.location_id.data,
                session["user_id"],
                "pending"
            )
        )

        db.commit()

        flash(
            "Driver details submitted successfully! "
            "Awaiting administrator approval.",
            "success"
        )

        return redirect(url_for("user_dashboard"))

    return render_template(
        "submit_driver.html",
        form=form
    )


# ==========================================
# ADMIN: VIEW PENDING DRIVER SUBMISSIONS
# ==========================================

@app.route("/admin/drivers")
@login_required
def admin_pending_drivers():

    if session.get("role") != "admin":

        flash(
            "Administrator access required.",
            "danger"
        )

        return redirect(url_for("user_dashboard"))

    db = get_database()

    pending_drivers = db.execute(
        """
        SELECT
            d.driver_id,
            d.driver_name,
            d.phone_number,
            d.vehicle_type,
            d.created_at,
            l.location_name,
            u.username AS submitted_by_name

        FROM drivers AS d

        JOIN locations AS l
            ON d.location_id = l.location_id

        JOIN users AS u
            ON d.submitted_by = u.user_id

        WHERE d.status = ?

        ORDER BY d.created_at DESC
        """,
        ("pending",)
    ).fetchall()

    return render_template(
        "admin_pending_drivers.html",
        pending_drivers=pending_drivers
    )


# ==========================================
# ADMIN: APPROVE OR REJECT DRIVER
# ==========================================

@app.route(
    "/admin/drivers/<int:driver_id>/<action>",
    methods=["POST"]
)
@login_required
def review_driver(driver_id, action):

    if session.get("role") != "admin":

        flash(
            "Administrator access required.",
            "danger"
        )

        return redirect(url_for("user_dashboard"))

    if action not in ("approve", "reject"):

        flash(
            "Invalid action.",
            "danger"
        )

        return redirect(
            url_for("admin_pending_drivers")
        )

    new_status = (
        "approved"
        if action == "approve"
        else "rejected"
    )

    db = get_database()

    result = db.execute(
        """
        UPDATE drivers
        SET status = ?
        WHERE driver_id = ?
          AND status = ?
        """,
        (
            new_status,
            driver_id,
            "pending"
        )
    )

    db.commit()

    if result.rowcount == 0:

        flash(
            "Driver submission not found or already reviewed.",
            "warning"
        )

    elif action == "approve":

        flash(
            "Driver approved successfully.",
            "success"
        )

    else:

        flash(
            "Driver submission rejected.",
            "info"
        )

    return redirect(
        url_for("admin_pending_drivers")
    )


# ==========================================
# USER: SUBMIT DRIVER REVIEW
# ==========================================

@app.route(
    "/drivers/<int:driver_id>/review",
    methods=["GET", "POST"]
)
@login_required
def submit_review(driver_id):

    if session.get("role") != "user":

        flash(
            "Only normal users can submit reviews.",
            "danger"
        )

        return redirect(url_for("admin_dashboard"))

    db = get_database()

    driver = db.execute(
        """
        SELECT
            driver_id,
            driver_name,
            location_id
        FROM drivers
        WHERE driver_id = ?
          AND status = ?
        """,
        (
            driver_id,
            "approved"
        )
    ).fetchone()

    if not driver:

        flash(
            "Driver not found or not approved.",
            "warning"
        )

        return redirect(url_for("home"))

    area = db.execute(
        """
        SELECT location_name
        FROM locations
        WHERE location_id = ?
        """,
        (driver["location_id"],)
    ).fetchone()["location_name"]

    existing_review = db.execute(
        """
        SELECT review_id
        FROM reviews
        WHERE driver_id = ?
          AND user_id = ?
        """,
        (
            driver_id,
            session["user_id"]
        )
    ).fetchone()

    if existing_review:

        flash(
            "You have already reviewed this driver.",
            "warning"
        )

        return redirect(
            url_for("drivers", area=area)
        )

    form = ReviewForm()

    if form.validate_on_submit():

        try:

            db.execute(
                """
                INSERT INTO reviews (
                    driver_id,
                    user_id,
                    rating,
                    review_text
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    driver_id,
                    session["user_id"],
                    form.rating.data,
                    form.review_text.data.strip()
                )
            )

            db.commit()

            flash(
                "Your review has been submitted successfully!",
                "success"
            )

            return redirect(
                url_for("drivers", area=area)
            )

        except Exception:
            db.rollback()

            flash(
                "Unable to submit review. Please try again.",
                "danger"
            )

    return render_template(
        "review.html",
        form=form,
        driver=driver
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)
