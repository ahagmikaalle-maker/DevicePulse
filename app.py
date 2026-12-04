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
    items = "".join([f"<li>{x['time']} - {x['device']}</li>" for x in logs]) or "<li>ما في موافقات للحين</li>"
    return f"""
    <html>
    <body style="background:#101827;color:white;text-align:center;font-family:Arial;padding:40px;">
        <h1>لوحة المراقبة</h1>
        <ul>{items}</ul>
    </body>
    </html>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
