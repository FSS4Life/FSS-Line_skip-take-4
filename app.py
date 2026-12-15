@app.route("/api/fss-chat", methods=["POST"])
def fss_chat():
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()
    q = user_message.lower()

    if client:
        try:
            prompt = (
                "You are FSS, a luxury personal queue concierge for 'Skip-Line By FSS'. "
                "Answer the user's exact question concisely and politely. "
                f"User says: {user_message}"
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            return jsonify({"reply": response.text})
        except Exception:
            pass

    if "tip" in q or "gratuity" in q:
        reply = "For a 1-hour queue reservation, a $5 to $15 tip is customary (100% of your tip goes directly to your representative). For VIP events, cold weather, or multi-hour waits, $15–$25+ is appreciated."
    elif "name" in q or "who" in q or "what is this" in q:
        reply = "Welcome to Skip-Line By FSS — your bespoke on-demand queue concierge. We dispatch verified representatives to hold your spot in line."
    elif "fee" in q or "commission" in q or "cut" in q or "20%" in q:
        reply = "Skip-Line By FSS retains a 20% platform service fee on the hourly rate, while 80% of the hourly rate plus 100% of your tip goes directly to your representative."
    elif "pay" in q or "apple" in q or "google" in q or "venmo" in q or "cash app" in q:
        reply = "We accept Apple Pay, Google Pay, Cash App, Venmo, and all major credit or debit cards at checkout."
    elif "rate" in q or "price" in q or "cost" in q or "charge" in q or "hour" in q:
        reply = "For standard restaurant or retail queues, we recommend $35–$45/hr. For high-demand club, concert, or VIP lines, $55–$75/hr attracts immediate top-tier representatives."
    elif "how" in q or "work" in q:
        reply = "Search your venue on the map below, drop a pin where your representative should stand, choose your rate and payment method, and we will alert you right before reaching the front."
    else:
        reply = f"Regarding '{user_message}': Our concierge team recommends $40/hr with a $10 tip for standard queues, and you can customize your exact location, duration, and alert preference below."

    return jsonify({"reply": reply})
