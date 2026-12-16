import os
import re
import time
import json
import urllib.request
from collections import defaultdict
import psycopg2
from psycopg2.extras import RealDictCursor
import stripe
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

# Secrets loaded strictly from Render Environment Variables
stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = os.environ.get("STRIPE_PUBLISHABLE_KEY", "pk_test_replace_with_your_key")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
DATABASE_URL = os.environ.get("DATABASE_URL")
SITTER_ACCESS_CODE = os.environ.get("SITTER_ACCESS_CODE", "FSS2026")

is_vertex_key = bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AQ."))
client = genai.Client(api_key=GEMINI_API_KEY, vertexai=is_vertex_key) if GEMINI_API_KEY else None

# Built-in IP Rate Limiter (Application Firewall)
RATE_LIMIT_LOG = defaultdict(list)

def is_rate_limited(bucket, max_requests, window_seconds):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    key = f"{bucket}:{ip}"
    now = time.time()
    RATE_LIMIT_LOG[key] = [t for t in RATE_LIMIT_LOG[key] if now - t < window_seconds]
    if len(RATE_LIMIT_LOG[key]) >= max_requests:
        return True
    RATE_LIMIT_LOG[key].append(now)
    return False

def clean_text(value, max_len=200):
    if not isinstance(value, str):
        return ""
    return re.sub(r"<[^>]*?>", "", value).strip()[:max_len]

