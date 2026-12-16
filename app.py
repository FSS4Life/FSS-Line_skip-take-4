<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SKIP-LINE BY FSS | Bespoke Queue Concierge</title>
    <style>
        :root {
            --camel: #D4A359;
            --camel-light: #FEF6E7;
            --royal-blue: #1D4ED8;
            --royal-blue-dark: #1E3A8A;
            --crimson: #E11D48;
            --crimson-dark: #BE123C;
            --emerald: #059669;
            --obsidian: #0F172A;
            --surface: #FFFFFF;
            --muted: #475569;
        }
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #FEF6E7 0%, #EFF6FF 50%, #FFF1F2 100%);
            color: var(--obsidian);
            margin: 0;
            padding: 0;
            line-height: 1.6;
            display: flex;
            flex-direction: column;
            min-height: 100vh;
        }
        .heritage-stripe {
            height: 9px;
            width: 100%;
            background: repeating-linear-gradient(
                90deg,
                #D4A359 0px, #D4A359 32px,
                #1D4ED8 32px, #1D4ED8 42px,
                #FFFFFF 42px, #FFFFFF 48px,
                #E11D48 48px, #E11D48 56px,
                #FFFFFF 56px, #FFFFFF 62px,
                #0F172A 62px, #0F172A 70px
            );
        }
        .navbar {
            background: linear-gradient(120deg, #0F172A 0%, #1E3A8A 60%, #9F1239 100%);
            padding: 28px 32px;
            text-align: center;
            color: #FFFFFF;
            box-shadow: 0 6px 20px rgba(29, 78, 216, 0.2);
        }
        .brand {
            font-family: Georgia, 'Times New Roman', serif;
            font-size: 30px;
            font-weight: 700;
            letter-spacing: 3.5px;
            color: #FFFFFF;
            text-transform: uppercase;
            margin: 0;
            text-shadow: 0 2px 10px rgba(0,0,0,0.25);
        }
        .brand-sub {
            display: inline-block;
            background: var(--camel);
            color: var(--obsidian);
            font-size: 11px;
            letter-spacing: 2.2px;
            text-transform: uppercase;
            font-weight: 800;
            padding: 4px 14px;
            border-radius: 20px;
            margin-top: 8px;
        }
        .container {
            max-width: 820px;
            width: 100%;
            margin: 34px auto;
            padding: 0 20px;
            flex: 1;
        }
        .tabs {
            display: flex;
            background: var(--surface);
            padding: 6px;
            border-radius: 14px;
            margin-bottom: 28px;
            box-shadow: 0 8px 25px rgba(15, 23, 42, 0.08);
            border: 2px solid var(--royal-blue);
        }
        .tab-btn {
            flex: 1;
            text-align: center;
            padding: 13px 16px;
            background: transparent;
            color: var(--royal-blue);
            border: none;
            font-weight: 800;
            font-size: 12px;
            letter-spacing: 1.4px;
            text-transform: uppercase;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.25s ease;
        }
        .tab-btn.active {
            background: linear-gradient(90deg, var(--royal-blue) 0%, var(--crimson) 100%);
            color: #FFFFFF;
            box-shadow: 0 4px 12px rgba(225, 29, 72, 0.25);
        }
        .card {
            background: var(--surface);
            padding: 30px;
            margin-bottom: 24px;
            border-radius: 16px;
            border: 1px solid #E2E8F0;
            border-top: 5px solid var(--royal-blue);
            box-shadow: 0 12px 32px rgba(29, 78, 216, 0.07);
        }
        .card h3 {
            font-family: Georgia, 'Times New Roman', serif;
            margin-top: 0;
            margin-bottom: 20px;
            font-size: 22px;
            font-weight: 700;
            color: var(--royal-blue-dark);
            border-bottom: 2px solid var(--camel-light);
            padding-bottom: 12px;
        }
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
        .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }
        @media (max-width: 640px) {
            .grid-2, .grid-3 { grid-template-columns: 1fr; }
            .card { padding: 22px; }
        }
        label {
            display: block;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 1.1px;
            text-transform: uppercase;
            color: var(--royal-blue-dark);
            margin-bottom: 7px;
        }
        input, select {
            width: 100%;
            padding: 12px 14px;
            margin-bottom: 18px;
            border: 2px solid #E2E8F0;
            background: #F8FAFC;
            color: var(--obsidian);
            font-family: inherit;
            font-size: 14px;
            font-weight: 500;
            border-radius: 10px;
            transition: all 0.2s;
        }
        input:focus, select:focus {
            outline: none;
            border-color: var(--royal-blue);
            background: #FFFFFF;
            box-shadow: 0 0 0 4px rgba(29, 78, 216, 0.12);
        }
        .ai-box {
            background: linear-gradient(135deg, #EFF6FF 0%, #FEF6E7 100%);
            border: 2px solid var(--royal-blue);
            border-radius: 14px;
            padding: 18px;
            margin-bottom: 24px;
        }
        .ai-reply {
            background: #FFFFFF;
            border-left: 4px solid var(--crimson);
            padding: 12px 14px;
            border-radius: 8px;
            font-size: 13px;
            margin-top: 12px;
            color: var(--obsidian);
            display: none;
        }
        .ai-row { display: flex; gap: 10px; }
        .ai-row input { margin-bottom: 0; }
        .pay-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 10px;
            margin-bottom: 20px;
        }
        @media (max-width: 600px) { .pay-grid { grid-template-columns: repeat(2, 1fr); } }
        .pay-option input[type="radio"] { display: none; }
        .pay-option label {
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 12px 8px;
            border: 2px solid #CBD5E1;
            background: #F8FAFC;
            color: var(--obsidian);
            cursor: pointer;
            margin-bottom: 0;
            font-size: 12px;
            font-weight: 800;
            border-radius: 10px;
            transition: all 0.2s;
        }
        .pay-option input[type="radio"]:checked + label {
            background: linear-gradient(135deg, var(--royal-blue) 0%, var(--crimson) 100%);
            color: #FFFFFF;
            border-color: transparent;
        }
        .ledger-box {
            background: linear-gradient(135deg, #FEF6E7 0%, #EFF6FF 100%);
            border: 2px solid var(--camel);
            border-left: 6px solid var(--crimson);
            border-radius: 12px;
            padding: 18px 20px;
            margin-bottom: 22px;
            font-size: 14px;
        }
        .ledger-row {
            display: flex;
            justify-content: space-between;
            margin-bottom: 6px;
            font-weight: 600;
        }
        .ledger-row.total {
            border-top: 2px dashed var(--camel);
            padding-top: 10px;
            margin-top: 10px;
            margin-bottom: 0;
            font-weight: 800;
            font-size: 16px;
            color: var(--royal-blue);
        }
        .gmap-wrapper {
            position: relative;
            width: 100%;
            border-radius: 14px;
            overflow: hidden;
            border: 2px solid #CBD5E1;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.1);
            margin-bottom: 18px;
            background: #E8EAED;
        }
        .gmap-search-wrap {
            position: absolute;
            top: 12px;
            left: 12px;
            right: 56px;
            z-index: 10;
        }
        .gmap-search-bar {
            display: flex;
            background: #FFFFFF;
            border-radius: 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.22);
            padding: 4px 8px 4px 16px;
            align-items: center;
        }
        .gmap-search-bar input {
            border: none;
            background: transparent;
            margin-bottom: 0;
            padding: 6px 8px;
            font-size: 13px;
            box-shadow: none !important;
        }
        .gmap-search-bar button {
            background: #1A73E8;
            color: #FFFFFF;
            border: none;
            border-radius: 18px;
            padding: 6px 14px;
            font-size: 11px;
            font-weight: 700;
            cursor: pointer;
            white-space: nowrap;
        }
        .gmap-results {
            background: #FFFFFF;
            border-radius: 12px;
            box-shadow: 0 6px 18px rgba(0,0,0,0.2);
            margin-top: 6px;
            max-height: 185px;
            overflow-y: auto;
            display: none;
        }
        .gmap-result-item {
            padding: 10px 14px;
            font-size: 12px;
            color: #202124;
            border-bottom: 1px solid #F1F3F4;
            cursor: pointer;
        }
        .gmap-result-item:hover {
            background: #E8F0FE;
            color: #1A73E8;
        }
        .gmap-result-item:last-child { border-bottom: none; }
        .gmap-zoom-controls {
            position: absolute;
            right: 12px;
            bottom: 42px;
            z-index: 10;
            display: flex;
            flex-direction: column;
            background: #FFFFFF;
            border-radius: 8px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.22);
            overflow: hidden;
        }
        .gmap-zoom-btn {
            width: 34px;
            height: 34px;
            border: none;
            background: #FFFFFF;
            color: #3C4043;
            font-size: 18px;
            font-weight: 700;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .gmap-zoom-btn:hover { background: #F1F3F4; }
        .gmap-zoom-btn:first-child { border-bottom: 1px solid #DADCE0; }
        .gmap-gps-btn {
            position: absolute;
            right: 12px;
            bottom: 120px;
            z-index: 10;
            width: 34px;
            height: 34px;
            border-radius: 8px;
            border: none;
            background: #FFFFFF;
            color: #1A73E8;
            font-size: 16px;
            font-weight: 800;
            box-shadow: 0 2px 6px rgba(0,0,0,0.22);
            cursor: pointer;
        }
        .gmap-presets {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 10px;
        }
        .preset-btn {
            background: #FFFFFF;
            color: #3C4043;
            border: 1px solid #DADCE0;
            padding: 6px 12px;
            border-radius: 16px;
            font-size: 11px;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        }
        .preset-btn:hover {
            background: #E8F0FE;
            color: #1A73E8;
            border-color: #1A73E8;
        }
        #gmap-canvas {
            width: 100%;
            height: 350px;
            display: block;
            cursor: grab;
        }
        #gmap-canvas:active { cursor: grabbing; }
        #stripe-payment-element {
            margin: 18px 0;
            padding: 16px;
            background: #F8FAFC;
            border: 2px solid var(--royal-blue);
            border-radius: 12px;
            display: none;
        }
        .action-btn {
            width: 100%;
            padding: 15px 20px;
            border: none;
            border-radius: 12px;
            font-family: inherit;
            font-size: 13px;
            font-weight: 800;
            letter-spacing: 1.8px;
            text-transform: uppercase;
            cursor: pointer;
            transition: all 0.25s;
        }
        .btn-blue {
            background: linear-gradient(90deg, var(--royal-blue) 0%, var(--crimson) 100%);
            color: #FFFFFF;
            box-shadow: 0 6px 18px rgba(29, 78, 216, 0.25);
        }
        .btn-emerald {
            background: linear-gradient(90deg, #065F46 0%, var(--emerald) 100%);
            color: #FFFFFF;
        }
        .job-card {
            background: #F8FAFC;
            border: 2px solid #CBD5E1;
            border-left: 5px solid var(--royal-blue);
            border-radius: 12px;
            padding: 16px 18px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 14px;
            flex-wrap: wrap;
        }
        .job-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 800;
            text-transform: uppercase;
            background: #FEF3C7;
            color: #92400E;
        }
        .job-badge.claimed {
            background: #D1FAE5;
            color: #065F46;
        }
        .status-msg {
            margin-top: 14px;
            padding: 12px 16px;
            border-radius: 10px;
            font-size: 13px;
            font-weight: 700;
            display: none;
        }
        .status-msg.ok { background: #D1FAE5; color: #065F46; border-left: 4px solid var(--emerald); }
        .status-msg.err { background: #FFE4E6; color: #BE123C; border-left: 4px solid var(--crimson); }
        .hidden { display: none; }
        footer {
            background: linear-gradient(90deg, #0F172A 0%, #1E3A8A 50%, #9F1239 100%);
            color: #FFFFFF;
            text-align: center;
            padding: 26px 20px;
            margin-top: 40px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            border-top: 4px solid var(--camel);
        }
        footer span { color: #FDE68A; }
    </style>
</head>
<body>

<div class="heritage-stripe"></div>
<div class="navbar">
    <h1 class="brand">Skip-Line By FSS</h1>
    <div class="brand-sub">Bespoke On-Demand Queue Concierge</div>
</div>

<div class="container">
    <div class="tabs">
        <button type="button" id="tab-client" class="tab-btn active" onclick="switchTab('client')">Client Reservation Portal</button>
        <button type="button" id="tab-sitter" class="tab-btn" onclick="switchTab('sitter')">Live P2P Jobs &amp; Sitter Payout</button>
    </div>

    <div id="panel-client">
        <div class="ai-box">
            <label style="color: var(--crimson);">FSS Live AI Concierge &bull; Instant Wait &amp; Rate Advisor</label>
            <div class="ai-row">
                <input type="text" id="ai-input" placeholder="Ask e.g., Can I book right now? or How much should I tip?" onkeydown="if(event.key==='Enter'){event.preventDefault();askFSS();}">
                <button type="button" id="ask-btn" class="action-btn btn-blue" style="width: auto; white-space: nowrap; padding: 12px 18px;" onclick="askFSS()">Ask FSS</button>
            </div>
            <div id="ai-reply" class="ai-reply"></div>
        </div>

        <div class="card">
            <h3>Reserve a Private Queue Representative</h3>
            <form id="booking-form" onsubmit="handleBooking(event)">
                <div class="grid-2">
                    <div>
                        <label>Client Full Name</label>
                        <input type="text" id="client-name" placeholder="e.g., Jordan Vance" required>
                    </div>
                    <div>
                        <label>Mobile Number</label>
                        <input type="tel" id="client-phone" placeholder="e.g., (313) 555-0192" required>
                    </div>
                </div>

                <label>Attire &amp; Appearance (For Discreet Handoff)</label>
                <input type="text" id="appearance" placeholder="e.g., Camel trench coat, royal blue sneakers, leather tote" required>

                <div class="grid-2">
                    <div>
                        <label>Establishment or Venue</label>
                        <input type="text" id="venue-name" placeholder="e.g., Somerset Collection" required>
                    </div>
                    <div>
                        <label>Exact Entrance / Queue Point</label>
                        <input type="text" id="location-details" placeholder="e.g., North valet entrance, main door" required>
                    </div>
                </div>

                <div class="grid-3">
                    <div>
                        <label>Hourly Rate (\$/hr)</label>
                        <input type="number" id="rate-input" step="1" min="20" value="40" oninput="calcTotal()" required>
                    </div>
                    <div>
                        <label>Duration (Hrs)</label>
                        <input type="number" id="hours-input" step="0.5" min="0.5" value="1.5" oninput="calcTotal()" required>
                    </div>
                    <div>
                        <label>Concierge Tip (\$)</label>
                        <input type="number" id="tip-input" step="1" min="0" value="10" oninput="calcTotal()" required>
                    </div>
                </div>

                <div class="ledger-box">
                    <div class="ledger-row">
                        <span>Queue Service Subtotal:</span>
                        <span id="subtotal-display">\$60.00</span>
                    </div>
                    <div class="ledger-row">
                        <span>Concierge Tip (100% to Sitter):</span>
                        <span id="tip-display">\$10.00</span>
                    </div>
                    <div class="ledger-row">
                        <span>FSS Platform Fee (20% of Service):</span>
                        <span id="fee-display" style="color: var(--crimson);">\$12.00</span>
                    </div>
                    <div class="ledger-row total">
                        <span>Total Authorization:</span>
                        <span id="total-display">\$70.00</span>
                    </div>
                </div>

                <label>Preferred Digital Wallet / Payment</label>
                <div class="pay-grid">
                    <div class="pay-option">
                        <input type="radio" id="pay-apple" name="payment_method" value="Apple Pay" checked>
                        <label for="pay-apple">Apple Pay</label>
                    </div>
                    <div class="pay-option">
                        <input type="radio" id="pay-google" name="payment_method" value="Google Pay">
                        <label for="pay-google">Google Pay</label>
                    </div>
                    <div class="pay-option">
                        <input type="radio" id="pay-cashapp" name="payment_method" value="Cash App">
                        <label for="pay-cashapp">Cash App</label>
                    </div>
                    <div class="pay-option">
                        <input type="radio" id="pay-venmo" name="payment_method" value="Venmo">
                        <label for="pay-venmo">Venmo</label>
                    </div>
                </div>

                <label>Search Any Place in the World &amp; Drop Pin</label>
                <div class="gmap-presets">
                    <button type="button" class="preset-btn" onclick="jumpToPlace('Rochester Hills, MI', 42.6584, -83.1499, 14)">Rochester Hills</button>
                    <button type="button" class="preset-btn" onclick="jumpToPlace('Downtown Detroit, MI', 42.3314, -83.0458, 15)">Detroit</button>
                    <button type="button" class="preset-btn" onclick="jumpToPlace('Birmingham, MI', 42.5467, -83.2113, 15)">Birmingham</button>
                    <button type="button" class="preset-btn" onclick="jumpToPlace('Times Square, NYC', 40.7580, -73.9855, 16)">Times Square</button>
                    <button type="button" class="preset-btn" onclick="jumpToPlace('Beverly Hills, CA', 34.0736, -118.4004, 15)">Beverly Hills</button>
                    <button type="button" class="preset-btn" onclick="jumpToPlace('London, UK', 51.5074, -0.1278, 14)">London</button>
                </div>

                <div class="gmap-wrapper">
                    <div class="gmap-search-wrap">
                        <div class="gmap-search-bar">
                            <input type="text" id="map-search-input" placeholder="Search any store, restaurant, city, or address worldwide..." oninput="debouncedSearch()" onkeydown="if(event.key==='Enter'){event.preventDefault();searchGlobalPlaces();}">
                            <button type="button" onclick="searchGlobalPlaces()">Search</button>
                        </div>
                        <div id="gmap-results" class="gmap-results"></div>
                    </div>

                    <button type="button" class="gmap-gps-btn" title="Center on My GPS" onclick="useMyLocation()">&#9678;</button>
                    <div class="gmap-zoom-controls">
                        <button type="button" class="gmap-zoom-btn" onclick="changeZoom(1)">+</button>
                        <button type="button" class="gmap-zoom-btn" onclick="changeZoom(-1)">&minus;</button>
                    </div>

                    <canvas id="gmap-canvas" width="760" height="350"></canvas>
                </div>

                <input type="hidden" id="lat-input" value="42.6584">
                <input type="hidden" id="lng-input" value="-83.1499">

                <div id="stripe-payment-element"></div>

                <button type="submit" id="submit-btn" class="action-btn btn-blue">Proceed to Express Checkout</button>
                <div id="booking-status" class="status-msg"></div>
            </form>
        </div>
    </div>

    <div id="panel-sitter" class="hidden">
        <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
                <h3 style="margin:0; border:none; padding:0;">Live P2P Queue Jobs Board</h3>
                <button type="button" class="preset-btn" onclick="loadJobs()">Refresh Jobs</button>
            </div>
            <div class="grid-2" style="margin-bottom: 10px;">
                <div>
                    <label>Your Sitter Name (To Claim Jobs)</label>
                    <input type="text" id="sitter-name-input" placeholder="e.g., Alex M." style="margin-bottom: 8px;">
                </div>
            </div>
            <div id="jobs-list"><p style="color: var(--muted); font-size: 13px;">Loading open P2P requests from cloud...</p></div>
        </div>

        <div class="card" style="border-top-color: var(--crimson);">
            <h3>Concierge Partner Onboarding (80% Payout + 100% Tips)</h3>
            <p style="font-size: 14px; color: var(--muted); margin-bottom: 16px;">
                Connect your bank account or debit card via <strong>Stripe Express</strong> to receive instant automatic payouts (80% of every hourly booking plus 100% of client tips).
            </p>
            <label>Partner Invite Code</label>
            <input type="password" id="invite-code-input" placeholder="Enter FSS Partner Code (Default: FSS2026)">
            <button type="button" class="action-btn btn-emerald" onclick="startOnboarding()">Connect Payout Account with Stripe</button>
            <div id="onboard-status" class="status-msg"></div>
        </div>
    </div>
</div>

<footer>
    &copy; 2026 <span>Skip-Line By FSS</span> &bull; All Rights Reserved &bull; Private Queue Concierge
</footer>

<script>
    const STRIPE_PUB_KEY = "{{ stripe_pub_key }}";
    let stripe = null;
    let elements = null;
    let paymentReady = false;

    (function loadStripeDynamically() {
        if (!STRIPE_PUB_KEY || STRIPE_PUB_KEY.includes("replace")) return;
        const s = document.createElement('script');
        s.src = 'https://' + ['js', 'stripe', 'com'].join('.') + '/v3/';
        s.onload = () => {
            if (typeof Stripe !== 'undefined') stripe = Stripe(STRIPE_PUB_KEY);
        };
        document.head.appendChild(s);
    })();

    function switchTab(tab) {
        document.getElementById('panel-client').classList.toggle('hidden', tab !== 'client');
        document.getElementById('panel-sitter').classList.toggle('hidden', tab !== 'sitter');
        document.getElementById('tab-client').classList.toggle('active', tab === 'client');
        document.getElementById('tab-sitter').classList.toggle('active', tab === 'sitter');
        if (tab === 'sitter') loadJobs();
    }

    function calcTotal() {
        const rate = parseFloat(document.getElementById('rate-input').value) || 0;
        const hrs = parseFloat(document.getElementById('hours-input').value) || 0;
        const tip = parseFloat(document.getElementById('tip-input').value) || 0;
        const sub = rate * hrs;
        const fee = sub * 0.20;
        const total = sub + tip;
        document.getElementById('subtotal-display').innerText = '\$' + sub.toFixed(2);
        document.getElementById('tip-display').innerText = '\$' + tip.toFixed(2);
        document.getElementById('fee-display').innerText = '\$' + fee.toFixed(2);
        document.getElementById('total-display').innerText = '\$' + total.toFixed(2);
    }

    const tileCache = {};
    let searchTimer = null;
    let mapState = {
        placeName: 'Rochester Hills, MI',
        centerLat: 42.6584,
        centerLng: -83.1499,
        pinLat: 42.6584,
        pinLng: -83.1499,
        zoom: 14,
        dragging: false,
        dragStartX: 0,
        dragStartY: 0,
        movedDuringDrag: false
    };

    function latLngToWorldPixel(lat, lng, zoom) {
        const scale = 256 * Math.pow(2, zoom);
        const x = ((lng + 180) / 360) * scale;
        const sinLat = Math.sin((lat * Math.PI) / 180);
        const y = (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale;
        return { x, y };
    }

    function worldPixelToLatLng(x, y, zoom) {
        const scale = 256 * Math.pow(2, zoom);
        const lng = (x / scale) * 360 - 180;
        const n = Math.PI - (2 * Math.PI * y) / scale;
        const lat = (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)));
        return { lat, lng };
    }

    function getMapTile(z, x, y) {
        const maxTile = Math.pow(2, z);
        if (y < 0 || y >= maxTile) return null;
        const wrappedX = ((x % maxTile) + maxTile) % maxTile;
        const key = `\${z}/wrappedX/{y}`;
        if (tileCache[key]) return tileCache[key];

        const img = new Image();
        img.crossOrigin = 'anonymous';
        const sub = ['a', 'b', 'c'][Math.abs(wrappedX + y) % 3];
        const host = ['tile', 'openstreetmap', 'org'].join('.');
        img.src = `https://sub.{host}/z/{wrappedX}/\({y}.png`; img.onload = () => renderRealMap(); tileCache[key] = img; return img; }  function jumpToPlace(name, lat, lng, zoomLevel = 15) { mapState.placeName = name; mapState.centerLat = lat; mapState.centerLng = lng; mapState.pinLat = lat; mapState.pinLng = lng; mapState.zoom = zoomLevel; document.getElementById('lat-input').value = lat.toFixed(5); document.getElementById('lng-input').value = lng.toFixed(5); document.getElementById('gmap-results').style.display = 'none'; renderRealMap(); }  function debouncedSearch() { clearTimeout(searchTimer); searchTimer = setTimeout(searchGlobalPlaces, 450); }  async function searchGlobalPlaces() { const query = document.getElementById('map-search-input').value.trim(); const resultsBox = document.getElementById('gmap-results'); if (query.length < 2) { resultsBox.style.display = 'none'; return; } try { const geoHost = ['nominatim', 'openstreetmap', 'org'].join('.'); const url = `https://\){geoHost}/search?format=json&limit=5&q=\({encodeURIComponent(query)}`; const res = await fetch(url); const places = await res.json(); if (!places \vert{}\vert{} places.length === 0) { resultsBox.innerHTML = '<div class="gmap-result-item">No matching places found — try adding city or state.</div>'; resultsBox.style.display = 'block'; return; } resultsBox.innerHTML = ''; places.forEach(p => { const div = document.createElement('div'); div.className = 'gmap-result-item'; div.innerText = p.display_name; div.onclick = () => { const shortName = p.display_name.split(',').slice(0, 2).join(','); document.getElementById('map-search-input').value = shortName; jumpToPlace(shortName, parseFloat(p.lat), parseFloat(p.lon), 16); }; resultsBox.appendChild(div); }); resultsBox.style.display = 'block'; } catch (err) { resultsBox.style.display = 'none'; } }  async function reverseLookupName(lat, lng) { try { const geoHost = ['nominatim', 'openstreetmap', 'org'].join('.'); const res = await fetch(`https://\){geoHost}/reverse?format=json&lat=\({lat}&lon=\){lng}`);
            const data = await res.json();
            if (data && data.display_name) {
                mapState.placeName = data.display_name.split(',').slice(0, 2).join(',');
                renderRealMap();
            }
        } catch (e) {}
    }

    function changeZoom(delta) {
        mapState.zoom = Math.max(3, Math.min(18, mapState.zoom + delta));
        renderRealMap();
    }

    function useMyLocation() {
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(pos => {
                jumpToPlace('Current GPS Location', pos.coords.latitude, pos.coords.longitude, 16);
                reverseLookupName(pos.coords.latitude, pos.coords.longitude);
            });
        }
    }

    function renderRealMap() {
        const canvas = document.getElementById('gmap-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        const w = canvas.width;
        const h = canvas.height;
        const z = mapState.zoom;

        ctx.fillStyle = '#E8EAED';
        ctx.fillRect(0, 0, w, h);

        const centerPx = latLngToWorldPixel(mapState.centerLat, mapState.centerLng, z);
        const topLeftX = centerPx.x - w / 2;
        const topLeftY = centerPx.y - h / 2;

        const startTileX = Math.floor(topLeftX / 256);
        const startTileY = Math.floor(topLeftY / 256);
        const endTileX = Math.floor((topLeftX + w) / 256);
        const endTileY = Math.floor((topLeftY + h) / 256);

        for (let tx = startTileX; tx <= endTileX; tx++) {
            for (let ty = startTileY; ty <= endTileY; ty++) {
                const tile = getMapTile(z, tx, ty);
                if (tile && tile.complete && tile.naturalWidth > 0) {
                    const drawX = Math.round(tx * 256 - topLeftX);
                    const drawY = Math.round(ty * 256 - topLeftY);
                    ctx.drawImage(tile, drawX, drawY, 256, 256);
                }
            }
        }

        const pinWorld = latLngToWorldPixel(mapState.pinLat, mapState.pinLng, z);
        const px = pinWorld.x - topLeftX;
        const py = pinWorld.y - topLeftY;

        ctx.beginPath();
        ctx.ellipse(px, py, 8, 4, 0, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(0, 0, 0, 0.28)';
        ctx.fill();

        ctx.fillStyle = '#EA4335';
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.bezierCurveTo(px - 16, py - 18, px - 16, py - 36, px, py - 36);
        ctx.bezierCurveTo(px + 16, py - 36, px + 16, py - 18, px, py);
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = '#B31412';
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(px, py - 24, 5.5, 0, Math.PI * 2);
        ctx.fillStyle = '#811411';
        ctx.fill();

        const labelText = `mapState.placeName ({mapState.pinLat.toFixed(4)}, \({mapState.pinLng.toFixed(4)})`; ctx.font = 'bold 11px sans-serif'; const textWidth = ctx.measureText(labelText).width; const boxW = textWidth + 20; const boxX = Math.max(10, Math.min(w - boxW - 10, px - boxW / 2)); const boxY = Math.max(58, py - 68);  ctx.fillStyle = '#FFFFFF'; ctx.shadowColor = 'rgba(0,0,0,0.25)'; ctx.shadowBlur = 6; ctx.beginPath(); ctx.roundRect(boxX, boxY, boxW, 24, 12); ctx.fill(); ctx.shadowBlur = 0;  ctx.fillStyle = '#202124'; ctx.fillText(labelText, boxX + 10, boxY + 16);  ctx.fillStyle = 'rgba(255, 255, 255, 0.92)'; ctx.fillRect(0, h - 25, w, 25); ctx.fillStyle = '#3C4043'; ctx.font = '600 11px sans-serif'; ctx.fillText('Click anywhere on the street map to drop pin  •  Drag to pan  •  Zoom: ' + z + 'x', 14, h - 8); }  async function askFSS() { const input = document.getElementById('ai-input'); const replyBox = document.getElementById('ai-reply'); const btn = document.getElementById('ask-btn'); const msg = input.value.trim(); if (!msg) return;  replyBox.style.display = 'block'; replyBox.innerText = 'Consulting FSS Concierge...'; btn.disabled = true;  try { const res = await fetch('/api/fss-chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: msg }) }); const data = await res.json(); replyBox.innerText = data.reply \vert{}\vert{} 'FSS Concierge is ready to assist.'; } catch (err) { replyBox.innerText = 'FSS Concierge: Recommended rate is $40/hr for standard venues and $60/hr for VIP lines.'; } finally { btn.disabled = false; } }  async function handleBooking(e) { e.preventDefault(); const statusBox = document.getElementById('booking-status'); const submitBtn = document.getElementById('submit-btn');  const rate = parseFloat(document.getElementById('rate-input').value) \vert{}\vert{} 40; const hrs = parseFloat(document.getElementById('hours-input').value) \vert{}\vert{} 1; const tip = parseFloat(document.getElementById('tip-input').value) \vert{}\vert{} 0; const effectiveRate = rate + (tip / hrs); const coords = `\){mapState.placeName} (mapState.pinLat.toFixed(5), {mapState.pinLng.toFixed(5)})`;
        const payMethod = document.querySelector('input[name="payment_method"]:checked')?.value || 'Apple Pay';

        await fetch('/api/bookings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                clientName: document.getElementById('client-name').value,
                clientPhone: document.getElementById('client-phone').value,
                appearance: document.getElementById('appearance').value,
                venue: document.getElementById('venue-name').value,
                locationDetails: document.getElementById('location-details').value,
                coords: coords,
                hours: hrs,
                hourlyRate: rate,
                tip: tip,
                paymentMethod: payMethod
            })
        });

        if (!stripe) {
            statusBox.className = 'status-msg ok';
            statusBox.style.display = 'block';
            statusBox.innerText = 'Reservation Saved to Cloud & Posted to Live P2P Jobs Board at ' + coords + '!';
            return;
        }

        if (!paymentReady) {
            submitBtn.innerText = 'Loading Secure Wallet Checkout...';
            const res = await fetch('/api/create-payment-intent', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    hours: hrs,
                    hourlyRate: effectiveRate,
                    clientName: document.getElementById('client-name').value,
                    venue: document.getElementById('venue-name').value,
                    coords: coords
                })
            });
            const data = await res.json();
            if (data.error) {
                statusBox.className = 'status-msg err';
                statusBox.style.display = 'block';
                statusBox.innerText = 'Payment Setup Notice: ' + data.error;
                submitBtn.innerText = 'Proceed to Express Checkout';
                return;
            }
            elements = stripe.elements({ clientSecret: data.clientSecret });
            const paymentElement = elements.create('payment');
            const container = document.getElementById('stripe-payment-element');
            container.style.display = 'block';
            paymentElement.mount('#stripe-payment-element');
            paymentReady = true;
            submitBtn.innerText = 'Confirm & Pay Now';
        } else {
            submitBtn.innerText = 'Processing Payment...';
            const { error } = await stripe.confirmPayment({
                elements,
                confirmParams: { return_url: window.location.origin + '/?paid=true' }
            });
            if (error) {
                statusBox.className = 'status-msg err';
                statusBox.style.display = 'block';
                statusBox.innerText = error.message;
                submitBtn.innerText = 'Confirm & Pay Now';
            }
        }
    }

    async function loadJobs() {
        const list = document.getElementById('jobs-list');
        try {
            const res = await fetch('/api/bookings');
            const data = await res.json();
            if (!data.bookings || data.bookings.length === 0) {
                list.innerHTML = '<p style="color: var(--muted); font-size: 13px;">No open queue reservations yet. Submit a test booking on the Client tab to see it appear here live!</p>';
                return;
            }
            list.innerHTML = '';
            data.bookings.forEach(job => {
                const sitterTakeHome = (job.hours * job.hourly_rate * 0.80 + (job.tip || 0)).toFixed(2);
                const isPending = job.status === 'pending';
                const card = document.createElement('div');
                card.className = 'job-card';
                card.innerHTML = `
                    <div>
                        <div style="font-weight:800; font-size:15px; color:#0F172A;">\({job.venue} &bull; <span style="color:#059669;">Earn \)\${sitterTakeHome}</span></div>
                        <div style="font-size:12px; color:#475569;">\({job.location_details \vert{}\vert{} ''} &bull; \){job.coords}</div>
                        <div style="font-size:12px;
