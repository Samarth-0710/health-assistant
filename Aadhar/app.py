from flask import Flask, render_template, request, redirect, Response
from twilio.rest import Client
import schedule, time, threading

app = Flask(__name__)

# ---------------- TWILIO ----------------
ACCOUNT_SID = "YOUR_SID"
AUTH_TOKEN = "YOUR_TOKEN"
TWILIO_NUMBER = "+"

client = Client(ACCOUNT_SID, AUTH_TOKEN)

# 🔗 NGROK URL (MAKE SURE THIS IS RUNNING)
BASE_URL = "https://postperforated-zara-paragraphistical.ngrok-free.dev"

reminders = []
user_data = {}

# ---------------- VACCINES ----------------
def get_vaccines(age):
    if age < 5:
        return ["BCG", "Polio", "Hepatitis B"]
    elif age < 18:
        return ["HPV", "Tetanus"]
    elif age < 45:
        return ["COVID Booster", "Flu"]
    else:
        return ["COVID Booster", "Flu", "Pneumococcal"]

# ---------------- SMS ----------------
def send_sms(phone, medicine):
    try:
        msg = f"Reminder: Take your {medicine}"

        client.messages.create(
            body=msg,
            from_=TWILIO_NUMBER,
            to=phone
        )

        print("📩 SMS sent")

    except Exception as e:
        print("SMS Error:", e)

# ---------------- IVR CALL ----------------
def make_ivr_call(phone):
    try:
        client.calls.create(
            url=f"{BASE_URL}/voice_menu",
            to=phone,
            from_=TWILIO_NUMBER
        )
        print("📞 IVR Call initiated")
    except Exception as e:
        print("Call Error:", e)

# ---------------- SCHEDULER ----------------
def schedule_reminder(time_str, phone, medicine):
    def job():
        print("🔔 Sending reminder...")

        # 📩 SMS
        send_sms(phone, medicine)

        # 📞 Call
        make_ivr_call(phone)

        # 🔁 Retry after 20 sec
        def retry():
            print("🔁 Retrying call...")
            make_ivr_call(phone)

        threading.Timer(20, retry).start()

    schedule.every().day.at(time_str).do(job)

def run_scheduler():
    while True:
        schedule.run_pending()
        time.sleep(1)

threading.Thread(target=run_scheduler, daemon=True).start()

# ---------------- IVR MENU ----------------
@app.route("/voice_menu", methods=["GET", "POST"])
def voice_menu():
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather numDigits="1" action="{BASE_URL}/handle_choice" method="POST" timeout="10">
        <Say voice="alice">
            Press 1 for English.
            Press 2 for Hindi.
            Press 3 for Telugu.
            Press 4 for Tamil.
            Press 5 for Kannada.
        </Say>
    </Gather>

    <Say>No input received. Trying again.</Say>
    <Redirect>{BASE_URL}/voice_menu</Redirect>
</Response>
"""
    return Response(xml, mimetype="text/xml")

# ---------------- HANDLE LANGUAGE ----------------
@app.route("/handle_choice", methods=["POST"])
def handle_choice():
    digit = request.form.get("Digits")

    print("User pressed:", digit)

    if digit == "1":
        text = "Time to take your medicine"
    elif digit == "2":
        text = "Dawa lene ka samay ho gaya hai"
    elif digit == "3":
        text = "Mee mandhu teesukovadam samayam"
    elif digit == "4":
        text = "Ungal marunthu edukkum neram"
    elif digit == "5":
        text = "Nimma aushadhi tegedukolluva samaya"
    else:
        text = "Invalid input"

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice">{text}</Say>
</Response>
"""
    return Response(xml, mimetype="text/xml")

# ---------------- ROUTES ----------------

@app.route("/", methods=["GET", "POST"])
def index():
    vaccines = []

    if request.method == "POST":
        user_data["name"] = request.form["name"]
        user_data["age"] = int(request.form["age"])
        vaccines = get_vaccines(user_data["age"])

    return render_template("index.html",
                           user=user_data,
                           vaccines=vaccines,
                           reminders=reminders)

@app.route("/add_reminder", methods=["POST"])
def add_reminder():
    phone = "+91" + request.form["phone"]
    medicine = request.form["medicine"]
    time_str = request.form["time"]

    reminders.append((medicine, time_str, phone))

    schedule_reminder(time_str, phone, medicine)

    return redirect("/")

# ---------------- RUN ----------------
import os

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))