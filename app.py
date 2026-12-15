import os
import urllib.request
import json
import stripe
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = os.environ.get("STRIPE_PUBLISHABLE_KEY", "pk_test_replace_with_your_key")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

is_vertex_key = bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AQ."))
client = genai.Client(api_key=GEMINI_API_KEY, vertexai=is_vertex_key) if GEMINI_API_KEY else None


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
            "Representatives earn 80% of the hourly rate plus 100% of client tips. Click the 'Sitter Payout & Onboarding' tab at the top "
            "to connect your bank account or debit card via Stripe Express."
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
        f"Great question! At Skip-Line By FSS, you can book on-demand right now starting at $20+/hr—just enter your venue, "
        f"drop a pin on the map below, and choose Apple Pay, Google Pay, Cash App, or Venmo to get started."
    )


@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()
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


@app.route("/api/create-payment-intent", methods=["POST"])
def create_payment_intent():
    try:
        data = request.get_json() or {}
        hours = float(data.get("hours", 1))
        hourly_rate = float(data.get("hourlyRate", 25.0))
        sitter_account_id = data.get("sitterStripeAccountId") or os.environ.get("DEFAULT_SITTER_ACCOUNT")

        total_cents = int(round(hours * hourly_rate * 100))
        platform_fee_cents = int(round(total_cents * 0.20))

        intent_params = {
            "amount": total_cents,
            "currency": "usd",
            "automatic_payment_methods": {"enabled": True},
            "metadata": {
                "client_name": data.get("clientName", ""),
                "venue": data.get("venue", ""),
                "coords": data.get("coords", ""),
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
    try:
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
