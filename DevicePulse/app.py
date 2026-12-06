from datetime import datetime, timezone
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)
CONSENTS = []

INDEX_HTML = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>لوحة معلومات الجهاز والتحكم</title>
  <style>
    body { font-family: Arial, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 20px; }
    .card { max-width: 720px; margin: auto; background: #111827; border: 1px solid #1e293b; border-radius: 12px; padding: 20px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin: 16px 0; }
    .box { background: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 12px; }
    .label { color: #94a3b8; font-size: 13px; margin-bottom: 6px; }
    .val { font-weight: bold; font-size: 14px; word-break: break-word; }
    .actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
    button, a.btn { background: #2563eb; color: #fff; border: none; padding: 10px 14px; border-radius: 8px; cursor: pointer; text-decoration: none; font-size: 14px; }
    button.secondary { background: #334155; }
    button.danger { background: #dc2626; }
    #status { margin-top: 14px; padding: 10px; border-radius: 8px; background: #0f172a; color: #38bdf8; font-size: 13px; }
  </style>
</head>
cat << 'EOF' >> app.py
<body>
  <div class="card">
    <h2>لوحة معلومات الجهاز والاتصال</h2>
    <div class="grid">
      <div class="box"><div class="label">عنوان IP الظاهر للخادم</div><div class="val" id="ip-val">يتم الجلب عند الإرسال</div></div>
      <div class="box"><div class="label">معلومات الجهاز والمتصفح</div><div class="val" id="ua-val"></div></div>
      <div class="box"><div class="label">حالة البطارية</div><div class="val" id="bat-val">جاري الفحص...</div></div>
      <div class="box"><div class="label">حالة الصفحة</div><div class="val" id="state-val"></div></div>
      <div class="box"><div class="label">الإحداثيات (بإذنك)</div><div class="val" id="geo-val">لم يتم التحديد</div></div>
      <div class="box"><div class="label">المنصة واللغة</div><div class="val" id="lang-val"></div></div>
    </div>
    <div class="actions">
      <button onclick="sendConsent('نعم')">إرسال الموافقة والبيانات</button>
      <button class="secondary" onclick="getLocation()">تحديد الموقع (بإذن)</button>
      <button class="secondary" onclick="refreshInfo()">تحديث البيانات</button>
      <button class="danger" onclick="sendConsent('لا')">رفض / تسجيل لا</button>
      <a class="btn secondary" href="/consents">فتح لوحة الردود</a>
    </div>
    <div id="status">جاهز.</div>
  </div>
cat << 'EOF' >> app.py
  <script>
    let batteryText = "غير متاح";
    let geoText = "غير محدد";

    async function loadBattery() {
      if (navigator.getBattery) {
        try {
          const b = await navigator.getBattery();
          batteryText = Math.round(b.level * 100) + "% (" + (b.charging ? "يشحن" : "لا يشحن") + ")";
        } catch (e) { batteryText = "غير متاح"; }
      }
      document.getElementById("bat-val").textContent = batteryText;
    }

    function refreshInfo() {
      document.getElementById("ua-val").textContent = navigator.userAgent;
      document.getElementById("state-val").textContent = document.visibilityState;
      document.getElementById("lang-val").textContent = (navigator.platform || "") + " | " + (navigator.language || "");
      document.getElementById("geo-val").textContent = geoText;
      loadBattery();
    }

    function getLocation() {
      if (!navigator.geolocation) {
        document.getElementById("status").textContent = "المتصفح لا يدعم تحديد الموقع.";
        return;
      }
      document.getElementById("status").textContent = "بانتظار موافقتك على إذن الموقع...";
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          geoText = pos.coords.latitude.toFixed(5) + ", " + pos.coords.longitude.toFixed(5);
          document.getElementById("geo-val").textContent = geoText;
          document.getElementById("status").textContent = "تم تحديد الموقع بنجاح.";
        },
        (err) => {
          document.getElementById("status").textContent = "تعذر تحديد الموقع: " + err.message;
        }
      );
    }
    async function sendConsent(choice) {
      const payload = {
        choice: choice,
        battery: batteryText,
        page_state: document.visibilityState,
        location: geoText
      };
      const res = await fetch("/consent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.ip) document.getElementById("ip-val").textContent = data.ip;
      document.getElementById("status").textContent = "تم الإرسال (" + choice + ") — إجمالي السجلات: " + data.count;
    }

    refreshInfo();
  </script>
</body>
</html>
"""
CONSENTS_HTML = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>لوحة الردود</title>
  <style>
    body { font-family: Arial, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 20px; }
    .top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
    a.btn, button { background: #2563eb; color: #fff; border: none; padding: 8px 14px; border-radius: 8px; text-decoration: none; cursor: pointer; }
    button.danger { background: #dc2626; }
    table { width: 100%; border-collapse: collapse; background: #111827; }
    th, td { padding: 10px; border-bottom: 1px solid #1e293b; text-align: right; font-size: 13px; }
  </style>
</head>
<body>
  <div class="top">
    <h2>سجل الردود والبيانات ({{ items|length }})</h2>
    <div>
      <a class="btn" href="/">العودة للصفحة</a>
      <button class="danger" onclick="clearData()">مسح السجل</button>
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>الاختيار</th>
        <th>IP</th>
        <th>الجهاز</th>
        <th>البطارية</th>
        <th>حالة الصفحة</th>
        <th>الموقع</th>
        <th>الوقت (UTC)</th>
      </tr>
    </thead>
    <tbody>
      {% for item in items %}
      <tr>
        <td>{{ item.choice }}</td>
        <td>{{ item.ip }}</td>
        <td>{{ item.device }}</td>
        <td>{{ item.battery }}</td>
        <td>{{ item.page_state }}</td>
        <td>{{ item.location }}</td>
        <td>{{ item.timestamp }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  <script>
    async function clearData() {
      await fetch("/clear", { method: "POST" });
      location.reload();
    }
  </script>
</body>
</html>
"""
cat << 'EOF' >> app.py
@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/consent", methods=["POST"])
def record_consent():
    payload = request.get_json(silent=True) or {}
    choice = payload.get("choice", "نعم")
    if choice not in ("لا", "نعم"):
        choice = "نعم"
    forwarded = request.headers.get("X-Forwarded-For", "")
    client_ip = forwarded.split(",")[0].strip() if forwarded else (request.remote_addr or "غير معروف")
    entry = {
        "choice": choice,
        "ip": client_ip,
        "device": request.headers.get("User-Agent", "Unknown Device"),
        "battery": payload.get("battery", "غير متاح"),
        "page_state": payload.get("page_state", "غير معروف"),
        "location": payload.get("location", "غير محدد"),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    CONSENTS.append(entry)
    return jsonify({"ok": True, "count": len(CONSENTS), "choice": choice, "ip": client_ip})

@app.route("/consents")
def list_consents():
    return render_template_string(CONSENTS_HTML, items=list(reversed(CONSENTS)))

@app.route("/clear", methods=["POST"])
def clear_consents():
    CONSENTS.clear()
    return jsonify({"ok": True})

@app.route("/ping")
def ping():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
