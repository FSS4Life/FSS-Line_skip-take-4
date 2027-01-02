var STRIPE_PUB_KEY = window.FSS_STRIPE_KEY || "";
var stripe = null;
if (typeof Stripe !== "undefined" && STRIPE_PUB_KEY && STRIPE_PUB_KEY.indexOf("replace") === -1) {
    stripe = Stripe(STRIPE_PUB_KEY);
}
var elements = null;
var currentClientSecret = null;
var chatHistory = [];
var activeMissionJobId = null;
var USD = String.fromCharCode(36);

function switchTab(tab) {
    var allTabs = ["home", "client", "track", "sitter", "admin", "about"];
    for (var i = 0; i < allTabs.length; i++) {
        var t = allTabs[i];
        var panel = document.getElementById("panel-" + t);
        var btn = document.getElementById("tab-" + t);
        if (panel) panel.classList.toggle("hidden", t !== tab);
        if (btn) btn.classList.toggle("active", t === tab);
    }
    if (tab === "client") drawMap();
    if (tab === "sitter") loadJobs();
    if (tab === "track" && document.getElementById("track-id-input").value) refreshTracker();
}

function showStatus(elId, msg, isOk) {
    var el = document.getElementById(elId);
    if (!el) return;
    el.textContent = msg;
    el.className = "status-msg " + (isOk ? "ok" : "err");
    el.style.display = "block";
}

function escapeHtml(str) {
    return String(str || "").replace(/[&<>"']/g, function(m) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[m];
    });
}

function calcTotal() {
    var rate = Math.max(20, parseFloat(document.getElementById("rate-input").value) || 0);
    var hours = Math.max(0.5, parseFloat(document.getElementById("hours-input").value) || 0);
    var tip = Math.max(0, parseFloat(document.getElementById("tip-input").value) || 0);
    var subtotal = rate * hours;
    var fee = subtotal * 0.20;
    var total = subtotal + tip;
    document.getElementById("subtotal-display").textContent = USD + subtotal.toFixed(2);
    document.getElementById("tip-display").textContent = USD + tip.toFixed(2);
    document.getElementById("fee-display").textContent = USD + fee.toFixed(2);
    document.getElementById("total-display").textContent = USD + total.toFixed(2);
}

function quickAsk(text) {
    document.getElementById("ai-input").value = text;
    askFSS();
}

async function askFSS() {
    var input = document.getElementById("ai-input");
    var msg = input.value.trim();
    if (!msg) return;
    var log = document.getElementById("ai-chat-log");
    log.style.display = "flex";
    log.innerHTML += '<div class="ai-msg-user">' + escapeHtml(msg) + '</div>';
    input.value = "";
    log.scrollTop = log.scrollHeight;
    try {
        var res = await fetch("/api/fss-chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: msg, history: chatHistory })
        });
        var data = await res.json();
        var reply = data.reply || "How can I assist with your queue today?";
        chatHistory.push({ role: "user", content: msg }, { role: "assistant", content: reply });
        log.innerHTML += '<div class="ai-msg-bot">' + escapeHtml(reply) + '</div>';
        log.scrollTop = log.scrollHeight;
    } catch (err) {
        log.innerHTML += '<div class="ai-msg-bot">Connection issue. Please try again.</div>';
    }
}

var mapLat = 42.6584;
var mapLng = -83.1499;
var mapZoom = 14;
var mapLabel = "Rochester Hills, MI";
var tileCache = {};

function latLngToTile(lat, lng, zoom) {
    var n = Math.pow(2, zoom);
    var x = ((lng + 180) / 360) * n;
    var latRad = (lat * Math.PI) / 180;
    var y = ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n;
    return { x: x, y: y };
}

function tileToLatLng(x, y, zoom) {
    var n = Math.pow(2, zoom);
    var lng = (x / n) * 360 - 180;
    var latRad = Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / n)));
    var lat = (latRad * 180) / Math.PI;
    return { lat: lat, lng: lng };
}

