# ============================================================
# app.py — Heart Disease AI · Flask Web Application
# ============================================================
import hashlib
import os
import io
import base64
import json
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, send_file)

import pandas as pd
import joblib

import database as db
import report as rpt

# ── Optional ECG model (skip gracefully if torch not available) ──
try:
    import torch
    import torch.nn as nn
    from torchvision import models, transforms
    from PIL import Image

    ECG_CLASSES = [
        "History of MI",
        "Myocardial Infarction Patients",
        "Normal Person",
        "abnormal heartbeat",
    ]

    ecg_model = models.resnet50()
    ecg_model.fc = nn.Linear(ecg_model.fc.in_features, len(ECG_CLASSES))
    if os.path.exists("resnet_ecg_model.pth"):
        ecg_model.load_state_dict(
            torch.load("resnet_ecg_model.pth", map_location="cpu")
        )
        ecg_model.eval()
        ECG_AVAILABLE = True
    else:
        ECG_AVAILABLE = False

    ecg_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225]),
    ])

    def predict_ecg(image_path):
        image = Image.open(image_path).convert("RGB")
        tensor = ecg_transform(image).unsqueeze(0)
        with torch.no_grad():
            out = ecg_model(tensor)
            predicted = torch.argmax(out, dim=1).item()
        return ECG_CLASSES[predicted]

except ImportError:
    ECG_AVAILABLE = False
    def predict_ecg(image_path):
        return "Normal Person"  # fallback

# ────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "heartai-secret-2024"

# Load ML models
heart_model = joblib.load("heart_model.pkl")
scaler      = joblib.load("scaler.pkl")

# DB connection per request
def get_conn():
    return db.get_connection()

def init_app():
    conn = get_conn()
    db.init_db(conn)
    conn.close()

init_app()

def format_records(records):
    """Convert datetime objects to strings for template compatibility."""
    for r in records:
        if r and 'created_at' in r and r['created_at'] is not None:
            if not isinstance(r['created_at'], str):
                r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return records

