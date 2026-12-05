import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request, Response

app = Flask(__name__)
CONSENTS = []

CONSENT_PAGE_HTML = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>طلب إذن - DevicePulse</title>
  <style>
    body { background:#0b1120; color:#fff; font-family:Arial,sans-serif; padding:24px; text-align:center; }
    .box { max-width:420px; margin:40px auto; background:#111827; padding:24px; border-radius:12px; border:1px solid #334155; }
    .actions { display:flex; justify-content:center; gap:12px; margin-top:20px; }
    button { border:none; padding:12px 24px; border-radius:8px; cursor:pointer; font-size:16px; color:#fff; }
    .yes { background:#16a34a; }
    .no { background:#dc2626; }
    #msg { margin-top:18px; color:#4ade80; font-size:15px; }
  </style>
</head>
<body>
  <div class="box">
    <h2>طلب موافقة</h2>
    <p>هل توافق على تسجيل ردك وحالة جهازك؟</p>
    <div class="actions">
      <button class="yes" type="button" onclick="sendChoice('نعم')">نعم</button>
      <button class="no" type="button" onclick="sendChoice('لا')">لا</button>
    </div>
    <div id="msg"></div>
  </div>
  <script>
    async function sendChoice(choice) {
      const msg = document.getElementById("msg");
      msg.textContent = "جاري إرسال الرد...";
      try {
        const res = await fetch("/consent", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ choice })
        });
        const data = await res.json();
        msg.textContent = data.ok ? ("تم إرسال ردك: " + choice) : "تعذر إرسال الرد";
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
  <title>لوحة المراقبة - DevicePulse</title>
  <style>
    body { background:#0b1120; color:#fff; font-family:Arial,sans-serif; padding:24px; }
    h1 { text-align:center; margin-bottom:10px; }
    .controls { display:flex; justify-content:center; gap:12px; margin-bottom:16px; flex-wrap:wrap; }
    button { background:#2563eb; color:#fff; border:none; padding:10px 18px; border-radius:8px; cursor:pointer; font-size:15px; }
    .active-btn { background:#16a34a; }
    #info { text-align:center; color:#4ade80; margin-bottom:16px; }
    table { width:100%; border-collapse:collapse; }
    th, td { border:1px solid #334155; padding:12px; text-align:center; }
    th { background:#0f172a; color:#94a3b8; }
    .new-row { background:#14532d; transition:background 0.6s ease; }
  </style>
</head>
<body>
  <h1>لوحة المراقبة والردود</h1>
  <div class="controls">
    <button id="monitorBtn" type="button">مراقبة</button>
    <button id="autoBtn" type="button">تحديث تلقائي: يعمل (3ث)</button>
  </div>
  <div id="info">جاري التحميل...</div>
  <table>
    <thead>
      <tr><th>#</th><th>الرد</th><th>الجهاز</th><th>الوقت (UTC)</th></tr>
    </thead>
    <tbody id="rows"></tbody>
  </table>
  <script>
    let autoRefresh = true, monitoringActive = false, lastCount = 0;

    function beep() {
      try {
        const c = new (window.AudioContext || window.webkitAudioContext)();
        const o = c.createOscillator(), g = c.createGain();
        o.frequency.value = 740; g.gain.value = 0.08;
        o.connect(g); g.connect(c.destination);
        o.start(); o.stop(c.currentTime + 0.18);
      } catch (e) {}
    }

    async function loadConsents(manual = false) {
      const info = document.getElementById("info");
      if (manual) info.textContent = "جاري الفحص...";
      try {
        const [r, p] = await Promise.all([fetch("/api/consents", { cache: "no-store" }), fetch("/ping", { cache: "no-store" })]);
        const d = await r.json(), ping = await p.json();
        const isNew = d.count > lastCount;
        if (isNew && monitoringActive && lastCount > 0) beep();
        lastCount = d.count;
        info.textContent = `${monitoringActive ? "مراقبة: نشط" : "مراقبة: متوقف"} | السيرفر: ${ping.status === "ok" ? "متصل" : "مفصول"} | الإجمالي: ${d.count} | ${new Date().toLocaleTimeString("ar-EG")}`;
        document.getElementById("rows").innerHTML = d.items.map((x, i) =>
          `<tr class="${isNew && i === d.items.length - 1 ? "new-row" : ""}"><td>${i + 1}</td><td>${x.choice}</td><td>${x.device}</td><td>${x.timestamp}</td></tr>`
        ).join("");
      } catch { info.textContent = "تعذر الاتصال بالسيرفر"; }
    }
    document.getElementById("monitorBtn").onclick = async () => {
      monitoringActive = !monitoringActive; autoRefresh = true;
      const b = document.getElementById("monitorBtn");
      b.textContent = monitoringActive ? "إيقاف المراقبة" : "مراقبة";
      b.className = monitoringActive ? "active-btn" : "";
      document.getElementById("autoBtn").textContent = "تحديث تلقائي: يعمل (3ث)";
      await loadConsents(true);
    };

    document.getElementById("autoBtn").onclick = () => {
      autoRefresh = !autoRefresh;
      document.getElementById("autoBtn").textContent = autoRefresh ? "تحديث تلقائي: يعمل (3ث)" : "تحديث تلقائي: متوقف";
    };

    loadConsents();
    setInterval(() => autoRefresh && loadConsents(), 3000);
  </script>
</body>
</html>"""
@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/")
def home():
    return Response(CONSENT_PAGE_HTML, mimetype="text/html; charset=utf-8")


@app.route("/consents")
def consents_page():
    return Response(CONSENTS_HTML, mimetype="text/html; charset=utf-8")


@app.route("/consent", methods=["POST"])
def record_consent():
    payload = request.get_json(silent=True) or {}
    choice = payload.get("choice", "نعم")
    if choice not in ("نعم", "لا"):
        choice = "نعم"
    entry = {
        "choice": choice,
        "device": request.headers.get("User-Agent", "Unknown Device"),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    CONSENTS.append(entry)
    return jsonify({"ok": True, "count": len(CONSENTS), "choice": choice})


@app.route("/api/consents")
def api_consents():
    return jsonify({"count": len(CONSENTS), "items": CONSENTS})


@app.route("/ping")
def ping():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