function drawMap() {
    var canvas = document.getElementById("gmap-canvas");
    if (!canvas) return;
    var ctx = canvas.getContext("2d");
    var w = canvas.width;
    var h = canvas.height;
    var tileSize = 256;
    ctx.fillStyle = "#E8EAED";
    ctx.fillRect(0, 0, w, h);

    var centerTile = latLngToTile(mapLat, mapLng, mapZoom);
    var centerPxX = centerTile.x * tileSize;
    var centerPxY = centerTile.y * tileSize;
    var startTileX = Math.floor((centerPxX - w / 2) / tileSize);
    var endTileX = Math.floor((centerPxX + w / 2) / tileSize);
    var startTileY = Math.floor((centerPxY - h / 2) / tileSize);
    var endTileY = Math.floor((centerPxY + h / 2) / tileSize);
    var maxTile = Math.pow(2, mapZoom);
    var tileHost = "https://tile." + "openstreetmap.org/";

    for (var tx = startTileX; tx <= endTileX; tx++) {
        for (var ty = startTileY; ty <= endTileY; ty++) {
            if (ty < 0 || ty >= maxTile) continue;
            var wrappedX = ((tx % maxTile) + maxTile) % maxTile;
            var key = mapZoom + "/" + wrappedX + "/" + ty;
            var drawX = Math.round(w / 2 + (tx * tileSize - centerPxX));
            var drawY = Math.round(h / 2 + (ty * tileSize - centerPxY));
            var cached = tileCache[key];
            if (cached && cached.complete && cached.naturalWidth > 0) {
                ctx.drawImage(cached, drawX, drawY, tileSize, tileSize);
            } else {
                ctx.strokeStyle = "#CBD5E1";
                ctx.strokeRect(drawX, drawY, tileSize, tileSize);
                if (!cached) {
                    var img = new Image();
                    img.crossOrigin = "anonymous";
                    img.onload = function() { drawMap(); };
                    img.src = tileHost + mapZoom + "/" + wrappedX + "/" + ty + ".png";
                    tileCache[key] = img;
                }
            }
        }
    }

    var cx = w / 2;
    var cy = h / 2;
    ctx.fillStyle = "rgba(225, 29, 72, 0.22)";
    ctx.beginPath();
    ctx.arc(cx, cy, 24, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#E11D48";
    ctx.beginPath();
    ctx.arc(cx, cy - 12, 13, 0, Math.PI * 2);
    ctx.fill();
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = "#FFFFFF";
    ctx.stroke();
    ctx.fillStyle = "#FFFFFF";
    ctx.beginPath();
    ctx.arc(cx, cy - 12, 4.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
    ctx.fillRect(10, h - 36, Math.min(w - 20, 470), 26);
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "bold 12px sans-serif";
    ctx.fillText("PIN: " + mapLabel + " (" + mapLat.toFixed(4) + ", " + mapLng.toFixed(4) + ")", 18, h - 19);
}

function jumpToPlace(name, lat, lng, zoom) {
    mapLabel = name;
    mapLat = lat;
    mapLng = lng;
    mapZoom = zoom || 15;
    document.getElementById("lat-input").value = lat.toFixed(6);
    document.getElementById("lng-input").value = lng.toFixed(6);
    if (!document.getElementById("venue-name").value) {
        document.getElementById("venue-name").value = name.split(",")[0];
    }
    drawMap();
}

function changeZoom(delta) {
    mapZoom = Math.min(18, Math.max(4, mapZoom + delta));
    drawMap();
}

function useMyLocation() {
    if (!navigator.geolocation) return alert("GPS not supported in this browser.");
    navigator.geolocation.getCurrentPosition(function(pos) {
        jumpToPlace("My Live GPS Location", pos.coords.latitude, pos.coords.longitude, 16);
    }, function() {
        alert("Please allow location permissions to center on your GPS.");
    });
}

async function searchGlobalPlaces() {
    var q = document.getElementById("map-search-input").value.trim();
    var box = document.getElementById("gmap-results");
    if (!q) return;
    box.style.display = "block";
    box.innerHTML = '<div class="gmap-result-item">Searching worldwide...</div>';
    var searchBase = "https://nominatim." + "openstreetmap.org/search?format=json&limit=5&q=";
    try {
        var res = await fetch(searchBase + encodeURIComponent(q));
        var places = await res.json();
        if (!places.length) {
            box.innerHTML = '<div class="gmap-result-item">No results found.</div>';
            return;
        }
        box.innerHTML = places.map(function(p) {
            var safeName = escapeHtml(p.display_name).replace(/'/g, "");
            return '<div class="gmap-result-item" onclick="selectPlace(\'' + safeName + '\', ' + p.lat + ', ' + p.lon + ')">' +
                escapeHtml(p.display_name) + '</div>';
        }).join("");
    } catch (e) {
        box.innerHTML = '<div class="gmap-result-item">Search error. Try again.</div>';
    }
}

function selectPlace(name, lat, lng) {
    document.getElementById("gmap-results").style.display = "none";
    jumpToPlace(name.slice(0, 48), parseFloat(lat), parseFloat(lng), 16);
}

async function handleBooking(e) {
    e.preventDefault();
    var btn = document.getElementById("submit-btn");
    btn.disabled = true;
    var payRadio = document.querySelector("input[name='payment_method']:checked");
    var payload = {
        clientName: document.getElementById("client-name").value.trim(),
        clientPhone: document.getElementById("client-phone").value.trim(),
        appearance: document.getElementById("appearance").value.trim(),
        venue: document.getElementById("venue-name").value.trim(),
        locationDetails: document.getElementById("location-details").value.trim(),
        hourlyRate: parseFloat(document.getElementById("rate-input").value),
        hours: parseFloat(document.getElementById("hours-input").value),
        tip: parseFloat(document.getElementById("tip-input").value) || 0,
        paymentMethod: payRadio ? payRadio.value : "Apple Pay",
        coords: document.getElementById("lat-input").value + ", " + document.getElementById("lng-input").value
    };
    try {
        if (stripe && !currentClientSecret) {
            btn.textContent = "Initializing Secure Checkout...";
            var piRes = await fetch("/api/create-payment-intent", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            var piData = await piRes.json();
            if (!piRes.ok) throw new Error(piData.error || "Payment initialization failed.");
            currentClientSecret = piData.clientSecret;
            var payBox = document.getElementById("stripe-payment-element");
            payBox.style.display = "block";
            elements = stripe.elements({ clientSecret: currentClientSecret });
            elements.create("payment").mount("#stripe-payment-element");
            btn.textContent = "Confirm & Authorize Payment";
            btn.disabled = false;
            showStatus("booking-status", "Complete your payment details above, then click Confirm & Authorize Payment.", true);
            return;
        }
        if (stripe && elements) {
            btn.textContent = "Processing Payment...";
            var result = await stripe.confirmPayment({ elements: elements, redirect: "if_required" });
            if (result.error) throw new Error(result.error.message);
            if (result.paymentIntent) payload.paymentIntentId = result.paymentIntent.id;
        }
        btn.textContent = "Dispatching Queue Representative...";
        var saveRes = await fetch("/api/bookings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        var saveData = await saveRes.json();
        if (!saveRes.ok) throw new Error(saveData.error || "Failed to save booking.");
        localStorage.setItem("fss_last_booking_id", saveData.id);
        localStorage.setItem("fss_last_pin", saveData.handoffPin);
        document.getElementById("track-id-input").value = saveData.id;
        document.getElementById("track-pin-input").value = saveData.handoffPin;
        currentClientSecret = null;
        elements = null;
        document.getElementById("stripe-payment-element").style.display = "none";
        showStatus("booking-status", "Confirmed! Booking #" + saveData.id + " | Handoff PIN: " + saveData.handoffPin + ". Opening Live Tracker...", true);
        setTimeout(function() { switchTab("track"); }, 1400);
    } catch (err) {
        showStatus("booking-status", err.message, false);
    } finally {
        btn.disabled = false;
        if (!currentClientSecret) btn.textContent = "Proceed to Express Checkout";
    }
}

async function refreshTracker() {
    var id = document.getElementById("track-id-input").value.trim();
    var pin = document.getElementById("track-pin-input").value.trim();
    if (!id || !pin) return showStatus("tracker-status", "Enter both Booking ID and your 4-digit Handoff PIN.", false);
    try {
        var res = await fetch("/api/bookings/" + id + "/track?pin=" + encodeURIComponent(pin));
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Unable to load reservation.");
        var b = data.booking;
        document.getElementById("tracker-active-box").classList.remove("hidden");
        document.getElementById("display-handoff-pin").textContent = b.handoff_pin;
        var stageMap = { "waiting_for_sitter": 1, "en_route": 2, "in_line": 3, "near_front": 4, "completed": 4 };
        var currentStep = stageMap[b.queue_stage] || 0;
        var stepIds = ["step-waiting", "step-enroute", "step-inline", "step-nearfront"];
        for (var i = 0; i < stepIds.length; i++) {
            document.getElementById(stepIds[i]).classList.toggle("active", i + 1 <= currentStep);
        }
        document.getElementById("tracker-details-box").innerHTML =
            '<div class="ledger-row"><span>Venue:</span><span>' + escapeHtml(b.venue) + '</span></div>' +
            '<div class="ledger-row"><span>Status:</span><span style="text-transform:uppercase; color:var(--royal-blue);">' + escapeHtml(b.status) + '</span></div>' +
            '<div class="ledger-row"><span>Assigned Representative:</span><span>' + escapeHtml(b.sitter_name || "Matching nearby FSS rep...") + '</span></div>' +
            '<div class="ledger-row"><span>Live Sitter GPS:</span><span>' + escapeHtml(b.sitter_coords || "Waiting for sitter GPS broadcast") + '</span></div>' +
            '<div class="ledger-row total"><span>Total Paid:</span><span>' + USD + Number(b.total_paid).toFixed(2) + '</span></div>';
        document.getElementById("tracker-status").style.display = "none";
    } catch (err) {
        showStatus("tracker-status", err.message, false);
    }
}

async function cancelAndRefund() {
    var id = document.getElementById("track-id-input").value.trim();
    var pin = document.getElementById("track-pin-input").value.trim();
    if (!confirm("Cancel this reservation and issue a full automatic refund?")) return;
    try {
        var res = await fetch("/api/bookings/" + id + "/cancel", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ pin: pin })
        });
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Refund failed.");
        showStatus("tracker-status", "Reservation #" + id + " cancelled. Refund ID: " + (data.refundId || "Processed"), true);
        refreshTracker();
    } catch (err) {
        showStatus("tracker-status", err.message, false);
    }
}

async function loadJobs() {
    var container = document.getElementById("jobs-list");
    try {
        var res = await fetch("/api/bookings");
        var data = await res.json();
        var bookings = data.bookings || [];
        if (!bookings.length) {
            container.innerHTML = '<p style="color:var(--muted); font-size:13px;">No queue requests posted yet.</p>';
            return;
        }
        container.innerHTML = bookings.map(function(b) {
            var takeHome = (Number(b.hours) * Number(b.hourly_rate) * 0.80) + Number(b.tip || 0);
            var isPending = b.status === "pending";
            var badgeClass = b.status === "completed" ? "completed" : (b.status === "cancelled" ? "cancelled" : (isPending ? "" : "claimed"));
            var safeVenue = escapeHtml(b.venue).replace(/'/g, "");
            var actionBtn = isPending
                ? '<button type="button" class="action-btn btn-emerald" style="padding:10px 16px;" onclick="claimJob(' + b.id + ')">Claim Job</button>'
                : '<button type="button" class="preset-btn" onclick="openMission(' + b.id + ', \'' + safeVenue + '\')">Open Controls</button>';
            return '<div class="job-card"><div>' +
                '<div style="font-weight:800; font-size:15px; color:var(--obsidian);">#' + b.id + ' &bull; ' + escapeHtml(b.venue) +
                '<span class="job-badge ' + badgeClass + '" style="margin-left:8px;">' + escapeHtml(b.status) + '</span></div>' +
                '<div style="font-size:12.5px; color:var(--muted); margin-top:3px;">' + escapeHtml(b.location_details || "") +
                ' &bull; ' + b.hours + ' hrs @ ' + USD + Number(b.hourly_rate).toFixed(0) + '/hr + ' + USD + Number(b.tip || 0).toFixed(0) + ' tip</div>' +
                '<div class="payout-pill">Your Net Payout (80% + 100% Tip): ' + USD + takeHome.toFixed(2) + '</div>' +
                '</div><div>' + actionBtn + '</div></div>';
        }).join("");
    } catch (err) {
        container.innerHTML = '<p style="color:var(--crimson);">Failed to load jobs.</p>';
    }
}

async function claimJob(bookingId) {
    var sitterName = document.getElementById("sitter-name-input").value.trim();
    var accessCode = document.getElementById("sitter-code-input").value.trim();
    var sitterStripeId = document.getElementById("sitter-acct-input").value.trim();
    if (!sitterName) return alert("Enter your Sitter Name at the top of the board first.");
    if (!accessCode) return alert("Enter your Partner Invite Code (e.g., FSS2026).");
    try {
        var res = await fetch("/api/bookings/" + bookingId + "/accept", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sitterName: sitterName, accessCode: accessCode, sitterStripeId: sitterStripeId })
        });
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Unable to claim job.");
        openMission(bookingId, data.job.venue, data.job);
        loadJobs();
    } catch (err) {
        alert(err.message);
    }
}

