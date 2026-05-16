# ============================================================
# report.py
# Handles all HTML report generation logic:
#   - Clinical interpretation helpers (BP, cholesterol, HR, etc.)
#   - Recommendation engine
#   - Full HTML report builder
# ============================================================

from datetime import datetime


# ------------------------------------------------------------
# RISK & VITAL INTERPRETATION HELPERS
# ------------------------------------------------------------

def get_risk_level(probability):
    if probability >= 0.75:
        return "Critical", "#c0392b"
    elif probability >= 0.50:
        return "High", "#e67e22"
    elif probability >= 0.25:
        return "Moderate", "#f39c12"
    else:
        return "Low", "#27ae60"


def interpret_bp(trestbps):
    if trestbps < 120:
        return "Normal", "green"
    elif trestbps < 130:
        return "Elevated", "orange"
    elif trestbps < 140:
        return "High Stage 1", "orange"
    else:
        return "High Stage 2", "red"


def interpret_chol(chol):
    if chol < 200:
        return "Desirable", "green"
    elif chol < 240:
        return "Borderline High", "orange"
    else:
        return "High", "red"


def interpret_hr(thalch, age):
    max_expected = 220 - age
    ratio = thalch / max_expected
    if ratio >= 0.85:
        return "Good", "green"
    elif ratio >= 0.65:
        return "Moderate", "orange"
    else:
        return "Low", "red"


def interpret_chest_pain(cp):
    return {
        0: "Typical Angina",
        1: "Atypical Angina",
        2: "Non-Anginal Pain",
        3: "Asymptomatic"
    }.get(cp, "Unknown")


def interpret_restecg(restecg):
    return {
        0: "Normal",
        1: "ST-T Wave Abnormality",
        2: "Left Ventricular Hypertrophy"
    }.get(restecg, "Unknown")


def interpret_oldpeak(oldpeak):
    if oldpeak == 0:
        return "None", "green"
    elif oldpeak < 1:
        return "Minimal", "green"
    elif oldpeak < 2:
        return "Borderline", "orange"
    else:
        return "Significant", "red"


# ------------------------------------------------------------
# RECOMMENDATION ENGINE
# ------------------------------------------------------------

def get_recommendations(prediction, chol, trestbps, fbs, exang, ecg_condition, oldpeak):
    """
    Return (urgency_list, recommendations_list) based on patient data.
    """
    urgency = []
    recommendations = []

    if prediction == 1:
        urgency.append("🚨 Consult a cardiologist immediately — do not delay.")
        urgency.append("🚨 Avoid all strenuous physical activity until cleared by a doctor.")

    if ecg_condition in ["Myocardial Infarction Patients", "History of MI"]:
        urgency.append("🚨 ECG indicates signs of myocardial infarction. Immediate cardiology follow-up required.")
    elif ecg_condition == "abnormal heartbeat":
        recommendations.append("💓 Abnormal heartbeat detected. A Holter monitor or stress test may be recommended.")

    if chol >= 240:
        recommendations.append("💊 High cholesterol detected. Discuss statin therapy with your doctor.")
        recommendations.append("🥗 Follow a low-fat, high-fiber diet. Avoid trans fats and processed foods.")
    elif chol >= 200:
        recommendations.append("🥗 Borderline cholesterol — reduce saturated fats and increase omega-3 intake (fish, flaxseed).")

    if trestbps >= 140:
        recommendations.append("💊 High blood pressure detected. Monitor daily and consult your doctor.")
        recommendations.append("🧂 Reduce sodium intake to less than 2,300 mg/day.")
    elif trestbps >= 130:
        recommendations.append("🧂 Slightly elevated blood pressure — limit salt, alcohol, and caffeine.")

    if fbs == 1:
        recommendations.append("🩸 High fasting blood sugar detected. Consider a full diabetes screening (HbA1c test).")
        recommendations.append("🍬 Reduce refined sugar, white rice, and processed carbohydrates in your diet.")

    if exang == 1:
        recommendations.append("🏃 Exercise-induced chest pain reported. Avoid intense exercise without medical supervision.")

    if oldpeak >= 2:
        recommendations.append("📉 Significant ST depression noted. This may indicate reduced blood flow to the heart.")

    # General lifestyle recommendations always included
    recommendations += [
        "🚭 If you smoke, quit immediately — smoking doubles the risk of heart disease.",
        "🏋️ Aim for 30 minutes of moderate exercise (brisk walking, swimming) at least 5 days per week.",
        "😴 Ensure 7–8 hours of quality sleep per night to support heart health.",
        "🧘 Practice stress management techniques: meditation, yoga, or deep breathing exercises.",
        "🔁 Schedule a follow-up cardiac evaluation within the next 3–6 months.",
        "💧 Stay well hydrated — drink at least 8 glasses of water per day.",
        "🫀 Monitor your heart rate and blood pressure regularly at home if possible.",
    ]

    return urgency, recommendations


