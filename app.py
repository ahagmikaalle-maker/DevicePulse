import os
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/")
def home():
    return """
<html>
<body style="background:#101827;color:white;text-align:center;font-family:Arial;padding:40px;">
  <h1>DevicePulse Monitor</h1>
  <p>هل توافق على مشاركة حالة الاتصال؟</p>
  <button onclick="approve()" style="padding:12px 24px;font-size:18px;background:#22c55e;color:white;border:none;border-radius:8px;cursor:pointer;">موافقة</button>
  <p id="msg"></p>
  <script>
    function approve() {
      fetch('/consent', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({device: navigator.userAgent})
      }).then(() => {
        document.getElementById('msg').innerText = 'تم تسجيل موافقتك';
      });
    }
  </script>
</body>
</html>
"""


@app.route("/consent", methods=["POST"])
def consent():
    data = request.get_json(silent=True) or {}
    return jsonify({
        "status": "approved",
        "device": data.get("device", "unknown"),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
    