def save_booking_to_cloud(booking):
    if not DATABASE_URL:
        return False
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode="require")
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO bookings (
                client_name, client_phone, appearance, venue, location_details,
                coords, hours, hourly_rate, tip, total_paid, payment_method, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                booking["client_name"],
                booking["client_phone"],
                booking["appearance"],
                booking["venue"],
                booking["location_details"],
                booking["coords"],
                booking["hours"],
                booking["hourly_rate"],
                booking["tip"],
                booking["total_paid"],
                booking["payment_method"],
                booking["status"],
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print("Database save notice:", e)
        return False

# Global HTTP Security Headers (Anti-Clickjacking & Anti-XSS)
@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(), camera=()"
    return response

@app.route("/")
def home():
    return render_template("index.html", stripe_pub_key=STRIPE_PUBLISHABLE_KEY)

def smart_concierge_brain(user_message):
    q = user_message.lower().strip()

    if any(w in q for w in ["now", "right away", "asap", "book", "reserve", "today", "tonight", "schedule"]):
        return (
            "Yes, you can book immediately! Fill out your name, venue, hourly rate, and drop a pin on the map below, "
            "then click 'Proceed to Express Checkout' to dispatch a representative right away."
        )
    if any(w in q for w in ["tip", "gratuity", "extra"]):
        return (
            "For a 1-hour queue, a $5 to $15 tip is customary (100% of your tip goes directly to your representative). "
            "For VIP drops, bad weather, or multi-hour waits, $15–$25+ is appreciated."
        )
    if any(w in q for w in ["cancel", "refund", "faster", "short", "early", "late"]):
        return (
            "If a line moves faster than expected, your representative will alert you early for a smooth handoff. "
            "Cancellations made before a representative arrives at the queue receive a full refund."
        )
    if any(w in q for w in ["safe", "trust", "verify", "who stands", "identify", "find"]):
        return (
            "Your attire description and exact pinned coordinates are shared only with your assigned representative so they can "
            "recognize you immediately for a discreet, seamless handoff at the front of the line."
        )
    if any(w in q for w in ["sitter", "work", "earn", "job", "onboard", "become", "payout"]):
        return (
            "Representatives earn 80% of the hourly rate plus 100% of client tips. Click the 'Live P2P Jobs & Sitter Payout' tab at the top "
            "to claim open queue requests or connect your Stripe payout account."
        )
    if any(w in q for w in ["fee", "commission", "cut", "20%", "split"]):
        return (
            "Skip-Line By FSS retains a 20% platform service commission on the hourly rate, while 80% of the hourly rate "
            "and 100% of tips go straight to the representative."
        )
    if any(w in q for w in ["pay", "apple", "google", "venmo", "cash app", "card", "wallet"]):
        return (
            "We support Apple Pay, Google Pay, Cash App, Venmo, and all major credit or debit cards during Express Checkout."
        )
    if any(w in q for w in ["rate", "price", "cost", "charge", "much", "hour"]):
        return (
            "Standard restaurant, retail, or coffee queues typically run $35–$45/hr. High-demand club, concert, or sneaker/VIP lines "
            "usually run $55–$75/hr to secure immediate priority dispatch."
        )
    if any(w in q for w in ["name", "who are you", "what is this", "fss"]):
        return (
            "Welcome to Skip-Line By FSS — your bespoke on-demand queue concierge. We dispatch verified representatives to hold "
            "your spot in line anywhere so you never waste time waiting."
        )
    if any(w in q for w in ["how", "work", "map", "pin"]):
        return (
            "1) Enter your details and attire. 2) Search any address or drop a pin on the map. 3) Select your rate, tip, and wallet "
            "to dispatch your representative—they will notify you right before reaching the front."
        )

    return (
        "At Skip-Line By FSS, you can book on-demand right now starting at $20+/hr—just enter your venue, "
        "drop a pin on the map below, and choose Apple Pay, Google Pay, Cash App, or Venmo to get started."
    )

@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    if is_rate_limited("chat", max_requests=10, window_seconds=60):
        return jsonify({"reply": "Security Firewall: Too many messages sent. Please wait 60 seconds and try again."}), 429

    data = request.get_json(silent=True) or {}
    user_message = clean_text(data.get("message", ""), max_len=300)
    if not user_message:
        return jsonify({"reply": "How may Skip-Line By FSS assist with your queue reservation today?"})

    system_prompt = (
        "You are FSS, a luxury personal queue concierge for 'Skip-Line By FSS'. "
        "Customers hire representatives to stand in line for them ($20-$75/hr; 20% platform fee, 80% + 100% tips to sitter; "
        "accepts Apple Pay, Google Pay, Cash App, Venmo; instant booking available). "
        "Answer the user's specific question directly, warmly, and concisely in 1-3 sentences."
    )

    if GROQ_API_KEY:
        try:
            groq_host = ".".join(["api", "groq", "com"])
            req_body = json.dumps({
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "max_tokens": 180
            }).encode("utf-8")
            req = urllib.request.Request(
                f"https://{groq_host}/openai/v1/chat/completions",
                data=req_body,
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                }
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return jsonify({"reply": result["choices"][0]["message"]["content"].strip()})
        except Exception:
            pass

    if client:
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"{system_prompt}\n\nUser question: {user_message}",
            )
            return jsonify({"reply": response.text})
        except Exception:
            pass

    return jsonify({"reply": smart_concierge_brain(user_message)})

@app.route("/api/bookings", methods=["GET", "POST"])
def manage_bookings():
    if request.method == "POST":
        if is_rate_limited("booking_save", max_requests=10, window_seconds=3600):
            return jsonify({"error": "Security Firewall: Too many booking attempts."}), 429

        data = request.get_json(silent=True) or {}
        hours = float(data.get("hours", 1))
        hourly_rate = float(data.get("hourlyRate", 40.0))
        tip = max(0.0, float(data.get("tip", 0.0)))

        if hours < 0.5 or hours > 24 or hourly_rate < 20.0 or hourly_rate > 1000.0:
            return jsonify({"error": "Invalid rate or duration."}), 400

        booking = {
            "client_name": clean_text(data.get("clientName", "Guest"), 100),
            "client_phone": clean_text(data.get("clientPhone", ""), 40),
            "appearance": clean_text(data.get("appearance", ""), 200),
            "venue": clean_text(data.get("venue", "Venue"), 120),
            "location_details": clean_text(data.get("locationDetails", ""), 200),
            "coords": clean_text(data.get("coords", ""), 120),
            "hours": hours,
            "hourly_rate": hourly_rate,
            "tip": tip,
            "total_paid": round(hours * hourly_rate + tip, 2),
            "payment_method": clean_text(data.get("paymentMethod", "Wallet"), 40),
            "status": "pending",
        }
        saved = save_booking_to_cloud(booking)
        return jsonify({"saved": saved, "booking": booking})

    if not DATABASE_URL:
        return jsonify({"bookings": []})
    try:
        conn = psycopg2.connect(DATABASE_URL, sslmode="require")
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, venue, location_details, coords, hours, hourly_rate, tip, total_paid, status, created_at FROM bookings ORDER BY created_at DESC LIMIT 20")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"bookings": rows})
    except Exception:
        return jsonify({"bookings": []})

