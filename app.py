import os
import re
import time
import json
import random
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
ADMIN_ACCESS_CODE = os.environ.get("ADMIN_ACCESS_CODE", "FSSADMIN2026")
REQUIRE_VERIFIED_STRIPE = os.environ.get("REQUIRE_VERIFIED_STRIPE", "false").lower() == "true"

is_vertex_key = bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AQ."))
client = genai.Client(api_key=GEMINI_API_KEY, vertexai=is_vertex_key) if GEMINI_API_KEY else None

RATE_LIMIT_LOG = defaultdict(list)
_DB_INITIALIZED = False

def is_rate_limited(bucket, max_requests, window_seconds):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    key = f"{bucket}:{ip}"
    now = time.time()

    if len(RATE_LIMIT_LOG) > 2000:
        stale_keys = [k for k, v in RATE_LIMIT_LOG.items() if not v or now - v[-1] > 3600]
        for k in stale_keys:
            del RATE_LIMIT_LOG[k]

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
    global _DB_INITIALIZED
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing in Render Environment Variables.")
    conn = psycopg2.connect(DATABASE_URL, sslmode="require", connect_timeout=8)
    if not _DB_INITIALIZED:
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
                payment_intent_id TEXT UNIQUE,
                handoff_pin TEXT,
                sitter_name TEXT,
                sitter_stripe_id TEXT,
                sitter_coords TEXT,
                queue_stage TEXT DEFAULT 'waiting_for_sitter',
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT NOW()
            );
            """
        )
        migrations = [
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payment_intent_id TEXT UNIQUE;",
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS handoff_pin TEXT;",
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS sitter_name TEXT;",
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS sitter_stripe_id TEXT;",
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS sitter_coords TEXT;",
            "ALTER TABLE bookings ADD COLUMN IF NOT EXISTS queue_stage TEXT DEFAULT 'waiting_for_sitter';"
        ]
        for sql in migrations:
            cur.execute(sql)
        conn.commit()
        cur.close()
        _DB_INITIALIZED = True
    return conn

def save_booking_to_cloud(booking):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO bookings (
                client_name, client_phone, appearance, venue, location_details,
                coords, hours, hourly_rate, tip, total_paid, payment_method,
                payment_intent_id, handoff_pin, queue_stage, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                booking.get("payment_intent_id"),
                booking["handoff_pin"],
                "waiting_for_sitter",
                "pending",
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

@app.route("/health")
def health_check():
    return jsonify({"status": "ok", "timestamp": int(time.time())}), 200

@app.route("/")
def home():
    return render_template("index.html", stripe_pub_key=STRIPE_PUBLISHABLE_KEY)

def smart_concierge_brain(user_message, history=None):
    q = user_message.lower().strip()
    hours_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hr|hour)", q)
    extracted_hours = float(hours_match.group(1)) if hours_match else None

    if any(w in q for w in ["hi", "hello", "hey", "yo", "sup", "good morning", "good evening"]):
        return (
            "Welcome to Skip-Line By FSS! I'm your private queue concierge. Ask me how the 4-digit Handoff PIN works, "
            "how to track your sitter's live GPS, rates & tipping, auto-refunds, or how to earn as a representative."
        )

    if any(w in q for w in ["how does it work", "how it works", "steps", "explain", "what is this", "app"]):
        return (
            "1) Pin your exact queue spot on the map, enter your attire for recognition, and pay securely. "
            "2) Track your representative's live GPS and progress stages in the 'Live Order & GPS' tab. "
            "3) Show your private 4-digit Handoff PIN when swapping spots in line!"
        )

    if any(w in q for w in ["about", "founder", "story", "created", "built", "fateh", "sandhu", "who made", "who owns"]):
        return (
            "Skip-Line By FSS was founded in 2026 in Metro Detroit by Fateh Singh Sandhu to turn long lines into an "
            "effortless on-demand concierge service across Michigan and major cities worldwide."
        )

    if any(w in q for w in ["pin", "handoff", "swap", "verify", "security", "safe", "trust"]):
        return (
            "Every reservation generates a private 4-digit Handoff PIN and shares your outfit description only with your "
            "assigned representative. When you arrive at the front of the line, your sitter enters your 4-digit PIN to confirm the handoff."
        )

    if any(w in q for w in ["track", "gps", "location", "map", "where", "stage", "live"]):
        return (
            "Open the 'Live Order & GPS' tab with your Booking ID and 4-digit PIN to watch real-time status updates: "
            "Matching Sitter -> Sitter En Route (with live GPS coordinates) -> Holding Line -> Near Front / Swap!"
        )

    if any(w in q for w in ["cancel", "refund", "money back", "faster", "early"]):
        return (
            "You can trigger a full automatic Stripe refund right inside the 'Live Order & GPS' tab anytime before your "
            "representative marks themselves arrived in line."
        )

    if any(w in q for w in ["sitter", "work", "earn", "job", "onboard", "become", "payout", "make money", "stripe"]):
        return (
            "Representatives keep 80% of the hourly rate plus 100% of client tips! Go to 'Sitter Jobs & Payouts', connect "
            "your bank/debit card via Stripe Express, enter your Partner Invite Code, and claim open jobs."
        )

    if any(w in q for w in ["tip", "gratuity", "extra"]):
        if extracted_hours:
            low_tip = max(5, int(round(extracted_hours * 7)))
            high_tip = max(12, int(round(extracted_hours * 12)))
            return (
                f"For a {extracted_hours:g}-hour wait, we recommend a ${low_tip}–${high_tip} tip. "
                "100% of your tip goes directly to your representative, and higher tips help your request get claimed faster."
            )
        return (
            "For a standard 1–2 hour wait, a $10–$20 tip is customary (100% goes straight to your representative). "
            "For overnight sneaker drops, cold weather, or VIP club queues, $25+ locks in top reps fast."
        )

    if extracted_hours and any(w in q for w in ["cost", "price", "much", "total", "estimate", "quote", "rate", "pay"]):
        return (
            f"For {extracted_hours:g} hour(s): at our standard $40/hr rate, your subtotal is ${extracted_hours * 40:.2f}; "
            f"for VIP or concert queues at $60/hr, it's ${extracted_hours * 60:.2f} (plus any optional tip)."
        )

    if any(w in q for w in ["rate", "price", "cost", "charge", "much", "hour", "recommend", "fee", "commission"]):
        return (
            "Rates start at $20/hr—we recommend $35–$45/hr for restaurants and retail, and $55–$75/hr for VIP clubs or "
            "limited drops. FSS takes a flat 20% platform fee on the hourly rate, while 80% + 100% of tips go to your sitter."
        )

    if any(w in q for w in ["detroit", "birmingham", "royal oak", "rochester", "somerset", "michigan", "international", "london", "nyc"]):
        return (
            "We cover Metro Detroit (Rochester Hills, Somerset Collection, Birmingham, Downtown Detroit) as well as major "
            "cities worldwide like NYC and London. Search any address on the map to drop your exact queue pin."
        )

    return (
        "I can walk you through booking a queue, calculating rates & tips, tracking your sitter's live GPS, using your "
        "4-digit Handoff PIN, auto-refunds, or onboarding as a sitter. What would you like to know?"
    )

@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    if is_rate_limited("chat", max_requests=15, window_seconds=60):
        return jsonify({"reply": "Security Firewall: Too many messages sent. Please wait 60 seconds."}), 429

    data = request.get_json(silent=True) or {}
    user_message = clean_text(data.get("message", ""), max_len=350)
    history = data.get("history", [])
    if not user_message:
        return jsonify({"reply": "How may Skip-Line By FSS assist with your queue reservation today?"})

    system_prompt = (
        "You are FSS, the elite personal queue concierge for 'Skip-Line By FSS', founded in 2026 in Metro Detroit by "
        "Fateh Singh Sandhu and operating across Michigan (Rochester Hills, Somerset Collection, Birmingham, Detroit) and "
        "internationally (NYC, London, worldwide). "
        "HOW THE APP WORKS: "
        "1) 'Reserve Queue' tab: Clients enter their name, phone, attire description (for discreet handoff), venue, exact entrance, "
        "hourly rate ($20-$75+/hr), duration (0.5-24 hrs), and optional tip, drop a pin on the interactive global map, and pay via "
        "Apple Pay, Google Pay, Cash App, Venmo, or card via Stripe. "
        "2) 'Live Order & GPS' tab: Clients enter their Booking ID and private 4-digit Handoff PIN to track live progress stages "
        "(Matching Sitter -> Sitter En Route -> Holding Line -> Near Front / Swap!) and see live sitter GPS coordinates. Clients "
        "can also click 'Cancel & Auto-Refund' for an instant full Stripe refund anytime before the sitter arrives in line. "
        "3) 'Sitter Jobs & Payouts' tab: Representatives onboard via Stripe Express (using their Partner Invite Code) and earn 80% "
        "of the hourly rate plus 100% of client tips. Sitters share live GPS updates and enter the client's 4-digit Handoff PIN "
        "when swapping spots to complete the job and release their payout. "
        "Give helpful, accurate, concise answers (2-3 sentences max) tailored to the user's exact question."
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
            req_body = json.dumps({
                "model": "llama-3.1-8b-instant",
                "messages": messages,
                "max_tokens": 240,
                "temperature": 0.6
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://groq.com",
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
            response = client.models.generate_content(model="gemini-2.5-flash", contents=convo_text)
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

        total_paid = round(hours * hourly_rate + tip, 2)
        payment_intent_id = clean_text(data.get("paymentIntentId", ""), 100) or None

        if payment_intent_id and stripe.api_key:
            try:
                intent = stripe.PaymentIntent.retrieve(payment_intent_id)
                if intent.status != "succeeded":
                    return jsonify({"error": f"Payment not completed (status: {intent.status})."}), 402
            except Exception as e:
                return jsonify({"error": f"Unable to verify Stripe payment: {str(e)}"}), 400
        elif REQUIRE_VERIFIED_STRIPE:
            return jsonify({"error": "Verified Stripe payment is required to post a booking."}), 402

        handoff_pin = f"{random.randint(1000, 9999)}"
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
            "total_paid": total_paid,
            "payment_method": clean_text(data.get("paymentMethod", "Wallet"), 40),
            "payment_intent_id": payment_intent_id,
            "handoff_pin": handoff_pin,
            "queue_stage": "waiting_for_sitter",
            "status": "pending",
        }
        saved, new_id, db_err = save_booking_to_cloud(booking)
        return jsonify({
            "saved": saved,
            "id": new_id,
            "handoffPin": handoff_pin,
            "dbError": db_err,
            "booking": booking
        })

    if is_rate_limited("booking_list", max_requests=80, window_seconds=60):
        return jsonify({"error": "Security Firewall: Too many refresh requests."}), 429

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT id, venue, location_details, coords, hours, hourly_rate, tip, total_paid,
                   sitter_name, sitter_coords, queue_stage, status, created_at
            FROM bookings
            ORDER BY created_at DESC
            LIMIT 25
            """
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({"bookings": rows, "dbConnected": True})
    except Exception as e:
        return jsonify({"bookings": [], "dbConnected": False, "dbError": str(e)})

