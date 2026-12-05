from datetime import datetime, timezone
import os
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

CONSENTS = []
INDEX_HTML = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>تأكيد الموافقة</title>
  <style>
    body { font-family: Arial, sans-serif; background:#0b1120; color:#f8fafc; display:flex; align-items:center; justify-content:center; min-height:100vh; margin:0; }
    .card { background:#111827; border:1px solid #334155; border-radius:14px; padding:28px; max-width:420px; width:90%; text-align:center; }
    button { padding:12px 22px; margin:8px; border:none; border-radius:8px; font-size:16px; cursor:pointer; }
    .yes { background:#16a34a; color:#fff; }
    .no { background:#dc2626; color:#fff; }
    #msg { margin-top:16px; color:#38bdf8; min-height:24px; }
  </style>
</head>
"""
INDEX_HTML += """
<body>
  <div class="card">
    <h2>هل توافق على المتابعة؟</h2>
    <p style="color:#94a3b8;">سيتم تسجيل ردك وبيانات الاتصال المتاحة عبر المتصفح.</p>
    <button class="yes" onclick="sendChoice('نعم')">نعم</button>
    <button class="no" onclick="sendChoice('لا')">لا</button>
    <div id="msg"></div>
  </div>

  <script>
    async function getBatteryInfo() {
      if (navigator.getBattery) {
        try {
          const b = await navigator.getBattery();
          return `${Math.round(b.level * 100)}% (${b.charging ? "يشحن" : "بطارية"})`;
        } catch (e) {}
      }
      return "غير متاح";
    }

    async function sendChoice(choice) {
      const battery = await getBatteryInfo();
      const page_state = document.visibilityState;
      const res = await fetch("/consent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ choice, battery, page_state })
      });
      const data = await res.json();
      if (data.ok) {
        document.getElementById("msg").textContent = `تم إرسال ردك (${choice}) بنجاح.`;
      }
    }
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)
  @app.route("/consent", methods=["POST"])
def record_consent():
    payload = request.get_json(silent=True) or {}
    choice = payload.get("choice", "نعم")
    if choice not in ("نعم", "لا"):
        choice = "نعم"

    forwarded = request.headers.get("X-Forwarded-For", "")
    client_ip = forwarded.split(",")[0].strip() if forwarded else (request.remote_addr or "غير متاح")

    entry = {
        "choice": choice,
        "ip": client_ip,
        "device": request.headers.get("User-Agent", "Unknown Device"),
        "battery": payload.get("battery", "غير متاح"),
        "page_state": payload.get("page_state", "غير معروف"),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    CONSENTS.append(entry)
    return jsonify({"ok": True, "count": len(CONSENTS), "choice": choice, "ip": client_ip})
  CONSENTS_HTML = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>لوحة الردود</title>
  <style>
    body { font-family: Arial, sans-serif; background:#0b1120; color:#f8fafc; margin:0; padding:24px; }
    .top-bar { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:16px; }
    .btn { background:#2563eb; color:#fff; border:none; padding:10px 16px; border-radius:8px; cursor:pointer; }
    table { width:100%; border-collapse:collapse; background:#111827; border-radius:10px; overflow:hidden; }
    th, td { padding:12px; border-bottom:1px solid #1e293b; text-align:right; font-size:14px; }
    th { background:#1e293b; color:#93c5fd; }
    .flash { animation: pulse 1.4s ease; background:#14532d !important; }
    @keyframes pulse { 0% { opacity:0.4; } 100% { opacity:1; } }
    #monitorBox { margin-top:20px; background:#0f172a; border:1px solid #334155; border-radius:12px; padding:18px; }
  </style>
</head>
<body>
  <div class="top-bar">
    <div>
      <h2 style="margin:0;">لوحة المتابعة</h2>
      <div id="summary" style="color:#94a3b8; margin-top:6px;">الإجمالي: 0 | آخر تحديث: -</div>
    </div>
    <button class="btn" id="alertToggle" onclick="toggleAlerts()">التنبيه الصوتي: مفعّل</button>
  </div>

  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>الرد</th>
        <th>IP الشبكة</th>
        <th>الجهاز / المتصفح</th>
        <th>الحالة</th>
        <th>البطارية</th>
        <th>الوقت (UTC)</th>
      </tr>
    </thead>
    <tbody id="rows"></tbody>
  </table>

  <div id="monitorBox">
    <h3 style="margin-top:0; color:#38bdf8;">شاشة عرض آخر اتصال</h3>
    <div id="monitorDetails" style="line-height:2; color:#e2e8f0;">بانتظار وصول رد...</div>
  </div>
"""
CONSENTS_HTML += """
  <script>
    let lastCount = 0;
    let alertsEnabled = true;

    function toggleAlerts() {
      alertsEnabled = !alertsEnabled;
      document.getElementById("alertToggle").textContent = `التنبيه الصوتي: ${alertsEnabled ? "مفعّل" : "متوقف"}`;
    }

    function playBeep() {
      if (!alertsEnabled) return;
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        osc.type = "sine";
        osc.frequency.setValueAtTime(740, ctx.currentTime);
        osc.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.18);
      } catch (e) {}
    }

    async function refreshBoard() {
      try {
        const res = await fetch("/api/consents", { cache: "no-store" });
        const data = await res.json();
        const items = data.items || [];
        const tbody = document.getElementById("rows");

        const isNew = items.length > lastCount;
        if (isNew && lastCount > 0) {
          playBeep();
        }
        lastCount = items.length;

        tbody.innerHTML = items.map((item, idx) => `
          <tr class="${isNew && idx === items.length - 1 ? "flash" : ""}">
            <td>${idx + 1}</td>
            <td><b>${item.choice}</b></td>
            <td>${item.ip || "غير متاح"}</td>
            <td>${item.device}</td>
            <td>${item.page_state}</td>
            <td>${item.battery}</td>
            <td>${item.timestamp}</td>
          </tr>
        `).join("");
"""
CONSENTS_HTML += """
        const lastTime = items.length ? items[items.length - 1].timestamp : "-";
        document.getElementById("summary").textContent = `الإجمالي: ${items.length} | آخر تحديث: ${lastTime}`;

        if (items.length) {
          const last = items[items.length - 1];
          document.getElementById("monitorDetails").innerHTML = `
            <div><b>الرد:</b> ${last.choice}</div>
            <div><b>IP الشبكة:</b> ${last.ip || "غير متاح"}</div>
            <div><b>الجهاز / المتصفح:</b> ${last.device}</div>
            <div><b>حالة الصفحة:</b> ${last.page_state}</div>
            <div><b>البطارية:</b> ${last.battery}</div>
            <div><b>الوقت (UTC):</b> ${last.timestamp}</div>
          `;
        }
      } catch (e) {}
    }

    refreshBoard();
    setInterval(refreshBoard, 3000);
  </script>
</body>
</html>
"""
@app.route("/consents")
def consents_page():
    return render_template_string(CONSENTS_HTML)

@app.route("/api/consents")
def api_consents():
    return jsonify({"count": len(CONSENTS), "items": CONSENTS})

@app.route("/ping")
def ping():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