def format_record(r):
    """Convert single record datetime to string."""
    if r and 'created_at' in r and r['created_at'] is not None:
        if not isinstance(r['created_at'], str):
            r['created_at'] = r['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    return r


# ────────────────────────────────────────────────────────────
# AUTH DECORATORS
# ────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def doctor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "doctor":
            flash("Doctors only.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated

def patient_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "patient":
            flash("Patients only.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


# ────────────────────────────────────────────────────────────
# ML PREDICTION HELPER
# ────────────────────────────────────────────────────────────

def run_ml_prediction(vitals: dict):
    df = pd.DataFrame([vitals])
    df = pd.get_dummies(
        df,
        columns=["sex", "cp", "fbs", "restecg", "exang"],
        drop_first=True,
    )
    df = df.reindex(columns=heart_model.feature_names_in_, fill_value=0)
    scale_cols = ["age", "trestbps", "chol", "thalch", "oldpeak"]
    df[scale_cols] = scaler.transform(df[scale_cols])
    prediction  = int(heart_model.predict(df)[0])
    probability = float(heart_model.predict_proba(df)[0][1])
    return prediction, probability


# ────────────────────────────────────────────────────────────
# PUBLIC ROUTES
# ────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form["email"].strip()
        password = request.form["password"]
        role     = request.form["role"]
        conn     = get_conn()
        user_id  = db.login_user(email, password, role)
        if user_id:
            info = db.get_user_info(conn, user_id)
            session["user_id"] = user_id
            session["role"]    = role
            session["name"]    = info["name"]
            conn.close()
            flash(f"Welcome back, {info['name']}!", "success")
            return redirect(url_for("dashboard"))
        conn.close()
        flash("Invalid credentials or wrong role selected.", "danger")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        import hashlib, random, string
        name     = request.form["name"].strip()
        email    = request.form["email"].strip()
        password = request.form["password"]
        role     = request.form["role"]
        conn     = get_conn()

        hashed = hashlib.sha256(password.encode()).hexdigest()

        if role == "doctor":
            license_no = request.form.get("license_no", "").strip()
            if not license_no:
                flash("Medical license number is required for doctor registration.", "danger")
                conn.close()
                return render_template("register.html")
            # generate unique code
            chars = string.ascii_uppercase + string.digits
            while True:
                code = "DR-" + "".join(random.choices(chars, k=6))
                cur = conn.cursor()
                cur.execute("SELECT 1 FROM users WHERE doctor_code=%s", (code,))
                if not cur.fetchone():
                    break
            try:
                cur.execute(
                    "INSERT INTO users (name,email,password,role,doctor_code) VALUES(%s,%s,%s,%s,%s) RETURNING user_id",
                    (name, email, hashed, "doctor", code)
                )
                conn.commit()
                user_id = cur.fetchone()[0]
                info = db.get_user_info(conn, user_id)
                session["user_id"] = user_id
                session["role"]    = "doctor"
                session["name"]    = name
                conn.close()
                flash(f"Account created! Your Doctor Code is <strong>{code}</strong> — share it with your patients.", "success")
                return redirect(url_for("dashboard"))
            except Exception:
                flash("That email is already registered.", "danger")

        else:  # patient
            doctor_id  = None
            doctor_code = request.form.get("doctor_code", "").strip().upper()
            if doctor_code:
                doctor = db.get_doctor_by_code(conn, doctor_code)
                if doctor:
                    doctor_id = doctor["user_id"]
                else:
                    flash("Doctor code not found — you can link later.", "warning")
            try:
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO users (name,email,password,role,doctor_id) VALUES(%s,%s,%s,%s,%s) RETURNING user_id",
                    (name, email, hashed, "patient", doctor_id)
                )
                conn.commit()
                user_id = cur.fetchone()[0]
                session["user_id"] = user_id
                session["role"]    = "patient"
                session["name"]    = name
                conn.close()
                flash(f"Account created! Welcome, {name}.", "success")
                return redirect(url_for("dashboard"))
            except Exception as e:
                flash("That email is already registered.", "danger")

        conn.close()
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ────────────────────────────────────────────────────────────
# SHARED DASHBOARD ROUTER
# ────────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    conn    = get_conn()
    user_id = session["user_id"]
    role    = session["role"]
    info    = db.get_user_info(conn, user_id)

    if role == "doctor":
        patients = db.get_doctor_patients(conn, user_id)
        alerts   = db.get_high_risk_patients(conn, user_id, threshold=0.75)
        total_scans = sum(p["total_scans"] for p in patients)
        conn.close()
        return render_template("doctor_dashboard.html",
                               info=info,
                               patients=patients,
                               alerts=alerts,
                               total_patients=len(patients),
                               total_scans=total_scans)
    else:
        records = format_records(db.get_my_records(conn, user_id))
        conn.close()
        latest = records[0] if records else None
        return render_template("patient_dashboard.html",
                               info=info,
                               records=records,
                               latest=latest,
                               total_scans=len(records))


# ────────────────────────────────────────────────────────────
# SCAN ROUTES
# ────────────────────────────────────────────────────────────

@app.route("/scan", methods=["GET", "POST"])
@login_required
def scan():
    conn    = get_conn()
    user_id = session["user_id"]
    role    = session["role"]

    # Doctor must pick a patient first
    patients = []
    if role == "doctor":
        patients = db.get_doctor_patients(conn, user_id)

    if request.method == "POST":
        # Determine target patient
        if role == "doctor":
            target_user_id = int(request.form["patient_id"])
            # verify patient belongs to this doctor
            pat = next((p for p in patients if p["user_id"] == target_user_id), None)
            if not pat:
                flash("Patient not found in your list.", "danger")
                conn.close()
                return redirect(url_for("scan"))
            patient_name = pat["name"]
        else:
            target_user_id = user_id
            patient_name   = session["name"]

        # Collect vitals
        vitals = {
            "age":      int(request.form["age"]),
            "sex":      int(request.form["sex"]),
            "cp":       int(request.form["cp"]),
            "trestbps": int(request.form["trestbps"]),
            "chol":     int(request.form["chol"]),
            "fbs":      int(request.form["fbs"]),
            "restecg":  int(request.form["restecg"]),
            "thalch":   int(request.form["thalch"]),
            "exang":    int(request.form["exang"]),
            "oldpeak":  float(request.form["oldpeak"]),
        }

        # ECG image (optional)
        ecg_condition = "Normal Person"
        ecg_file = request.files.get("ecg_image")
        if ecg_file and ecg_file.filename:
            upload_dir = "uploads"
            os.makedirs(upload_dir, exist_ok=True)
            ecg_path = os.path.join(upload_dir, ecg_file.filename)
            ecg_file.save(ecg_path)
            if ECG_AVAILABLE:
                ecg_condition = predict_ecg(ecg_path)
            else:
                ecg_condition = request.form.get("ecg_manual", "Normal Person")
        else:
            ecg_condition = request.form.get("ecg_manual", "Normal Person")

        # ML prediction
        prediction, probability = run_ml_prediction(vitals)
        result_label = "High Risk" if prediction == 1 else "Low Risk"

        # Save to DB
        record_id = db.save_patient(
            conn, target_user_id,
            vitals["age"], vitals["sex"], vitals["cp"],
            vitals["trestbps"], vitals["chol"], vitals["fbs"],
            vitals["restecg"], vitals["thalch"], vitals["exang"],
            vitals["oldpeak"], ecg_condition, result_label, probability
        )

        conn.close()
        flash(f"Scan complete — Record #{record_id} saved.", "success")
        return redirect(url_for("view_report", record_id=record_id))

    conn.close()
    return render_template("scan.html", role=role, patients=patients,
                           ecg_available=ECG_AVAILABLE)


# ────────────────────────────────────────────────────────────
# REPORT ROUTE
# ────────────────────────────────────────────────────────────

@app.route("/report/<int:record_id>")
@login_required
def view_report(record_id):
    conn    = get_conn()
    user_id = session["user_id"]
    role    = session["role"]
    record  = format_record(db.get_patient_by_id(conn, record_id, user_id, role))
    conn.close()

    if not record:
        flash("Report not found or access denied.", "danger")
        return redirect(url_for("dashboard"))

    data = {
        "patient_id":    record["id"],
        "age":           record["age"],
        "sex":           record["sex"],
        "cp":            record["cp"],
        "trestbps":      record["trestbps"],
        "chol":          record["chol"],
        "fbs":           record["fbs"],
        "restecg":       record["restecg"],
        "thalch":        record["thalch"],
        "exang":         record["exang"],
        "oldpeak":       record["oldpeak"],
        "ecg_condition": record["ecg_condition"],
        "prediction":    1 if record["prediction"] == "High Risk" else 0,
        "probability":   record["probability"],
    }

    # Interpret vitals
    risk_level, risk_color = rpt.get_risk_level(data["probability"])
    bp_status,  bp_color   = rpt.interpret_bp(data["trestbps"])
    chol_status,chol_color = rpt.interpret_chol(data["chol"])
    hr_status,  hr_color   = rpt.interpret_hr(data["thalch"], data["age"])
    op_status,  op_color   = rpt.interpret_oldpeak(data["oldpeak"])
    urgency, recommendations = rpt.get_recommendations(
        data["prediction"], data["chol"], data["trestbps"],
        data["fbs"], data["exang"], data["ecg_condition"], data["oldpeak"]
    )

    def badge(color):
        return {"green":"green","orange":"orange","red":"red"}.get(color,"green")

    def css_color(color):
        return {"red":"#dc2626","orange":"#d97706"}.get(color,"#16a34a")

    cp_labels    = {0:"Typical Angina",1:"Atypical Angina",2:"Non-Anginal Pain",3:"Asymptomatic"}
    restecg_lbls = {0:"Normal",1:"ST-T Wave Abnormality",2:"Left Ventricular Hypertrophy"}

    return render_template("report.html",
        data=data,
        risk_level=risk_level,
        risk_color=risk_color,
        prob_percent=round(data["probability"]*100, 1),
        result_text="HIGH RISK" if data["prediction"]==1 else "LOW RISK",
        result_icon="⚠️" if data["prediction"]==1 else "✅",
        bp_status=bp_status, bp_badge=badge(bp_color), bp_css=css_color(bp_color),
        chol_status=chol_status, chol_badge=badge(chol_color), chol_css=css_color(chol_color),
        hr_status=hr_status, hr_badge=badge(hr_color), hr_css=css_color(hr_color),
        op_status=op_status, op_badge=badge(op_color), op_css=css_color(op_color),
        urgency=urgency,
        recommendations=recommendations,
        cp_label=cp_labels.get(data["cp"],"Unknown"),
        restecg_label=restecg_lbls.get(data["restecg"],"Unknown"),
    )


@app.route("/patients")
@login_required
@doctor_required
def my_patients():
    conn     = get_conn()
    user_id  = session["user_id"]
    patients = db.get_doctor_patients(conn, user_id)
    for p in patients:
        if p.get("latest_scan_date") and not isinstance(p["latest_scan_date"], str):
            p["latest_scan_date"] = p["latest_scan_date"].strftime("%Y-%m-%d %H:%M:%S")
    conn.close()
    return render_template("patients.html", patients=patients)

@app.route("/patients/search")
@login_required
@doctor_required
def search_patients():
    query   = request.args.get("q", "").strip()
    conn    = get_conn()
    user_id = session["user_id"]
    results = db.find_unassigned_patient(conn, query) if query else []
    conn.close()
    return jsonify(results)

@app.route("/patients/add", methods=["POST"])
@login_required
@doctor_required
def add_patient():
    pid     = int(request.form["patient_id"])
    conn    = get_conn()
    user_id = session["user_id"]
    status  = db.assign_patient_to_doctor(conn, pid, user_id)
    conn.close()
    msgs = {
        "ok":        ("Patient added successfully.", "success"),
        "already":   ("Patient is already in your list.", "info"),
        "conflict":  ("Patient is already assigned to another doctor.", "warning"),
        "not_found": ("Patient not found.", "danger"),
    }
    msg, cat = msgs.get(status, ("Unknown error.", "danger"))
    flash(msg, cat)
    return redirect(url_for("my_patients"))

@app.route("/patients/remove/<int:pid>", methods=["POST"])
@login_required
@doctor_required
def remove_patient(pid):
    conn    = get_conn()
    user_id = session["user_id"]
    result  = db.unassign_patient(conn, pid, user_id)
    conn.close()
    flash("Patient removed." if result else "Patient not found in your list.", 
          "success" if result else "danger")
    return redirect(url_for("my_patients"))

@app.route("/patients/<int:pid>/history")
@login_required
@doctor_required
def patient_history(pid):
    conn    = get_conn()
    user_id = session["user_id"]
    records = format_records(db.get_patient_records_for_doctor(conn, pid, user_id))
    # get patient name
    cur = conn.cursor()
    cur.execute("SELECT name FROM users WHERE user_id=%s", (pid,))
    row = cur.fetchone()
    conn.close()
    patient_name = row[0] if row else f"Patient #{pid}"
    return render_template("patient_history.html",
                           records=records,
                           patient_name=patient_name,
                           patient_id=pid)

@app.route("/alerts")
@login_required
@doctor_required
def alerts():
    conn    = get_conn()
    user_id = session["user_id"]
    alerts  = db.get_high_risk_patients(conn, user_id, threshold=0.75)
    for a in alerts:
        if a.get("created_at") and not isinstance(a["created_at"], str):
            a["created_at"] = a["created_at"].strftime("%Y-%m-%d %H:%M:%S")
    conn.close()
    return render_template("alerts.html", alerts=alerts)


# ────────────────────────────────────────────────────────────
# PATIENT-SPECIFIC ROUTES
# ────────────────────────────────────────────────────────────

@app.route("/my-history")
@login_required
@patient_required
def my_history():
    conn    = get_conn()
    user_id = session["user_id"]
    records = format_records(db.get_my_records(conn, user_id))
    conn.close()
    return render_template("my_history.html", records=records)

@app.route("/link-doctor", methods=["GET", "POST"])
@login_required
@patient_required
def link_doctor():
    conn    = get_conn()
    user_id = session["user_id"]
    info    = db.get_user_info(conn, user_id)

    if request.method == "POST":
        code   = request.form["doctor_code"].strip().upper()
        status = db.link_to_doctor_by_code(conn, user_id, code)
        msgs = {
            "ok":        ("Successfully linked to your doctor!", "success"),
            "already":   ("You are already linked to this doctor.", "info"),
            "conflict":  ("You are already linked to a different doctor.", "warning"),
            "not_found": ("Doctor code not found.", "danger"),
        }
        msg, cat = msgs.get(status, ("Unknown error.", "danger"))
        flash(msg, cat)
        conn.close()
        return redirect(url_for("link_doctor"))

    conn.close()
    return render_template("link_doctor.html", info=info)


# ────────────────────────────────────────────────────────────
# ACCOUNT
# ────────────────────────────────────────────────────────────

@app.route("/account")
@login_required
def account():
    conn    = get_conn()
    user_id = session["user_id"]
    info    = db.get_user_info(conn, user_id)
    conn.close()
    return render_template("account.html", info=info)


def start_server():
    """Start Flask on a background thread — called by run.py."""
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