@app.route("/api/bookings/<int:booking_id>/track", methods=["GET"])
def track_booking(booking_id):
    pin = clean_text(request.args.get("pin", ""), 10)
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT id, client_name, venue, location_details, coords, hours, hourly_rate, tip,
                   total_paid, handoff_pin, sitter_name, sitter_coords, queue_stage, status, created_at
            FROM bookings WHERE id = %s
            """,
            (booking_id,),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            return jsonify({"error": "Reservation not found."}), 404
        if pin and row.get("handoff_pin") != pin:
            return jsonify({"error": "Invalid 4-digit Handoff PIN."}), 403
        return jsonify({"booking": row})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    if is_rate_limited("booking_cancel", max_requests=10, window_seconds=3600):
        return jsonify({"error": "Too many cancellation attempts."}), 429

    data = request.get_json(silent=True) or {}
    pin = clean_text(data.get("pin", ""), 10)

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM bookings WHERE id = %s", (booking_id,))
        booking = cur.fetchone()

        if not booking:
            cur.close()
            conn.close()
            return jsonify({"error": "Booking not found."}), 404

        if booking.get("handoff_pin") != pin:
            cur.close()
            conn.close()
            return jsonify({"error": "Invalid 4-digit Handoff PIN."}), 403

        if booking["status"] in ("cancelled", "completed"):
            cur.close()
            conn.close()
            return jsonify({"error": f"Booking is already {booking['status']}."}), 400

        if booking.get("queue_stage") in ("in_line", "near_front", "completed"):
            cur.close()
            conn.close()
            return jsonify({"error": "Cannot auto-refund once sitter has already arrived in queue."}), 400

        refund_id = None
        if booking.get("payment_intent_id") and stripe.api_key:
            try:
                refund = stripe.Refund.create(payment_intent=booking["payment_intent_id"])
                refund_id = refund.id
            except Exception as stripe_err:
                cur.close()
                conn.close()
                return jsonify({"error": f"Stripe refund error: {str(stripe_err)}"}), 400

        cur.execute(
            "UPDATE bookings SET status = 'cancelled', queue_stage = 'cancelled' WHERE id = %s",
            (booking_id,),
        )
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"cancelled": True, "refundId": refund_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/bookings/<int:booking_id>/accept", methods=["POST"])
def accept_booking(booking_id):
    if is_rate_limited("job_claim", max_requests=15, window_seconds=3600):
        return jsonify({"error": "Security Firewall: Too many job claim attempts."}), 429

    data = request.get_json(silent=True) or {}
    access_code = clean_text(data.get("accessCode", ""), 64)
    if SITTER_ACCESS_CODE and access_code != SITTER_ACCESS_CODE:
        return jsonify({"error": "Security Firewall: Valid Partner Invite Code required to claim jobs."}), 403

    sitter_name = clean_text(data.get("sitterName", ""), 80)
    sitter_stripe_id = clean_text(data.get("sitterStripeId", ""), 64)
    if len(sitter_name) < 2:
        return jsonify({"error": "Please enter your representative name before claiming a job."}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            UPDATE bookings
            SET status = %s,
                sitter_name = %s,
                sitter_stripe_id = %s,
                queue_stage = 'en_route'
            WHERE id = %s AND status = 'pending'
            RETURNING id, client_name, client_phone, appearance, venue, location_details, coords, hours, hourly_rate, tip
            """,
            (f"claimed by {sitter_name}", sitter_name, sitter_stripe_id, booking_id),
        )
        claimed_job = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        if not claimed_job:
            return jsonify({"error": "Job already claimed or unavailable."}), 409
        return jsonify({"accepted": True, "job": claimed_job})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/bookings/<int:booking_id>/sitter-update", methods=["POST"])