function openMission(bookingId, venue, jobDetails) {
    activeMissionJobId = bookingId;
    var box = document.getElementById("sitter-mission-box");
    box.classList.remove("hidden");
    var html = '<div class="ledger-row"><span>Active Job:</span><span>#' + bookingId + ' &mdash; ' + escapeHtml(venue) + '</span></div>';
    if (jobDetails) {
        html += '<div class="ledger-row"><span>Client Name &amp; Phone:</span><span>' + escapeHtml(jobDetails.client_name) + ' (' + escapeHtml(jobDetails.client_phone) + ')</span></div>';
        html += '<div class="ledger-row"><span>Client Attire:</span><span>' + escapeHtml(jobDetails.appearance) + '</span></div>';
    }
    document.getElementById("mission-info").innerHTML = html;
    box.scrollIntoView({ behavior: "smooth" });
}

function pushSitterUpdate(stage) {
    if (!activeMissionJobId) return;
    var accessCode = document.getElementById("sitter-code-input").value.trim();
    var handoffPin = document.getElementById("mission-pin-input").value.trim();
    if (stage === "completed" && handoffPin.length !== 4) {
        return showStatus("mission-status", "Enter the client's 4-digit Handoff PIN to complete the job.", false);
    }
    var sendPayload = async function(coordsStr) {
        try {
            var res = await fetch("/api/bookings/" + activeMissionJobId + "/sitter-update", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ accessCode: accessCode, queueStage: stage, sitterCoords: coordsStr, handoffPin: handoffPin })
            });
            var data = await res.json();
            if (!res.ok) throw new Error(data.error || "Update failed.");
            showStatus("mission-status", 'Status updated to "' + stage.replace("_", " ").toUpperCase() + '"' + (coordsStr ? " with live GPS!" : "!"), true);
            loadJobs();
        } catch (err) {
            showStatus("mission-status", err.message, false);
        }
    };
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            function(pos) { sendPayload(pos.coords.latitude.toFixed(5) + ", " + pos.coords.longitude.toFixed(5)); },
            function() { sendPayload(""); }
        );
    } else {
        sendPayload("");
    }
}

