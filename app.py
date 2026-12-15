import os
import stripe
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

# Load keys from Render Environment Variables
stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = os.environ.get("STRIPE_PUBLISHABLE_KEY", "pk_test_replace_with_your_key")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
is_vertex_key = bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AQ."))
client = genai.Client(api_key=GEMINI_API_KEY, vertexai=is_vertex_key) if GEMINI_API_KEY else None


@app.route("/")
def home():
@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()
    q = user_message.lower()

    if client:
        try:
            prompt = (
                "You are FSS, a luxury personal queue concierge for 'Skip-Line By FSS'. "
                "Keep answers concise, polished, and helpful. "
                f"User says: {user_message}"
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            return jsonify({"reply": response.text})
        except Exception:
            pass

    if "name" in q or "who" in q or "what is this" in q:
        reply = "Welcome to Skip-Line By FSS — your bespoke on-demand queue concierge. We dispatch verified representatives to hold your spot in line."
    elif "rate" in q or "price" in q or "cost" in q or "charge" in q or "hour" in q:
        reply = "For standard restaurant or retail queues, we recommend $35–$45/hr. For high-demand club, concert, or VIP lines, $55–$75/hr attracts immediate top-tier representatives."
    elif "how" in q or "work" in q:
        reply = "Pin your venue's exact queue spot on the map below, select your rate and payment method, and your representative will hold your place and alert you before reaching the front."
    else:
        reply = "At your service from Skip-Line By FSS. Reserving a representative at $40/hr for 1.5 to 2 hours ensures a seamless, zero-wait arrival."

    return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({
            "reply": f"FSS Concierge API Notice: {str(e)}"
        }), 500

    except Exception:
        return jsonify({
            "reply": "FSS Concierge is momentarily attending another client. Please proceed with your reservation below."
        }), 500


# 2. STRIPE CONNECT PAYMENT INTENT (20% AUTOMATIC PLATFORM CUT)
# Supports Apple Pay, Google Pay, Cash App Pay, Link & Cards automatically
@app.route("/api/create-payment-intent", methods=["POST"])
def create_payment_intent():
    try:
        data = request.get_json() or {}
        hours = float(data.get("hours", 1))
        hourly_rate = float(data.get("hourlyRate", 25.0))
        sitter_account_id = data.get("sitterStripeAccountId") or os.environ.get("DEFAULT_SITTER_ACCOUNT")

        total_cents = int(round(hours * hourly_rate * 100))
        platform_fee_cents = int(round(total_cents * 0.20))  # 20% automatic cut to you

        intent_params = {
            "amount": total_cents,
            "currency": "usd",
            # Automatically presents Apple Pay, Google Pay, Cash App Pay & Cards
            "automatic_payment_methods": {"enabled": True},
            "metadata": {
                "client_name": data.get("clientName", ""),
                "venue": data.get("venue", ""),
                "coords": data.get("coords", ""),
            },
        }

        # Automatically route 20% to your Stripe balance & 80% to the sitter
        if sitter_account_id:
            intent_params["application_fee_amount"] = platform_fee_cents
            intent_params["transfer_data"] = {"destination": sitter_account_id}

        intent = stripe.PaymentIntent.create(**intent_params)
        return jsonify({"clientSecret": intent.client_secret})

    except Exception as e:
        return jsonify({"error": str(e)}), 400


# 3. SITTER ONBOARDING LINK (SO SITTERS CAN RECEIVE THEIR 80%)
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
