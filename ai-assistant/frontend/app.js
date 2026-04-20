const apiBase = 'http://localhost:8000';


const map = L.map('map').setView([12.9716, 77.5946], 12);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  attribution: '© OpenStreetMap'
}).addTo(map);

let routeLayer = null;
let guidanceWS = null;

function log(msg) {
  const el = document.getElementById('log');
  el.textContent += `${msg}\n`;
  el.scrollTop = el.scrollHeight;
}

function speak(text) {
  if (!('speechSynthesis' in window)) return;
  const ut = new SpeechSynthesisUtterance(text);
  ut.lang = 'en-US';
  window.speechSynthesis.speak(ut);
}

async function getRoute() {
  const originStr = document.getElementById('origin').value.trim();
  const destStr = document.getElementById('destination').value.trim();
  const pref = document.getElementById('preference').value;
  const [olat, olon] = originStr.split(',').map(s => parseFloat(s.trim()));
  const [dlat, dlon] = destStr.split(',').map(s => parseFloat(s.trim()));

  // Basic input validation
  if ([olat, olon, dlat, dlon].some(v => Number.isNaN(v))) {
    log('Error: Please enter valid coordinates as "lat, lon"');
    speak('Please enter valid coordinates as latitude, longitude');
    return;
  }

  // Bounds validation
  const inLatRange = (x) => x >= -90 && x <= 90;
  const inLonRange = (x) => x >= -180 && x <= 180;
  if (!inLatRange(olat) || !inLonRange(olon) || !inLatRange(dlat) || !inLonRange(dlon)) {
    log('Error: Latitude must be [-90, 90], Longitude must be [-180, 180]');
    speak('Latitude must be between minus ninety and ninety, longitude between minus one eighty and one eighty');
    return;
  }

  const body = {
    origin: { lat: olat, lon: olon },
    destination: { lat: dlat, lon: dlon },
    preference: pref
  };

  let data;
  try {
    const res = await fetch(`${apiBase}/route`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`HTTP ${res.status}: ${text}`);
    }
    data = await res.json();
  } catch (err) {
    log(`Request failed: ${err.message || err}`);
    speak('Failed to fetch route');
    return;
  }

  if (!data || !Array.isArray(data.polyline)) {
    log('Error: Unexpected response from server');
    log(JSON.stringify(data, null, 2));
    return;
  }

  const latlngs = data.polyline.map(p => [p.lat, p.lon]);
  if (routeLayer) routeLayer.remove();
  routeLayer = L.polyline(latlngs, { color: 'green' }).addTo(map);
  map.fitBounds(routeLayer.getBounds());

  document.getElementById('stats').textContent = `Distance: ${(data.distance_m/1000).toFixed(2)} km | ETA: ${(data.duration_s/60).toFixed(1)} min | CO2: ${data.estimated_co2_g.toFixed(0)} g`;
  log('Route updated.');
}

function startVoice() {
  const originEl = document.getElementById('origin');
  const destEl = document.getElementById('destination');
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    speak('Speech recognition not supported');
    return;
  }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const rec = new SR();
  rec.lang = 'en-US';
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  speak('Say origin as latitude, longitude');
  rec.start();

  let stage = 'origin';
  rec.onresult = (e) => {
    const text = e.results[0][0].transcript;
    log(`Heard: ${text}`);
    const nums = text.match(/-?\d+\.?\d*/g);
    if (!nums || nums.length < 2) {
      speak('Please repeat with latitude and longitude');
      return;
    }
    if (stage === 'origin') {
      originEl.value = `${parseFloat(nums[0])},${parseFloat(nums[1])}`;
      stage = 'destination';
      speak('Now say destination latitude, longitude');
      rec.start();
    } else {
      destEl.value = `${parseFloat(nums[0])},${parseFloat(nums[1])}`;
      speak('Fetching route');
      getRoute();
    }
  };
}

function startGuidance() {
  // Toggle: if already connected, stop guidance
  if (guidanceWS && (guidanceWS.readyState === WebSocket.OPEN || guidanceWS.readyState === WebSocket.CONNECTING)) {
    log('Stopping guidance...');
    try { window.speechSynthesis.cancel(); } catch (_) {}
    guidanceWS.close();
    return;
  }
  const originStr = document.getElementById('origin').value.trim();
  const destStr = document.getElementById('destination').value.trim();
  if (!originStr || !destStr || !originStr.includes(',') || !destStr.includes(',')) {
    log('Error: Enter origin and destination as "lat, lon" before starting guidance');
    speak('Please enter origin and destination as latitude, longitude');
    return;
  }
  const [olatStr, olonStr] = originStr.split(',').map(s => s.trim());
  const [dlatStr, dlonStr] = destStr.split(',').map(s => s.trim());
  const olat = parseFloat(olatStr), olon = parseFloat(olonStr);
  const dlat = parseFloat(dlatStr), dlon = parseFloat(dlonStr);
  if ([olat, olon, dlat, dlon].some(v => Number.isNaN(v))) {
    log('Error: Please enter valid numeric coordinates');
    speak('Please enter valid numeric coordinates');
    return;
  }
  const inLatRange = (x) => x >= -90 && x <= 90;
  const inLonRange = (x) => x >= -180 && x <= 180;
  if (!inLatRange(olat) || !inLonRange(olon) || !inLatRange(dlat) || !inLonRange(dlon)) {
    log('Error: Latitude must be [-90, 90], Longitude must be [-180, 180]');
    speak('Latitude must be between minus ninety and ninety, longitude between minus one eighty and one eighty');
    return;
  }
  const ws = new WebSocket(`${apiBase.replace('http', 'ws')}/ws/guidance`);
  guidanceWS = ws;
  const wsBtn = document.getElementById('wsBtn');
  ws.onopen = () => {
    log('WS connected');
    ws.send(`user123,${olat},${olon},${dlat},${dlon}`);
    if (wsBtn) wsBtn.textContent = 'Stop Guidance';
  };
  ws.onmessage = (e) => {
    log(e.data);
    speak(e.data);
  };
  ws.onerror = () => {
    log('WS error');
  };
  ws.onclose = () => {
    log('WS closed');
    guidanceWS = null;
    if (wsBtn) wsBtn.textContent = 'Start Guidance';
  };
}

document.getElementById('routeBtn').addEventListener('click', getRoute);
document.getElementById('voiceBtn').addEventListener('click', startVoice);
document.getElementById('wsBtn').addEventListener('click', startGuidance);


