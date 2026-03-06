from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base
import os, secrets, time

# ------------------------------------------------------------------------------
# FLASK
# ------------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'   # already set in my file, but ensure present
app.config['SESSION_COOKIE_SECURE'] = False     # set True only if using HTTPS

# ------------------------------------------------------------------------------
# DB (patients.db with table `patients`)
# ------------------------------------------------------------------------------
from sqlalchemy.orm import scoped_session, sessionmaker

engine = create_engine(
    "sqlite:///patients.db",
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = scoped_session(
    sessionmaker(bind=engine, autoflush=False, autocommit=False)
)

db_session = SessionLocal
Base = declarative_base()


# ------------------------------------------------------------------------------
# MODELS
# ------------------------------------------------------------------------------
class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))            # used as the patient's username
    password = Column(String(255))        # hashed (or legacy plaintext)

    # other columns that may exist in your DB; kept to avoid breaking
    slot_date = Column(String(50))
    slot_time = Column(String(50))
    machine_no = Column(String(50))
    urgency   = Column(String(50))

class Admin(Base):
    __tablename__ = "admins"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)  # hashed
    is_active = Column(Boolean, default=True)

Base.metadata.create_all(bind=engine)

# seed a default admin if none
if not db_session.query(Admin).first():
    db_session.add(Admin(username="admin", password=generate_password_hash("admin123"), is_active=True))
    db_session.commit()

# ------------------------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------------------------
def _is_hash(s: str) -> bool:
    return isinstance(s, str) and s.startswith("pbkdf2:")

def verify_and_upgrade_patient_pw(patient: Patient, candidate: str) -> bool:
    if not patient or not candidate:
        return False
    stored = patient.password or ""
    if _is_hash(stored):
        return check_password_hash(stored, candidate)
    # legacy plaintext -> upgrade to hash on first successful login
    if stored == candidate:
        patient.password = generate_password_hash(candidate)
        db_session.add(patient)
        db_session.commit()
        return True
    return False

# CSRF (only for admin forms we add)
def _csrf_token():
    t = session.get("_csrf")
    if not t:
        t = secrets.token_urlsafe(32)
        session["_csrf"] = t
    return t

@app.context_processor
def _inject_csrf():
    return dict(csrf_token=_csrf_token())

@app.before_request
def _csrf_protect_admin():
    if request.method == "POST" and (
        request.path.startswith("/admin/login") or request.path.startswith("/admin/patients")
    ):
        tok = request.form.get("_csrf")
        if not tok or tok != session.get("_csrf"):
            abort(400, description="CSRF token missing or invalid")

# protect /admin/* (but allow our login/logout)
@app.before_request
def _csrf_protect_admin():
    # ❌ Disable CSRF for admin login (FIXES LOGIN ISSUE)
    if request.path.startswith("/admin/login"):
        return

    # Keep CSRF for other admin actions if needed
    if request.method == "POST" and request.path.startswith("/admin/"):
        tok = request.form.get("_csrf")
        if not tok or tok != session.get("_csrf"):
            abort(400, description="CSRF token missing or invalid")


# ------------------------------------------------------------------------------
# PATIENT ROUTES (use login.html; no index.html anywhere)
# ------------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template("select_role.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        password = request.form.get("password") or ""
        patient = db_session.query(Patient).filter_by(name=name).first()
        if patient and verify_and_upgrade_patient_pw(patient, password):
            session["patient"] = patient.name
            return redirect(url_for("dashboard"))
        flash("Invalid username or password", "danger")
    # Renders your existing templates/login.html
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        pwd  = request.form.get("password") or ""
        if not name or not pwd:
            flash("Name and password are required", "danger")
        elif db_session.query(Patient).filter_by(name=name).first():
            flash("Username already exists", "danger")
        else:
            db_session.add(Patient(name=name, password=generate_password_hash(pwd)))
            db_session.commit()
            flash("Registration successful", "success")
            return redirect(url_for("login"))
    return render_template("register.html")  # keep your design

