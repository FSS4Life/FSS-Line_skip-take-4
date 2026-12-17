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
DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()
SITTER_ACCESS_CODE = os.environ.get("SITTER_ACCESS_CODE", "FSS2026")

is_vertex_key = bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AQ."))
client = genai.Client(api_key=GEMINI_API_KEY, vertexai=is_vertex_key) if GEMINI_API_KEY else None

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

def clean_text(value, max_len=300):
    if not isinstance(value, str):
        return ""
    return re.sub(r"<[^>]*?>", "", value).strip()[:max_len]

def get_db_connection():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing in Render Environment Variables.")
    conn = psycopg2.connect(DATABASE_URL, sslmode="require", connect_timeout=8)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            id SERIAL PRIMARY KEY,
            client_name TEXT NOT NULL,
            client_phone TEXT,
            appearance TEXT,
            venue TEXT NOT NULL,
            location_details TEXT,
            coords TEXT,
            hours FLOAT NOT NULL,
            hourly_rate FLOAT NOT NULL,
            tip FLOAT DEFAULT 0,
            total_paid FLOAT NOT NULL,
            payment_method TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT NOW()
        );
        """
    )
    conn.commit()
    cur.close()
    return conn

def save_booking_to_cloud(booking):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO bookings (
                client_name, client_phone, appearance, venue, location_details,
                coords, hours, hourly_rate, tip, total_paid, payment_method, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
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
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        return True, new_id, None
    except Exception as e:
        return False, None, str(e)

@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(), camera=()"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

@app.route("/")
def home():
    return render_template("index.html", stripe_pub_key=STRIPE_PUBLISHABLE_KEY)

def smart_concierge_brain(user_message, history=None):
    q = user_message.lower().strip()
    hours_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hr|hour)", q)
    extracted_hours = float(hours_match.group(1)) if hours_match else None

    if any(w in q for w in ["hi", "hello", "hey", "yo", "sup", "good morning", "good evening"]):
        return (
            "Welcome to Skip-Line By FSS! I'm your private queue concierge. Ask me about rates, tipping, "
            "international locations, or how to book a representative right now."
        )

    if any(w in q for w in ["about", "founder", "story", "created", "built", "fateh", "sandhu", "who made", "who owns"]):
        return (
            "Skip-Line By FSS was founded in 2026 in Metro Detroit by Fateh Singh Sandhu to help people skip long lines "
            "and reclaim their time—expanding from Michigan to major cities worldwide. Check the 'About Us' tab for the full story!"
        )

    if any(w in q for w in ["international", "world", "global", "country", "london", "paris", "tokyo", "canada", "abroad", "outside"]):
        return (
            "Yes! Skip-Line By FSS supports international locations worldwide. Search any city, venue, or address across "
            "North America, Europe, Asia, or anywhere on the map below to pin your exact queue spot."
        )

    if any(w in q for w in ["tip", "gratuity", "extra"]):
        if extracted_hours:
            low_tip = max(5, int(round(extracted_hours * 7)))
            high_tip = max(12, int(round(extracted_hours * 12)))
            return (
                f"For a {extracted_hours:g}-hour wait, we recommend a ${low_tip}–${high_tip} tip. "
                "100% of your tip goes directly to your representative, and higher tips help your job get accepted faster."
            )
        return (
            "For a standard 1–2 hour wait, a $10–$20 tip is customary (100% goes straight to your representative). "
            "For overnight drops, cold weather, or VIP club lines, $25+ helps lock in top-rated reps right away."
        )

    if extracted_hours and any(w in q for w in ["cost", "price", "much", "total", "estimate", "quote", "rate", "pay"]):
        std_total = extracted_hours * 40
        vip_total = extracted_hours * 60
        return (
            f"For {extracted_hours:g} hour(s): at our standard $40/hr rate, your subtotal is ${std_total:.2f}; "
            f"for high-demand VIP or concert lines at $60/hr, it's ${vip_total:.2f} (plus any optional tip)."
        )

    if any(w in q for w in ["detroit", "birmingham", "royal oak", "rochester", "somerset", "michigan"]):
        return (
            "We have strong coverage across Metro Detroit—including Downtown Detroit, Somerset Collection in Troy, Birmingham, "
            "Royal Oak, and Rochester Hills. Use the quick-jump buttons on the map below to pin your exact entrance!"
        )

    if any(w in q for w in ["now", "right away", "asap", "book", "reserve", "today", "tonight", "schedule", "fast"]):
        return (
            "Yes—instant on-demand booking is live right now! Fill out your venue, drop a pin on the map below, "
            "and click 'Proceed to Express Checkout' to post your request immediately."
        )

    if any(w in q for w in ["cancel", "refund", "faster", "short", "early", "late", "what if"]):
        return (
            "If the line moves faster than expected, your representative messages you early so you walk straight in. "
            "Any reservation canceled before your representative arrives at the queue receives a full refund."
        )

    if any(w in q for w in ["safe", "trust", "verify", "who stands", "identify", "find", "handoff"]):
        return (
            "Your attire description and GPS pin are shared privately with your assigned representative so they spot you "
            "immediately and step aside smoothly right as you reach the entrance."
        )

    if any(w in q for w in ["sitter", "work", "earn", "job", "onboard", "become", "payout", "make money"]):
        return (
            "Representatives keep 80% of the hourly rate plus 100% of client tips. Click the 'Live P2P Jobs & Payouts' "
            "tab above to view exact job payouts, claim open requests with your Partner Invite Code, or connect Stripe Express."
        )

    if any(w in q for w in ["fee", "commission", "cut", "20%", "split"]):
        return (
            "Skip-Line By FSS retains a 20% platform service commission on the hourly subtotal—while 80% of the hourly rate "
            "and 100% of tips go directly to your representative."
        )

    if any(w in q for w in ["pay", "apple", "google", "venmo", "cash app", "card", "wallet"]):
        return (
            "Checkout supports Apple Pay, Google Pay, Cash App, Venmo, and all major credit or debit cards."
        )

    if any(w in q for w in ["rate", "price", "cost", "charge", "much", "hour", "recommend"]):
        return (
            "We recommend $35–$45/hr for restaurant, brunch, or retail queues, and $55–$75/hr for high-demand concerts, "
            "nightclubs, or limited product drops."
        )

    return (
        "I can help you estimate wait costs, suggest tips, or plan an international or local handoff! Try asking "
        "'How much for a 2.5 hour line?' or 'Who founded Skip-Line By FSS?'"
    )

@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    if is_rate_limited("chat", max_requests=15, window_seconds=60):
        return jsonify({"reply": "Security Firewall: Too many messages sent. Please wait 60 seconds and try again."}), 429

    data = request.get_json(silent=True) or {}
    user_message = clean_text(data.get("message", ""), max_len=350)
    history = data.get("history", [])
    if not user_message:
        return jsonify({"reply": "How may Skip-Line By FSS assist with your queue reservation today?"})

    system_prompt = (
        "You are FSS, an elite personal queue concierge for 'Skip-Line By FSS', founded in 2026 in Metro Detroit by "
        "Fateh Singh Sandhu and operating internationally. Clients hire local representatives to stand in line ($20-$75/hr; "
        "20% platform fee, 80% hourly + 100% tips go to sitter; accepts Apple Pay, Google Pay, Cash App, Venmo). "
        "Give specific, practical, concise answers (2-3 sentences max) tailored to the user's exact question."
    )

    messages = [{"role": "system", "content": system_prompt}]
    if isinstance(history, list):
        for turn in history[-6:]:
            role = turn.get("role")
            text = clean_text(turn.get("content", ""), max_len=300)
            if role in ("user", "assistant") and text:
                messages.append({"role": role, "content": text})
    messages.append({"role": "user", "content": user_message})

    if GROQ_API_KEY:
        try:
            groq_host = ".".join(["api", "groq", "com"])
            req_body = json.dumps({
                "model": "llama-3.1-8b-instant",
                "messages": messages,
                "max_tokens": 220,
                "temperature": 0.6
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
            convo_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in messages])
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=convo_text,
            )
            return jsonify({"reply": response.text})
        except Exception:
            pass

    return jsonify({"reply": smart_concierge_brain(user_message, history)})

@app.route("/api/bookings", methods=["GET", "POST"])
def manage_bookings():
    if request.method == "POST":
        if is_rate_limited("booking_save", max_requests=20, window_seconds=3600):
            return jsonify({"error": "Security Firewall: Too many booking attempts."}), 429

        data = request.get_json(silent=True) or {}
        try:
            hours = float(data.get("hours", 1))
            hourly_rate = float(data.get("hourlyRate", 40.0))
            tip = max(0.0, float(data.get("tip", 0.0)))
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid numeric values."}), 400

        if hours < 0.5 or hours > 24 or hourly_rate < 20.0 or hourly_rate > 1000.0 or tip > 2000.0:
            return jsonify({"error": "Security Firewall: Rate, tip, or duration out of allowed range."}), 400

        venue = clean_text(data.get("venue", ""), 120)
        client_name = clean_text(data.get("clientName", ""), 100)
        if not venue or not client_name:
            return jsonify({"error": "Client name and venue are required."}), 400

        booking = {
            "client_name": client_name,
            "client_phone": clean_text(data.get("clientPhone", ""), 40),
            "appearance": clean_text(data.get("appearance", ""), 200),
            "venue": venue,
            "location_details": clean_text(data.get("locationDetails", ""), 200),
            "coords": clean_text(data.get("coords", ""), 120),
            "hours": hours,
            "hourly_rate": hourly_rate,
            "tip": tip,
            "total_paid": round(hours * hourly_rate + tip, 2),
            "payment_method": clean_text(data.get("paymentMethod", "Wallet"), 40),
            "status": "pending",
        }
        saved, new_id, db_err = save_booking_to_cloud(booking)
        return jsonify({"saved": saved, "id": new_id, "dbError": db_err, "booking": booking})

    if is_rate_limited("booking_list", max_requests=60, window_seconds=60):
        return jsonify({"error": "Security Firewall: Too many refresh requests."}), 429

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, venue, location_details, coords, hours, hourly_rate, tip, total_paid, status, created_at FROM bookings ORDER BY created_at DESC LIMIT 20")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"bookings": rows, "dbConnected": True})
    except Exception as e:
        return jsonify({"bookings": [], "dbConnected": False, "dbError": str(e)})

@app.route("/api/bookings/<int:booking_id>/accept", methods=["POST"])
def accept_booking(booking_id):
    if is_rate_limited("job_claim", max_requests=10, window_seconds=3600):
        return jsonify({"error": "Security Firewall: Too many job claim attempts. Try again later."}), 429

    data = request.get_json(silent=True) or {}
    access_code = clean_text(data.get("accessCode", ""), 64)
    if SITTER_ACCESS_CODE and access_code != SITTER_ACCESS_CODE:
        return jsonify({"error": "Security Firewall: Valid Partner Invite Code required to claim jobs."}), 403

    sitter_name = clean_text(data.get("sitterName", ""), 80)
    if len(sitter_name) < 2:
        return jsonify({"error": "Please enter your representative name before claiming a job."}), 400

    try:
        conn = get_db_connection()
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
            return jsonify({"error": "Job already claimed or not yet synced to cloud."}), 409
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