@app.route("/api/bookings/<int:booking_id>/accept", methods=["POST"])
def accept_booking(booking_id):
    if not DATABASE_URL:
        return jsonify({"error": "Database not connected."}), 400
    try:
        data = request.get_json(silent=True) or {}
        sitter_name = clean_text(data.get("sitterName", "Verified FSS Rep"), 80)
        conn = psycopg2.connect(DATABASE_URL, sslmode="require")
        cur = conn.cursor()
        cur.execute(
            "UPDATE bookings SET status = %s WHERE id = %s AND status = 'pending'",
            (f"claimed by {sitter_name}", booking_id),
        )
        updated = cur.rowcount
        conn.commit()
        cur.close()
        conn.close()
        if updated == 0:
            return jsonify({"error": "Job already claimed by another representative."}), 409
        return jsonify({"accepted": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/create-payment-intent", methods=["POST"])
def create_payment_intent():
    if is_rate_limited("payment", max_requests=8, window_seconds=3600):
        return jsonify({"error": "Security Firewall: Checkout rate limit reached. Try again later."}), 429

    try:
        data = request.get_json(silent=True) or {}
        hours = float(data.get("hours", 1))
        hourly_rate = float(data.get("hourlyRate", 25.0))

        if hours < 0.5 or hours > 24:
            return jsonify({"error": "Duration must be between 0.5 and 24 hours."}), 400
        if hourly_rate < 20.0 or hourly_rate > 1000.0:
            return jsonify({"error": "Hourly rate must be at least $20.00/hr."}), 400

        sitter_account_id = clean_text(data.get("sitterStripeAccountId", ""), 64) or os.environ.get("DEFAULT_SITTER_ACCOUNT")
        total_cents = int(round(hours * hourly_rate * 100))
        platform_fee_cents = int(round(total_cents * 0.20))

        intent_params = {
            "amount": total_cents,
            "currency": "usd",
            "automatic_payment_methods": {"enabled": True},
            "metadata": {
                "client_name": clean_text(data.get("clientName", ""), 100),
                "venue": clean_text(data.get("venue", ""), 120),
                "coords": clean_text(data.get("coords", ""), 120),
            },
        }

        if sitter_account_id:
            intent_params["application_fee_amount"] = platform_fee_cents
            intent_params["transfer_data"] = {"destination": sitter_account_id}

        intent = stripe.PaymentIntent.create(**intent_params)
        return jsonify({"clientSecret": intent.client_secret})

    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/onboard-sitter", methods=["POST"])
def onboard_sitter():
    if is_rate_limited("onboard", max_requests=3, window_seconds=3600):
        return jsonify({"error": "Security Firewall: Too many onboarding attempts."}), 429

    try:
        data = request.get_json(silent=True) or {}
        access_code = clean_text(data.get("accessCode", ""), 64)
        if SITTER_ACCESS_CODE and access_code != SITTER_ACCESS_CODE:
            return jsonify({"error": "Invalid Partner Invite Code. Contact FSS Admin to onboard."}), 403

        account = stripe.Account.create(type="express")
        account_link = stripe.AccountLink.create(
            account=account.id,
            refresh_url=request.host_url,
            return_url=f"{request.host_url}?onboarded=true",
            type="account_onboarding",
        )
        return jsonify({"url": account_link.url, "accountId": account.id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