async function startOnboarding() {
    var accessCode = document.getElementById("invite-code-input").value.trim();
    try {
        var res = await fetch("/api/onboard-sitter", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ accessCode: accessCode })
        });
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Onboarding failed.");
        if (data.accountId) localStorage.setItem("fss_sitter_acct", data.accountId);
        window.location.href = data.url;
    } catch (err) {
        showStatus("onboard-status", err.message, false);
    }
}

async function loadAdminPanel() {
    var adminCode = document.getElementById("admin-code-input").value.trim();
    try {
        var res = await fetch("/api/admin/overview", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ adminCode: adminCode })
        });
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Access denied.");
        document.getElementById("admin-status").style.display = "none";
        document.getElementById("admin-dashboard-content").classList.remove("hidden");
        document.getElementById("adm-gross").textContent = USD + Number(data.metrics.grossVolume).toFixed(2);
        document.getElementById("adm-rev").textContent = USD + Number(data.metrics.platformRevenue).toFixed(2);
        document.getElementById("adm-sitters").textContent = USD + Number(data.metrics.sitterPayouts).toFixed(2);
        document.getElementById("adm-count").textContent = data.metrics.activeOrCompleted;
        document.getElementById("admin-bookings-list").innerHTML = (data.bookings || []).map(function(b) {
            var actionHtml = b.status !== "cancelled"
                ? '<button type="button" class="action-btn btn-crimson" style="width:auto; padding:8px 14px;" onclick="adminRefund(' + b.id + ')">Force Refund</button>'
                : '<span class="job-badge cancelled">Refunded</span>';
            return '<div class="job-card"><div><strong>#' + b.id + ' &bull; ' + escapeHtml(b.venue) + '</strong> (' + escapeHtml(b.client_name) + ')<br>' +
                '<span style="font-size:12px; color:var(--muted);">Total: ' + USD + Number(b.total_paid).toFixed(2) +
                ' | PIN: <strong>' + escapeHtml(b.handoff_pin || "N/A") + '</strong> | Status: <strong>' + escapeHtml(b.status) + '</strong></span></div>' +
                actionHtml + '</div>';
        }).join("");
    } catch (err) {
        showStatus("admin-status", err.message, false);
    }
}