def sitter_live_update(booking_id):
    data = request.get_json(silent=True) or {}
    access_code = clean_text(data.get("accessCode", ""), 64)
    if SITTER_ACCESS_CODE and access_code != SITTER_ACCESS_CODE:
        return jsonify({"error": "Valid Partner Invite Code required."}), 403

    stage = clean_text(data.get("queueStage", ""), 40)
    sitter_coords = clean_text(data.get("sitterCoords", ""), 80)
    handoff_pin = clean_text(data.get("handoffPin", ""), 10)

    allowed_stages = {"en_route", "in_line", "near_front", "completed"}
    if stage not in allowed_stages:
        return jsonify({"error": "Invalid queue stage."}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT handoff_pin, status, sitter_stripe_id, hours, hourly_rate, tip FROM bookings WHERE id = %s", (booking_id,))
        row = cur.fetchone()
        if not row:
            cur.close()
            conn.close()
            return jsonify({"error": "Job not found."}), 404

        new_status = row["status"]
        payout_transfer_id = None

        if stage == "completed":
            if row.get("handoff_pin") != handoff_pin:
                cur.close()
                conn.close()
                return jsonify({"error": "Incorrect 4-digit Client Handoff PIN."}), 403
            new_status = "completed"

            if row.get("sitter_stripe_id") and stripe.api_key:
                try:
                    sitter_payout_cents = int(round((row["hours"] * row["hourly_rate"] * 0.80 + row["tip"]) * 100))
                    transfer = stripe.Transfer.create(
                        amount=sitter_payout_cents,
                        currency="usd",
                        destination=row["sitter_stripe_id"],
                        metadata={"booking_id": str(booking_id)}
                    )
                    payout_transfer_id = transfer.id
                except Exception:
                    pass

        if sitter_coords:
            cur.execute(
                "UPDATE bookings SET queue_stage = %s, sitter_coords = %s, status = %s WHERE id = %s",
                (stage, sitter_coords, new_status, booking_id),
            )
        else:
            cur.execute(
                "UPDATE bookings SET queue_stage = %s, status = %s WHERE id = %s",
                (stage, new_status, booking_id),
            )

        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"updated": True, "stage": stage, "payoutTransferId": payout_transfer_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/create-payment-intent", methods=["POST"])
def create_payment_intent():
    if is_rate_limited("payment", max_requests=10, window_seconds=3600):
        return jsonify({"error": "Security Firewall: Checkout rate limit reached."}), 429

    try:
        data = request.get_json(silent=True) or {}
        hours = float(data.get("hours", 1))
        hourly_rate = float(data.get("hourlyRate", 40.0))
        tip = max(0.0, float(data.get("tip", 0.0)))

        if hours < 0.5 or hours > 24:
            return jsonify({"error": "Duration must be between 0.5 and 24 hours."}), 400
        if hourly_rate < 20.0 or hourly_rate > 1000.0:
            return jsonify({"error": "Hourly rate must be at least $20.00/hr."}), 400
        if tip > 2000.0:
            return jsonify({"error": "Tip exceeds maximum limit."}), 400

        sitter_account_id = clean_text(data.get("sitterStripeAccountId", ""), 64) or os.environ.get("DEFAULT_SITTER_ACCOUNT")
        subtotal_cents = int(round(hours * hourly_rate * 100))
        tip_cents = int(round(tip * 100))
        total_cents = subtotal_cents + tip_cents
        platform_fee_cents = int(round(subtotal_cents * 0.20))

        intent_params = {
            "amount": total_cents,
            "currency": "usd",
            "automatic_payment_methods": {"enabled": True},
            "metadata": {
                "client_name": clean_text(data.get("clientName", ""), 100),
                "venue": clean_text(data.get("venue", ""), 120),
                "coords": clean_text(data.get("coords", ""), 120),
                "tip_cents": str(tip_cents),
            },
        }

        if sitter_account_id:
            intent_params["application_fee_amount"] = platform_fee_cents
            intent_params["transfer_data"] = {"destination": sitter_account_id}

        intent = stripe.PaymentIntent.create(**intent_params)
        return jsonify({"clientSecret": intent.client_secret, "paymentIntentId": intent.id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/onboard-sitter", methods=["POST"])
def onboard_sitter():
    if is_rate_limited("onboard", max_requests=4, window_seconds=3600):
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
            return_url=f"{request.host_url}?onboarded=true&acct={account.id}",
            type="account_onboarding",
        )
        return jsonify({"url": account_link.url, "accountId": account.id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/admin/overview", methods=["POST"])
def admin_overview():
    if is_rate_limited("admin_auth", max_requests=15, window_seconds=900):
        return jsonify({"error": "Too many admin login attempts."}), 429

    data = request.get_json(silent=True) or {}
    admin_code = clean_text(data.get("adminCode", ""), 64)
    if not ADMIN_ACCESS_CODE or admin_code != ADMIN_ACCESS_CODE:
        return jsonify({"error": "Unauthorized: Invalid Founder Admin Code."}), 403

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM bookings ORDER BY created_at DESC LIMIT 50")
        rows = cur.fetchall()
        cur.close()
        conn.close()

        active_rows = [r for r in rows if r["status"] != "cancelled"]
        gross_volume = round(sum(float(r["total_paid"] or 0) for r in active_rows), 2)
        platform_revenue = round(sum(float(r["hours"] or 0) * float(r["hourly_rate"] or 0) * 0.20 for r in active_rows), 2)
        sitter_payouts = round(gross_volume - platform_revenue, 2)

        return jsonify({
            "metrics": {
                "totalBookings": len(rows),
                "activeOrCompleted": len(active_rows),
                "grossVolume": gross_volume,
                "platformRevenue": platform_revenue,
                "sitterPayouts": sitter_payouts
            },
            "bookings": rows
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/admin/refund/<int:booking_id>", methods=["POST"])
def admin_force_refund(booking_id):
    data = request.get_json(silent=True) or {}
    admin_code = clean_text(data.get("adminCode", ""), 64)
    if not ADMIN_ACCESS_CODE or admin_code != ADMIN_ACCESS_CODE:
        return jsonify({"error": "Unauthorized: Invalid Founder Admin Code."}), 403

    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM bookings WHERE id = %s", (booking_id,))
        booking = cur.fetchone()
        if not booking:
            cur.close()
            conn.close()
            return jsonify({"error": "Booking not found."}), 404

        refund_id = None
        if booking.get("payment_intent_id") and stripe.api_key:
            refund = stripe.Refund.create(payment_intent=booking["payment_intent_id"])
            refund_id = refund.id

        cur.execute("UPDATE bookings SET status = 'cancelled', queue_stage = 'cancelled' WHERE id = %s", (booking_id,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"refunded": True, "refundId": refund_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
