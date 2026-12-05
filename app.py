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
  <title>DevicePulse</title>
  <style>
    body { background:#0b1120; color:#fff; font-family:Arial,sans-serif; padding:24px; text-align:center; }
    button { background:#2563eb; color:#fff; border:none; padding:12px 20px; border-radius:8px; cursor:pointer; font-size:16px; }
    #msg { margin-top:16px; color:#4ade80; }
  </style>
</head>
<body>
  <h1>DevicePulse</h1>
  <button id="btn">تسجيل الموافقة</button>
  <div id="msg"></div>
  <script>
    document.getElementById("btn").addEventListener("click", async () => {
      const msg = document.getElementById("msg");
      msg.textContent = "جاري التسجيل...";
      try {
        const res = await fetch("/consent", { method: "POST" });
        const data = await res.json();
        msg.textContent = data.ok ? "تم تسجيل موافقتك" : "تعذر التسجيل";
      } catch (e) {
        msg.textContent = "حدث خطأ في الاتصال";
      }
    });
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
    body { background:#0b1120; color:#fff; font-family:Arial,sans-serif; padding:24px; }
    h1 { text-align:center; margin-bottom:10px; }
    .controls { display:flex; justify-content:center; gap:12px; margin-bottom:16px; flex-wrap:wrap; }
    button { background:#2563eb; color:#fff; border:none; padding:10px 18px; border-radius:8px; cursor:pointer; font-size:15px; }
    #info { text-align:center; color:#4ade80; margin-bottom:16px; }
    table { width:100%; border-collapse:collapse; }
    th, td { border:1px solid #334155; padding:12px; text-align:center; }
    th { background:#0f172a; color:#94a3b8; }
  </style>
</head>
<body>
  <h1>الأجهزة التي وافقت</h1>
  <div class="controls">
    <button id="monitorBtn" type="button">مراقبة</button>
    <button id="autoBtn" type="button">تحديث تلقائي: يعمل (5ث)</button>
  </div>
  <div id="info">جاري التحميل...</div>
  <table>
    <thead>
      <tr><th>#</th><th>الجهاز</th><th>الوقت (UTC)</th></tr>
    </thead>
    <tbody id="rows"></tbody>
  </table>
  <script>
    let autoRefresh = true;

    async function loadConsents(isManual = false) {
      const statusEl = document.getElementById("info");
      if (isManual) {
        statusEl.textContent = "جاري المراقبة وتحديث البيانات...";
      }
      try {
        const [res, pingRes] = await Promise.all([
          fetch("/api/consents", { cache: "no-store" }),
          fetch("/ping", { cache: "no-store" })
        ]);
        const data = await res.json();
        const pingData = await pingRes.json();
        const nowTime = new Date().toLocaleTimeString("ar-EG");
        statusEl.textContent = `الحالة: ${pingData.status === "ok" ? "متصل" : "غير متصل"} | الإجمالي: ${data.count} | آخر تحديث: ${nowTime}`;

        const tbody = document.getElementById("rows");
        tbody.innerHTML = "";
        data.items.forEach((item, idx) => {
          const tr = document.createElement("tr");
          tr.innerHTML = `<td>${idx + 1}</td><td>${item.device}</td><td>${item.timestamp}</td>`;
          tbody.appendChild(tr);
        });
      } catch (err) {
        statusEl.textContent = "تعذر الاتصال بالسيرفر (قد يكون في وضع السكون)";
      }
    }

    document.getElementById("monitorBtn").addEventListener("click", async () => {
      autoRefresh = true;
      document.getElementById("autoBtn").textContent = "تحديث تلقائي: يعمل (5ث)";
      await loadConsents(true);
    });

    document.getElementById("autoBtn").addEventListener("click", () => {
      autoRefresh = !autoRefresh;
      document.getElementById("autoBtn").textContent = autoRefresh
        ? "تحديث تلقائي: يعمل (5ث)"
        : "تحديث تلقائي: متوقف";
    });

    loadConsents(false);
    setInterval(() => {
      if (autoRefresh) loadConsents(false);
    }, 5000);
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
    entry = {
        "device": request.headers.get("User-Agent", "Unknown Device"),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    CONSENTS.append(entry)
    return jsonify({"ok": True, "count": len(CONSENTS)})


@app.route("/api/consents")
def api_consents():
    return jsonify({"count": len(CONSENTS), "items": CONSENTS})


@app.route("/ping")
def ping():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