async function adminRefund(bookingId) {
    var adminCode = document.getElementById("admin-code-input").value.trim();
    if (!confirm("Issue an admin Stripe refund for Booking #" + bookingId + "?")) return;
    try {
        var res = await fetch("/api/admin/refund/" + bookingId, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ adminCode: adminCode })
        });
        var data = await res.json();
        if (!res.ok) throw new Error(data.error || "Refund failed.");
        alert("Refund processed! Stripe Refund ID: " + (data.refundId || "Database marked cancelled"));
        loadAdminPanel();
    } catch (err) {
        alert(err.message);
    }
}

window.addEventListener("DOMContentLoaded", function() {
    var urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get("acct")) localStorage.setItem("fss_sitter_acct", urlParams.get("acct"));
    var savedAcct = localStorage.getItem("fss_sitter_acct");
    if (savedAcct) document.getElementById("sitter-acct-input").value = savedAcct;
    var savedBookingId = localStorage.getItem("fss_last_booking_id");
    var savedPin = localStorage.getItem("fss_last_pin");
    if (savedBookingId && savedPin) {
        document.getElementById("track-id-input").value = savedBookingId;
        document.getElementById("track-pin-input").value = savedPin;
    }
    var canvas = document.getElementById("gmap-canvas");
    if (canvas) {
        canvas.addEventListener("click", function(e) {
            var rect = canvas.getBoundingClientRect();
            var clickX = (e.clientX - rect.left) * (canvas.width / rect.width);
            var clickY = (e.clientY - rect.top) * (canvas.height / rect.height);
            var centerTile = latLngToTile(mapLat, mapLng, mapZoom);
            var newTileX = centerTile.x + (clickX - canvas.width / 2) / 256;
            var newTileY = centerTile.y + (clickY - canvas.height / 2) / 256;
            var coords = tileToLatLng(newTileX, newTileY, mapZoom);
            jumpToPlace("Custom Dropped Pin", coords.lat, coords.lng, mapZoom);
        });
    }
    drawMap();
});