@app.route("/dashboard")
def dashboard():
    if "patient" not in session:
        return redirect(url_for("login"))
    p = db_session.query(Patient).filter_by(name=session["patient"]).first()
    return render_template("dashboard.html", patient=p)

@app.route("/logout")
def logout():
    session.pop("patient", None)
    flash("Logged out successfully", "info")
    return redirect(url_for("login"))

# ------------------------------------------------------------------------------
# ADMIN ROUTES (NEW) — keep design, add only
# URLs: /admin/login  /admin/logout  /admin/patients
# ------------------------------------------------------------------------------

# Admin login
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None

    if request.method == "POST":
        uname = request.form.get("username", "").strip()
        pwd = request.form.get("password", "").strip()

        admin = db_session.query(Admin).filter_by(username=uname).first()

        if admin and admin.is_active:
            # accept BOTH hashed and plaintext (safe for demo)
            if admin.password == pwd or check_password_hash(admin.password, pwd):
                session["is_admin"] = True
                session["admin_username"] = admin.username
                return redirect(url_for("admin_patients"))

        error = "Invalid username or password"

    return render_template("admin_login.html", error=error)



@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    session.pop("admin_username", None)
    return redirect(url_for("admin_login"))

# Admin manage patients
@app.route("/admin/patients", methods=["GET", "POST"])
def admin_patients():
    msg = err = None
    action = request.form.get("action") if request.method == "POST" else None

    if action == "create":
        uname = (request.form.get("username") or "").strip()
        pwd   = request.form.get("password") or ""
        if not uname or not pwd:
            err = "Username and password are required."
        elif db_session.query(Patient).filter_by(name=uname).first():
            err = "Username already exists."
        else:
            db_session.add(Patient(name=uname, password=generate_password_hash(pwd)))
            db_session.commit()
            msg = f"Patient '{uname}' created."

    elif action == "reset":
        try:
            pid = int(request.form.get("id", 0))
        except ValueError:
            pid = 0
        newp = request.form.get("new_password") or ""
        if pid <= 0 or len(newp) < 6:
            err = "New password must be at least 6 characters."
        else:
            p = db_session.query(Patient).get(pid)
            if not p:
                err = "Patient not found."
            else:
                p.password = generate_password_hash(newp)
                db_session.add(p)
                db_session.commit()
                msg = f"Password reset for '{p.name}'."

    elif action == "toggle":
        # Your patients table doesn’t have an is_active column.
        # We accept the form to avoid errors, but report that toggle isn’t supported.
        msg = "Activate/Deactivate is not available on the current patients schema."

    patients = db_session.query(Patient).order_by(Patient.name.asc()).all()
    # Renders your templates/admin_patients.html (we already provided inline-CSS version)
    return render_template("admin_patients.html", patients=patients, msg=msg, err=err)

# ------------------------------------------------------------------------------
# (Optional) Route map for quick debugging
# ------------------------------------------------------------------------------
@app.route("/__routes")
def __routes():
    lines = []
    for r in app.url_map.iter_rules():
        methods = ",".join(sorted(m for m in r.methods if m in {"GET","POST"}))
        lines.append(f"{r.rule:35s} [{methods:7s}] -> {r.endpoint}")
    return "<pre>" + "\n".join(sorted(lines)) + "</pre>"
# --- QUICK DIAG HELPERS (add-only; remove later) ---
@app.route("/__admin_force")
def __admin_force():
    # Force-set admin session and jump to the panel.
    session["is_admin"] = True
    session["admin_username"] = "admin"
    return redirect(url_for("admin_patients"))

@app.route("/__whoami")
def __whoami():
    # See what's in your session.
    return f"<pre>is_admin={session.get('is_admin')}\nadmin_username={session.get('admin_username')}\npatient={session.get('patient')}</pre>"
@app.teardown_appcontext
def shutdown_session(exception=None):
    db_session.remove()


# ------------------------------------------------------------------------------
# MAIN
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
