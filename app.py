from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)
logs = []cat << 'EOF' >> app.py
@app.route("/")
def home():
    return """
    <html>
    <body style="background:#101827;color:white;text-align:center;font-family:Arial;padding:40px;">
        <h1>DevicePulse Monitor</h1>
        <p>هل توافق على مشاركة حالة الاتصال؟</p>
        <button onclick="approve()" style="padding:12px 24px;font-size:18px;background:#22c55e;color:white;border:none;border-radius:8px;">موافق</button>
        <p id="msg"></p>
        <script>
        function approve() {
            fetch('/consent', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({device: navigator.userAgent})
            }).then(() => {
                document.getElementById('msg').innerText = 'تم تسجيل موافقتك.';
            });
        }
        </script>
    </body>
    </html>
    """
@app.route("/consent", methods=["POST"])
def consent():
    data = request.get_json(silent=True) or {}
    logs.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "device": data.get("device", "Unknown")
    })
    return jsonify({"status": "ok"})

@app.route("/monitor")
def monitor():
    items = "".join([f"<div style='background:#1e293b;padding:12px 14px;border-radius:10px;margin-bottom:10px;text-align:right;font-size:14px;word-break:break-word;'><strong>{x['time']}</strong><br><span style='color:#cbd5e1;'>{x['device']}</span></div>" for x in logs]) or "<p style='color:#94a3b8;margin-top:24px;'>ما في موافقات للحين</p>"
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>لوحة المراقبة</title>
</head>
<body style="background:#101827;color:white;font-family:Arial,sans-serif;margin:0;padding:20px;">
  <div style="max-width:480px;margin:0 auto;text-align:center;">
    <h1 style="font-size:24px;margin-bottom:18px;">لوحة المراقبة</h1>
    {items}
  </div>
</body>
</html>"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
