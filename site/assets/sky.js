// The real night sky above Rabat in pixels, and the day/night switch.
(function () {
  "use strict";

  var root = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- theme ----------
  function isDay() { return root.getAttribute("data-theme") === "day"; }

  function setTheme(day, save) {
    if (day) root.setAttribute("data-theme", "day");
    else root.removeAttribute("data-theme");
    if (save) { try { localStorage.setItem("theme", day ? "day" : "night"); } catch (e) {} }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", day ? "#e8ecf8" : "#0c1130");
    var btn = document.querySelector(".theme-toggle");
    if (btn) {
      btn.setAttribute("aria-pressed", day ? "true" : "false");
      btn.querySelector(".visually-hidden").textContent =
        day ? "Switch to night sky" : "Switch to daylight";
    }
    if (!day) startSky();
  }

  // ---------- seeded random, so each star keeps its own twinkle rhythm ----------
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------- stars: the real sky above Rabat, right now ----------
  // Positions, brightness and colour come from the Yale Bright Star Catalog
  // (5th ed.): every star down to magnitude 6, about what the eye sees under
  // a dark sky. The view looks straight up: north at the top, east on the
  // left, the horizon touching the corners of the screen.
  var SCALE = 2;                 // one sky pixel = 2 CSS pixels
  var RAD = Math.PI / 180;
  var LAT = 34.02 * RAD;         // Rabat
  var LON = -6.84;               // degrees east
  var sky = document.getElementById("sky");
  var ctx = sky ? sky.getContext("2d") : null;
  var catalog = null;            // flat: ra*100, dec*100, mag*100, (B-V)*100, ...
  var stars = [];
  var glow = null;               // Milky Way layer (RGBA)
  var frame = null;
  var SW = 0, SH = 0;            // canvas size in sky pixels
  var placedAt = 0, lastFrame = 0;

  function siderealDeg(ms) {
    var d = ms / 86400000 + 2440587.5 - 2451545.0;   // days since J2000
    var g = 280.46061837 + 360.98564736629 * d + LON;
    return ((g % 360) + 360) % 360;
  }

  // Star colour from its B-V index: hot blue-white to cool orange.
  var BV = [[-0.4, 155, 176, 255], [0.0, 202, 216, 255], [0.3, 242, 243, 255],
            [0.6, 255, 244, 228], [0.9, 255, 226, 188], [1.3, 255, 204, 150],
            [2.0, 255, 178, 118]];
  function bvColour(bv) {
    if (bv <= BV[0][0]) return BV[0].slice(1);
    for (var i = 1; i < BV.length; i++) {
      if (bv <= BV[i][0]) {
        var a = BV[i - 1], b = BV[i], t = (bv - a[0]) / (b[0] - a[0]);
        return [Math.round(a[1] + (b[1] - a[1]) * t),
                Math.round(a[2] + (b[2] - a[2]) * t),
                Math.round(a[3] + (b[3] - a[3]) * t)];
      }
    }
    return BV[BV.length - 1].slice(1);
  }

  // Galactic longitude/latitude in degrees (l = 0 is the galactic centre).
  var GP_RA = 192.85948 * RAD, GP_DE = 27.12825 * RAD, L_NCP = 122.93192;
  function galactic(ra, de) {
    var sd = Math.sin(de), cd = Math.cos(de), c = Math.cos(ra - GP_RA);
    var b = Math.asin(sd * Math.sin(GP_DE) + cd * Math.cos(GP_DE) * c);
    var l = L_NCP - Math.atan2(cd * Math.sin(ra - GP_RA),
                               sd * Math.cos(GP_DE) - cd * Math.sin(GP_DE) * c) / RAD;
    l = (((l + 180) % 360) + 360) % 360 - 180;
    return [l, b / RAD];
  }

  function hash2(i, j) {
    var h = (Math.imul(i, 374761393) + Math.imul(j, 668265263)) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }
  // Smooth noise, periodic in x every 45 cells (so it wraps around the galaxy).
  function noise(x, y) {
    var i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    var i0 = ((i % 45) + 45) % 45, i1 = (i0 + 1) % 45;
    var a = hash2(i0, j), b = hash2(i1, j), c = hash2(i0, j + 1), d = hash2(i1, j + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
  }

  // Rough brightness of the Milky Way at (l, b): a thin disc that is brighter
  // toward the centre, the bulge, the dark Great Rift, and some clumps.
  function milkyWay(l, b) {
    var disc = Math.exp(-(b * b) / 80) * (0.45 + 0.55 * Math.exp(-(l * l) / 6400));
    var bulge = Math.exp(-(l * l) / 900 - (b * b) / 160);
    var rift = 0.6 * Math.exp(-((b - 1.5) * (b - 1.5)) / 6) * Math.exp(-((l - 35) * (l - 35)) / 900);
    var clumps = 0.6 + 0.8 * noise((l + 180) / 8, b / 5 + 50);
    return (disc + bulge) * clumps * (1 - rift);
  }

  var BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

  function buildGlow(cx, cy, R, lst, sinL, cosL) {
    var data = new Uint8ClampedArray(SW * SH * 4);
    var B = 3;
    for (var by = 0; by < SH; by += B) {
      for (var bx = 0; bx < SW; bx += B) {
        // Screen -> sky: undo the projection, then horizon -> equator -> galaxy.
        var u = (cx - (bx + B / 2)) / R, v = (cy - (by + B / 2)) / R;
        var r2 = u * u + v * v, k = 1 / (1 + r2);
        var xe = 2 * u * k, yn = 2 * v * k, z = (1 - r2) * k;
        if (z <= 0) continue;
        var de = Math.asin(yn * cosL + z * sinL);
        var ra = lst * RAD - Math.atan2(-xe, z * cosL - yn * sinL);
        var g = galactic(ra, de);
        var q = Math.min(1, milkyWay(g[0], g[1]) * Math.min(1, z / 0.3)) * 4;
        if (q < 0.15) continue;
        // Four light levels with ordered dithering, for a pixel look.
        for (var yy = by; yy < by + B && yy < SH; yy++) {
          for (var xx = bx; xx < bx + B && xx < SW; xx++) {
            var th = (BAYER[(yy & 3) * 4 + (xx & 3)] + 0.5) / 16;
            var step = Math.floor(q) + (q - Math.floor(q) > th ? 1 : 0);
            if (!step) continue;
            var o = (yy * SW + xx) * 4;
            data[o] = 160; data[o + 1] = 172; data[o + 2] = 240; data[o + 3] = step * 9;
          }
        }
      }
    }
    return data;
  }

  function place(now) {
    var cx = SW / 2, cy = SH / 2;
    var R = Math.sqrt(cx * cx + cy * cy);
    var lst = siderealDeg(now);
    var sinL = Math.sin(LAT), cosL = Math.cos(LAT);
    var maxMag = R < 300 ? 5.6 : 6.2;   // fewer stars on small screens
    var rand = mulberry32(72);
    stars = [];
    for (var i = 0; i < catalog.length; i += 4) {
      var p1 = rand() * 6.283, p2 = rand() * 6.283, f1 = 2 + rand() * 4, f2 = 7 + rand() * 6;
      var ra = (catalog[i] / 100) * RAD, de = (catalog[i + 1] / 100) * RAD;
      var ha = lst * RAD - ra;
      var sd = Math.sin(de), cd = Math.cos(de), ch = Math.cos(ha);
      var z = sd * sinL + cd * ch * cosL;           // sine of the altitude
      if (z < 0.03) continue;                       // below the horizon
      var xe = -cd * Math.sin(ha), yn = sd * cosL - cd * ch * sinL;
      var x = Math.round(cx - (R * xe) / (1 + z)), y = Math.round(cy - (R * yn) / (1 + z));
      if (x < 0 || y < 0 || x >= SW || y >= SH) continue;
      var mag = catalog[i + 2] / 100 + 0.2 * (Math.min(1 / z, 12) - 1);  // thicker air low down
      if (mag > maxMag) continue;
      var low = (1 - z) * (1 - z);
      stars.push({
        x: x, y: y, mag: mag, low: low,
        c: bvColour(catalog[i + 3] / 100),
        a: Math.max(0.16, Math.min(1, 1.05 - (mag + 0.5) * 0.14)),
        amp: 0.12 + 0.5 * low + (mag < 2 ? 0.15 : 0),   // stars low in the sky twinkle more
        p1: p1, p2: p2, f1: f1, f2: f2
      });
    }
    glow = buildGlow(cx, cy, R, lst, sinL, cosL);
    frame = ctx.createImageData(SW, SH);
    placedAt = now;
  }

  function put(d, x, y, c, a) {
    if (x < 0 || y < 0 || x >= SW || y >= SH) return;
    var o = (y * SW + x) * 4, A = Math.round(a * 255);
    if (A <= d[o + 3]) return;
    d[o] = c[0]; d[o + 1] = c[1]; d[o + 2] = c[2]; d[o + 3] = A;
  }

  // t in seconds; t = 0 draws the stars still.
  function render(t) {
    var d = frame.data;
    d.set(glow);
    for (var i = 0; i < stars.length; i++) {
      var s = stars[i], f = 1, c = s.c;
      if (t) {
        f = 1 + s.amp * (0.6 * Math.sin(t * s.f1 + s.p1) + 0.4 * Math.sin(t * s.f2 + s.p2));
        if (s.mag < 1.5 && s.low > 0.3) {
          // Bright stars near the horizon flash colours, like Sirius on a winter night.
          var k = s.low * 0.35 * Math.sin(t * 9.7 + s.p2);
          c = [c[0] * (1 + k), c[1], c[2] * (1 - k)];
        }
      }
      var a = Math.min(1, s.a * f), x = s.x, y = s.y;
      put(d, x, y, c, a);
      if (s.mag < 2.2) {
        var arm = a * (s.mag < 0.5 ? 0.6 : 0.38);
        put(d, x - 1, y, c, arm); put(d, x + 1, y, c, arm);
        put(d, x, y - 1, c, arm); put(d, x, y + 1, c, arm);
        if (s.mag < 1.3 && f > 1.1) {
          // The brightest ones throw out longer spikes when they flare.
          var tip = arm * Math.min(0.7, (f - 1.1) * 3);
          put(d, x - 2, y, c, tip); put(d, x + 2, y, c, tip);
          put(d, x, y - 2, c, tip); put(d, x, y + 2, c, tip);
        }
      }
    }
    ctx.putImageData(frame, 0, 0);
  }

  function drawStars() {
    if (!ctx || !catalog || isDay()) return;
    var w = Math.ceil(window.innerWidth / SCALE), h = Math.ceil(window.innerHeight / SCALE);
    if (w !== SW || h !== SH || !frame) {
      sky.width = SW = w;
      sky.height = SH = h;
      place(Date.now());
    }
    render(reduceMotion ? 0 : performance.now() / 1000);
  }

  // About 11 frames a second; the sky turns, so stars are re-placed every minute.
  // The loop stops in daylight and starts again at night.
  var running = false, loading = false;
  function loop(ms) {
    if (isDay()) { running = false; return; }
    if (frame && ms - lastFrame > 90) {
      lastFrame = ms;
      if (Date.now() - placedAt > 60000) place(Date.now());
      render(ms / 1000);
    }
    window.requestAnimationFrame(loop);
  }

  // The star catalog (40 KB) is only downloaded the first time it is night.
  function startSky() {
    if (!ctx) return;
    if (catalog) {
      drawStars();
      if (!reduceMotion && !running) { running = true; window.requestAnimationFrame(loop); }
      return;
    }
    if (loading || !window.fetch) return;
    loading = true;
    fetch("/assets/stars.json")
      .then(function (r) { return r.json(); })
      .then(function (data) { catalog = data; if (!isDay()) startSky(); })
      .catch(function () { loading = false; });
  }

  // ---------- start ----------
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) toggle.addEventListener("click", function () { setTheme(!isDay(), true); });
  setTheme(isDay());

  var resizeTimer;
  window.addEventListener("resize", function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(drawStars, 150);
  });

  // Load Spotify on request. Unload it on close so hidden audio cannot keep playing.
  var playerToggle = document.querySelector(".playlist-toggle");
  if (playerToggle) {
    var player = document.getElementById("playlist-player");
    var cover = document.querySelector(".playlist-cover");
    playerToggle.hidden = false;
    playerToggle.addEventListener("click", function () {
      var show = player.hidden;
      cover.hidden = show;
      player.hidden = !show;
      playerToggle.setAttribute("aria-expanded", String(show));
      playerToggle.querySelector("span").textContent = show ? "Show cover" : "Show player";
      if (show) player.src = player.dataset.src;
      else player.removeAttribute("src");
    });
  }
})();
