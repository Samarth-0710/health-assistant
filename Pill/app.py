from flask import Flask, render_template, request
from twilio.rest import Client
import schedule
import time
import threading

app = Flask(__name__)

# 🔑 Twilio credentials (PUT YOUR VALUES)
ACCOUNT_SID = "YOUR_SID"
AUTH_TOKEN = "YOUR_TOKEN"
TWILIO_NUMBER = "+15824335986"

client = Client(ACCOUNT_SID, AUTH_TOKEN)

reminders = []

# 📩 Send SMS
def send_sms(to, message):
    try:
        client.messages.create(
            body=message,
            from_=TWILIO_NUMBER,
            to=to
        )
        print(f"✅ SMS sent to {to}")
    except Exception as e:
        print("❌ SMS Error:", e)

# 📞 Voice Call
def make_call(to, message):
    try:
        client.calls.create(
            twiml=f'<Response><Say>{message}</Say></Response>',
            to=to,
            from_=TWILIO_NUMBER
        )
        print(f"📞 Call made to {to}")
    except Exception as e:
        print("❌ Call Error:", e)

# ⏰ Schedule Reminder (runs daily)
def schedule_reminder(time_str, phone, medicine):
    def job():
        msg = f"Hello! Time to take your {medicine}"
        print(f"⏰ Triggering reminder for {phone} at {time_str}")
        send_sms(phone, msg)
        make_call(phone, msg)

    schedule.every().day.at(time_str).do(job)

# 🔁 Background scheduler thread
def run_scheduler():
    while True:
        schedule.run_pending()
        time.sleep(1)

threading.Thread(target=run_scheduler, daemon=True).start()

# 🌐 Web route
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        phone_input = request.form["phone"]

        # ✅ Ensure +91 prefix automatically
        if not phone_input.startswith("+91"):
            phone = "+91" + phone_input
        else:
            phone = phone_input

        medicine = request.form["medicine"]
        time_str = request.form["time"]

        reminders.append((phone, medicine, time_str))
        schedule_reminder(time_str, phone, medicine)

        print(f"📌 Reminder added: {medicine} at {time_str} for {phone}")

    return render_template("index.html", reminders=reminders)

# ▶️ Run app
if __name__ == "__main__":
    app.run(debug=True)