# ------------------------------------------------------------
# HTML REPORT BUILDER
# ------------------------------------------------------------

def _badge_class(color):
    return {"green": "badge-green", "orange": "badge-orange", "red": "badge-red"}.get(color, "badge-green")


def _css_color_var(color):
    return {"red": "var(--red)", "orange": "var(--orange)"}.get(color, "var(--green)")



def generate_html_report(data):
    """
    Build and return a full HTML report string from a patient data dict.

    Expected keys in `data`:
        patient_id, age, sex, cp, trestbps, chol, fbs, restecg,
        thalch, exang, oldpeak, ecg_condition, prediction, probability
    """
    
    risk_level, risk_color    = get_risk_level(data["probability"])
    bp_status,  bp_color      = interpret_bp(data["trestbps"])
    chol_status, chol_color   = interpret_chol(data["chol"])
    hr_status,  hr_color      = interpret_hr(data["thalch"], data["age"])
    op_status,  op_color      = interpret_oldpeak(data["oldpeak"])
    urgency, recommendations  = get_recommendations(
        data["prediction"], data["chol"], data["trestbps"],
        data["fbs"], data["exang"], data["ecg_condition"], data["oldpeak"]
    )

    prob_percent = round(data["probability"] * 100, 1)
    result_text  = "HIGH RISK" if data["prediction"] == 1 else "LOW RISK"
    result_icon  = "⚠️" if data["prediction"] == 1 else "✅"
    report_date  = datetime.now().strftime("%B %d, %Y  %I:%M %p")

    urgency_html = "".join([f'<div class="urgency-item">{u}</div>' for u in urgency])
    rec_html     = "".join([f'<div class="rec-item">{r}</div>' for r in recommendations])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Cardiac Health Report</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500;9..40,600&display=swap');

  :root {{
    --bg:      #f4f1ec;
    --card:    #ffffff;
    --text:    #1c1c2e;
    --muted:   #6b7280;
    --border:  #e2ddd6;
    --accent:  #1e3a5f;
    --red:     #c0392b;
    --orange:  #e67e22;
    --green:   #27ae60;
  }}

  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:'DM Sans',sans-serif; background:var(--bg); color:var(--text); padding:36px 16px; }}
  .wrap {{ max-width:880px; margin:0 auto; box-shadow:0 8px 40px rgba(0,0,0,0.10); border-radius:18px; overflow:hidden; }}

  .header {{ background:var(--accent); color:#fff; padding:36px 48px; display:flex; justify-content:space-between; align-items:center; }}
  .header h1 {{ font-family:'DM Serif Display',serif; font-size:1.9rem; font-weight:400; }}
  .header .sub {{ font-size:0.78rem; opacity:0.65; text-transform:uppercase; letter-spacing:1.2px; margin-bottom:6px; }}
  .header .meta {{ text-align:right; font-size:0.82rem; opacity:0.75; line-height:2; }}

  .banner {{ background:{risk_color}; color:#fff; padding:26px 48px; display:flex; justify-content:space-between; align-items:center; }}
  .banner .rlabel {{ font-family:'DM Serif Display',serif; font-size:2rem; }}
  .banner .rsub   {{ font-size:0.8rem; opacity:0.85; margin-top:4px; }}
  .banner .pval   {{ font-size:3rem; font-weight:700; line-height:1; text-align:right; }}
  .banner .plabel {{ font-size:0.72rem; opacity:0.85; text-transform:uppercase; letter-spacing:1px; text-align:right; }}

  .bar-wrap  {{ background:#fff; padding:18px 48px; border-bottom:1px solid var(--border); }}
  .bar-track {{ background:#e5e5e5; border-radius:99px; height:10px; overflow:hidden; }}
  .bar-fill  {{ height:100%; width:{prob_percent}%; background:{risk_color}; border-radius:99px; }}
  .bar-lbls  {{ display:flex; justify-content:space-between; font-size:0.7rem; color:var(--muted); margin-top:5px; }}

  .section   {{ background:var(--card); padding:30px 48px; border-bottom:1px solid var(--border); }}
  .sec-title {{ font-family:'DM Serif Display',serif; font-size:1.15rem; font-weight:400; color:var(--accent); margin-bottom:18px; padding-bottom:10px; border-bottom:2px solid var(--border); }}

  .grid-3 {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; }}
  .grid-2 {{ display:grid; grid-template-columns:repeat(2,1fr); gap:14px; }}

  .card {{ background:var(--bg); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
  .card .lbl {{ font-size:0.7rem; text-transform:uppercase; letter-spacing:0.8px; color:var(--muted); margin-bottom:4px; }}
  .card .val {{ font-size:1.05rem; font-weight:600; }}
  .card .sub {{ font-size:0.76rem; color:var(--muted); margin-top:2px; }}

  .vital {{ background:var(--bg); border:1px solid var(--border); border-radius:10px; padding:16px; }}
  .vital .vlbl  {{ font-size:0.7rem; text-transform:uppercase; letter-spacing:0.8px; color:var(--muted); margin-bottom:8px; }}
  .vital .vval  {{ font-size:1.7rem; font-weight:700; line-height:1; margin-bottom:2px; }}
  .vital .vunit {{ font-size:0.76rem; color:var(--muted); margin-bottom:8px; }}

  .badge        {{ display:inline-block; padding:3px 10px; border-radius:99px; font-size:0.7rem; font-weight:600; text-transform:uppercase; letter-spacing:0.4px; }}
  .badge-green  {{ background:#d4edda; color:#155724; }}
  .badge-orange {{ background:#fff3cd; color:#856404; }}
  .badge-red    {{ background:#f8d7da; color:#721c24; }}

  .ecg-block {{ display:flex; align-items:center; gap:18px; background:var(--bg); border:1px solid var(--border); border-radius:12px; padding:20px 24px; }}
  .ecg-block .icon {{ font-size:2.4rem; }}
  .ecg-block .cond {{ font-size:1.2rem; font-weight:600; color:var(--accent); }}
  .ecg-block .note {{ font-size:0.8rem; color:var(--muted); margin-top:4px; }}

  .urgency-box  {{ background:#fff5f5; border:1.5px solid #feb2b2; border-radius:10px; padding:16px 20px; margin-bottom:16px; }}
  .urgency-item {{ font-size:0.88rem; font-weight:500; color:#c53030; padding:4px 0; line-height:1.5; }}

  .rec-item {{ font-size:0.86rem; padding:10px 14px; border-radius:8px; background:var(--bg); border:1px solid var(--border); margin-bottom:8px; line-height:1.55; }}

  .info-box {{ background:#eef4ff; border:1px solid #c3d8f8; border-radius:10px; padding:16px 20px; margin-bottom:10px; }}
  .info-box .ib-title {{ font-size:0.8rem; font-weight:600; color:#1e3a5f; margin-bottom:6px; text-transform:uppercase; letter-spacing:0.5px; }}
  .info-box .ib-text  {{ font-size:0.83rem; color:#374151; line-height:1.6; }}

  .disclaimer {{ background:#fffbeb; border:1px solid #fcd34d; border-radius:10px; padding:14px 20px; font-size:0.79rem; color:#78350f; line-height:1.6; }}

  .footer {{ background:var(--accent); color:#fff; padding:18px 48px; display:flex; justify-content:space-between; align-items:center; font-size:0.76rem; opacity:0.9; }}
  .action-bar {{
    background: white;
    padding: 15px 48px;
    display: flex;
    justify-content:space-between;
    border-bottom: 1px solid #ddd;
    position: sticky;
    top: 0;
    z-index: 100;
  }}
  .action-bar button {{
    padding: 8px 16px;
    cursor: pointer;
    border-radius: 4px;
    border: none;
    font-size: 0.95rem;
  }}
  .action-bar button.print-btn {{
    background: #1e3a5f;
    color: white;
  }}
  .action-bar button.danger-btn {{
    background: #ef4444;
    color: white;
  }}
  .action-bar button + button {{
    margin-left: 10px;
  }}
  .no-print {{ display: block; }}
  @media print {{ body {{ background:#fff; padding:0; }} .wrap {{ box-shadow:none; border-radius:0; }} .no-print {{ display: none !important; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="action-bar no-print">
    <button class="print-btn" onclick="window.print()">🖨️ Print / Save PDF</button>
    <button class="danger-btn" onclick="window.close()">✕ Close Window</button>
  </div>

  <div class="header">
    <div>
      <div class="sub">Cardiac Health Assessment</div>
      <h1>Heart Disease Report</h1>
    </div>
    <div class="meta">
      <div>Report Date</div>
      <div><strong>{report_date}</strong></div>
      <div style="margin-top:6px;">Patient ID</div>
      <div><strong>#{data['patient_id']}</strong></div>
    </div>
  </div>

  <div class="banner">
    <div>
      <div style="font-size:0.72rem;opacity:0.8;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;">Overall Assessment</div>
      <div class="rlabel">{result_icon} {result_text}</div>
      <div class="rsub">Risk Level: <strong>{risk_level}</strong></div>
    </div>
    <div>
      <div class="pval">{prob_percent}%</div>
      <div class="plabel">Heart Disease Probability</div>
    </div>
  </div>

  <div class="bar-wrap">
    <div class="bar-track"><div class="bar-fill"></div></div>
    <div class="bar-lbls">
      <span>0% — None</span><span>25% — Low</span><span>50% — Moderate</span><span>75% — High</span><span>100% — Critical</span>
    </div>
  </div>

  <div class="section">
    <div class="sec-title">Patient Information</div>
    <div class="grid-3">
      <div class="card"><div class="lbl">Age</div><div class="val">{data['age']} years</div></div>
      <div class="card"><div class="lbl">Sex</div><div class="val">{"Male" if data['sex']==1 else "Female"}</div></div>
      <div class="card"><div class="lbl">Chest Pain Type</div><div class="val" style="font-size:0.95rem;">{interpret_chest_pain(data['cp'])}</div><div class="sub">Type {data['cp']}</div></div>
      <div class="card"><div class="lbl">Exercise Induced Angina</div><div class="val">{"Yes ⚠️" if data['exang']==1 else "No ✅"}</div></div>
      <div class="card"><div class="lbl">Fasting Blood Sugar</div><div class="val">{"High &gt;120 mg/dl ⚠️" if data['fbs']==1 else "Normal ✅"}</div></div>
      <div class="card"><div class="lbl">Resting ECG</div><div class="val" style="font-size:0.9rem;">{interpret_restecg(data['restecg'])}</div></div>
    </div>
  </div>

  <div class="section">
    <div class="sec-title">Vital Indicators</div>
    <div class="grid-3">
      <div class="vital">
        <div class="vlbl">Blood Pressure</div>
        <div class="vval" style="color:{_css_color_var(bp_color)};">{data['trestbps']}</div>
        <div class="vunit">mmHg (Resting)</div>
        <span class="badge {_badge_class(bp_color)}">{bp_status}</span>
      </div>
      <div class="vital">
        <div class="vlbl">Cholesterol</div>
        <div class="vval" style="color:{_css_color_var(chol_color)};">{data['chol']}</div>
        <div class="vunit">mg/dL</div>
        <span class="badge {_badge_class(chol_color)}">{chol_status}</span>
      </div>
      <div class="vital">
        <div class="vlbl">Max Heart Rate</div>
        <div class="vval" style="color:{_css_color_var(hr_color)};">{data['thalch']}</div>
        <div class="vunit">bpm</div>
        <span class="badge {_badge_class(hr_color)}">{hr_status}</span>
      </div>
      <div class="vital">
        <div class="vlbl">ST Depression (Oldpeak)</div>
        <div class="vval" style="color:{_css_color_var(op_color)};">{data['oldpeak']}</div>
        <div class="vunit">mm</div>
        <span class="badge {_badge_class(op_color)}">{op_status}</span>
      </div>
      <div class="vital">
        <div class="vlbl">Risk Probability</div>
        <div class="vval" style="color:{risk_color};">{prob_percent}%</div>
        <div class="vunit">AI Model Score</div>
        <span class="badge {'badge-red' if data['probability']>=0.5 else 'badge-orange' if data['probability']>=0.25 else 'badge-green'}">{risk_level}</span>
      </div>
      <div class="vital">
        <div class="vlbl">ECG Classification</div>
        <div class="vval" style="font-size:0.85rem;margin-top:4px;line-height:1.3;">{data['ecg_condition']}</div>
        <div class="vunit">ResNet50 Result</div>
        <span class="badge {'badge-green' if data['ecg_condition']=='Normal Person' else 'badge-red'}">{"Normal" if data['ecg_condition']=='Normal Person' else "Abnormal"}</span>
      </div>
    </div>
  </div>

  <div class="section">
    <div class="sec-title">ECG Image Analysis</div>
    <div class="ecg-block">
      <div class="icon">💓</div>
      <div>
        <div class="cond">{data['ecg_condition']}</div>
        <div class="note">Classified by ResNet50 deep learning model trained on 12-lead ECG images</div>
      </div>
    </div>
  </div>

  <div class="section">
    <div class="sec-title">Understanding Your Results</div>
    <div class="grid-2">
      <div class="info-box"><div class="ib-title">🩸 Blood Pressure</div><div class="ib-text">Normal is below 120 mmHg. 130–139 is Stage 1 hypertension. 140+ is Stage 2 and requires medical attention.</div></div>
      <div class="info-box"><div class="ib-title">🧪 Cholesterol</div><div class="ib-text">Below 200 mg/dL is desirable. 200–239 is borderline high. 240+ significantly increases the risk of heart attack.</div></div>
      <div class="info-box"><div class="ib-title">💓 Max Heart Rate</div><div class="ib-text">Target during exercise is 50–85% of your maximum (220 − age). A very low rate during stress may indicate poor heart function.</div></div>
      <div class="info-box"><div class="ib-title">📉 ST Depression (Oldpeak)</div><div class="ib-text">ST depression on ECG may indicate reduced blood flow to the heart muscle. Values above 2mm are clinically significant.</div></div>
      <div class="info-box"><div class="ib-title">🫀 Exercise Angina</div><div class="ib-text">Chest pain or discomfort during exercise can indicate coronary artery disease and should be evaluated by a cardiologist.</div></div>
      <div class="info-box"><div class="ib-title">🩺 ECG Classification</div><div class="ib-text">The ECG image was analyzed by an AI model. Myocardial Infarction or abnormal heartbeat results need immediate follow-up.</div></div>
    </div>
  </div>

  <div class="section">
    <div class="sec-title">Clinical Recommendations</div>
    {f'<div class="urgency-box">{urgency_html}</div>' if urgency else ''}
    {rec_html}
  </div>

  <div class="section">
    <div class="sec-title">Suggested Next Steps</div>
    <div class="grid-2">
      <div class="card"><div class="lbl">🏥 Specialist</div><div class="val" style="font-size:0.95rem;">Cardiologist Consultation</div><div class="sub">{"Within 24–48 hours" if data['prediction']==1 else "Within 1–3 months"}</div></div>
      <div class="card"><div class="lbl">🧪 Recommended Tests</div><div class="val" style="font-size:0.88rem;">Lipid Panel, HbA1c, Stress Test</div><div class="sub">{"Urgent" if data['prediction']==1 else "Routine"}</div></div>
      <div class="card"><div class="lbl">📅 Follow-up</div><div class="val" style="font-size:0.95rem;">{"3 months" if data['prediction']==1 else "6 months"}</div><div class="sub">Cardiac re-evaluation interval</div></div>
      <div class="card"><div class="lbl">📱 Home Monitoring</div><div class="val" style="font-size:0.88rem;">BP + Heart Rate Daily</div><div class="sub">Use a digital BP monitor at home</div></div>
    </div>
  </div>

  <div class="section">
    <div class="disclaimer">
      ⚠️ <strong>Medical Disclaimer:</strong> This report is generated by an AI-assisted diagnostic tool for informational purposes only.
      It does not replace professional medical advice, diagnosis, or treatment.
      Always consult a qualified cardiologist or licensed healthcare provider before making any medical decisions.
    </div>
  </div>

  <div class="footer">
    <div>Heart Disease AI System &nbsp;|&nbsp; ResNet50 + ML Classification</div>
    <div>{report_date}</div>
  </div>

</div>
</body>
</html>"""
    return html