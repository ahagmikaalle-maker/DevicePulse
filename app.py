from datetime import datetime, timezone
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)
CONSENTS = []

HOME_HTML = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DevicePulse Monitor</title>
  <style>
    body { background:#060b19; color:#fff; font-family:Arial,sans-serif; text-align:center; padding:60px 20px; }
    h1 { color:#38bdf8; font-size:32px; margin-bottom:14px; }
    p { color:#cbd5e1; font-size:18px; margin-bottom:28px; }
    button { background:#16a34a; color:#fff; border:none; padding:14px 34px; font-size:18px; border-radius:10px; cursor:pointer; }
    .msg { margin-top:22px; color:#4ade80; font-size:18px; font-weight:bold; }
  </style>
</head>
<body>
  <h1>DevicePulse Monitor</h1>
  <p>هل توافق على مشاركة حالة الاتصال؟</p>
  <button onclick="sendConsent()">موافقة</button>
  <div class="msg" id="msg"></div>
  <script>
    async function sendConsent() {
      const msg = document.getElementById("msg");
      msg.textContent = "جاري التسجيل...";
      try {
        const res = await fetch("/consent", { method: "POST" });
        const data = await res.json();
        msg.textContent = data.ok ? "تم تسجيل موافقتك" : "تعذر التسجيل";
      } catch (e) {
        msg.textContent = "حدث خطأ في الاتصال";
      }
    }
  </script>
</body>
</html>"""

CONSENTS_HTML = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>سجل الموافقات - DevicePulse</title>
  <style>
    body { background:#0b1120; color:#fff; font-family:Arial,sans-serif; padding:25px; }
    h1 { text-align:center; margin-bottom:10px; }
    #info { text-align:center; color:#4ade80; margin:15px 0; font-size:18px; }
    table { width:100%; border-collapse:collapse; background:#1e293b; }
    th, td { border:1px solid #334155; padding:12px; text-align:right; word-break:break-word; }
    th { background:#0f172a; color:#94a3b8; }
  </style>
</head>
<body>
  <h1>الأجهزة التي وافقت</h1>
  <div id="info">جاري التحميل...</div>
  <table>
    <thead><tr><th>#</th><th>الجهاز</th><th>الوقت (UTC)</th></tr></thead>
    <tbody id="rows"></tbody>
  </table><script>
    async function loadData() {
      const info = document.getElementById("info");
      const rows = document.getElementById("rows");
      try {
        const res = await fetch("/api/consents", { cache: "no-store" });
        const data = await res.json();
        const list = (data.consents || []).slice().reverse();
        info.textContent = "عدد الموافقات: " + list.length;
        rows.innerHTML = list.length
          ? list.map((x, i) => `<tr><td>${i + 1}</td><td>${x.device || "unknown"}</td><td>${x.timestamp || ""}</td></tr>`).join("")
          : "<tr><td colspan='3' style='text-align:center;'>لا توجد موافقات مسجلة حالياً</td></tr>";
      } catch (e) {
        info.textContent = "خطأ في جلب البيانات: " + e.message;
      }
    }
    loadData();
    setInterval(loadData, 5000);
  </script>
</body>
</html>"""@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

@app.route("/")
def index():
    return render_template_string(HOME_HTML)

@app.route("/consent", methods=["POST"])
def consent():
    ua = request.headers.get("User-Agent", "unknown")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    CONSENTS.append({"device": ua, "timestamp": ts})
    return jsonify({"ok": True, "count": len(CONSENTS)})

@app.route("/api/consents")
def api_consents():
    return jsonify({"count": len(CONSENTS), "consents": CONSENTS})

@app.route("/consents")
def consents_page():
    return render_template_string(CONSENTS_HTML)

@app.route("/ping")
def ping():
    return jsonify({"ping": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
# sync 215739
