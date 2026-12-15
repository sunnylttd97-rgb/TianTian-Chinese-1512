// 天天華語 · tiện ích trình duyệt: đọc tiếng Trung, nghe giọng nói, đường thanh điệu, bảng viết tay.
(function () {
  const tt = (window.tt = window.tt || {});
  let VOX = null;
  function voices() {
    if (VOX && VOX.f) return VOX;
    const all = (window.speechSynthesis && speechSynthesis.getVoices()) || [];
    const zh = all.filter((v) => /zh[-_](TW|Hant)/i.test(v.lang)).concat(all.filter((v) => /^zh/i.test(v.lang) && !/TW|Hant/i.test(v.lang)));
    const male = zh.find((v) => /male|男|Zhiwei|Yunjhe|Yun|Kangkang/i.test(v.name) && !/female/i.test(v.name));
    const fem = zh.find((v) => v !== male) || zh[0];
    VOX = { f: fem || null, m: male || null };
    return VOX;
  }
  if (window.speechSynthesis) speechSynthesis.onvoiceschanged = () => { VOX = null; };

  function utter(text, who, rate) {
    return new Promise((res) => {
      if (!window.speechSynthesis) return res();
      const u = new SpeechSynthesisUtterance(text);
      const v = voices();
      u.lang = "zh-TW";
      u.rate = rate || 0.9;
      if (who === "m") { if (v.m) u.voice = v.m; else { if (v.f) u.voice = v.f; u.pitch = 0.6; } }
      else if (v.f) u.voice = v.f;
      let done = false;
      const fin = () => { if (!done) { done = true; res(); } };
      u.onend = fin; u.onerror = fin;
      setTimeout(fin, 1500 + text.length * 400);
      speechSynthesis.speak(u);
    });
  }
  tt.say = (text, rate) => { try { speechSynthesis.cancel(); } catch (e) {} return utter(text, "f", rate); };
  tt.stop = () => { tt._stopSeq = true; try { speechSynthesis.cancel(); } catch (e) {} if (tt._au) { tt._au.pause(); } };
  tt.playAudio = (url) => new Promise((res) => {
    try { speechSynthesis.cancel(); } catch (e) {}
    if (tt._au) tt._au.pause();
    const a = new Audio(url); tt._au = a; a.onended = () => res("done"); a.onerror = () => res("error");
    a.play().catch(() => res("blocked"));
  });
  // lines: [[who("男"|"女"|""), text], ...]
  tt.speakSeq = async (lines, repeat) => {
    tt._stopSeq = false;
    try { speechSynthesis.cancel(); } catch (e) {}
    for (let r = 0; r < (repeat || 1); r++) {
      for (const [sp, t] of lines) {
        if (tt._stopSeq) return "stopped";
        await utter(t, sp === "男" ? "m" : "f", 0.92);
        await new Promise((ok) => setTimeout(ok, 350));
      }
      if (r < (repeat || 1) - 1) await new Promise((ok) => setTimeout(ok, 1200));
    }
    return "done";
  };

  // ----- nghe người học nói + đường cao độ -----
  function acf(b, sr) {
    let rms = 0; for (const x of b) rms += x * x; rms = Math.sqrt(rms / b.length);
    if (rms < 0.015) return 0;
    let best = 0, bl = 0;
    for (let lag = Math.floor(sr / 450); lag < Math.floor(sr / 70); lag++) {
      let s = 0; for (let i = 0; i < b.length - lag; i++) s += b[i] * b[i + lag];
      if (s > best) { best = s; bl = lag; }
    }
    return bl ? sr / bl : 0;
  }
  function curvePath(pts) {
    const v = pts.filter((p) => p[1] > 70 && p[1] < 450);
    if (v.length < 5) return "";
    const t1 = v[v.length - 1][0] - v[0][0] || 1;
    const lg = v.map((p) => Math.log2(p[1])), lo = Math.min(...lg), hi = Math.max(...lg) + 0.01;
    return v.map((p, i) => `${i ? "L" : "M"}${(10 + ((p[0] - v[0][0]) / t1) * 580).toFixed(1)} ${(110 - ((lg[i] - lo) / (hi - lo)) * 90).toFixed(1)}`).join("");
  }
  tt._recs = tt._recs || {};
  // key: nếu có thì ghi âm lại giọng người học để nghe lại (tt.playMine(key))
  tt.listen = (key, lang) => new Promise(async (resolve) => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return resolve({ ok: false, heard: "", path: "", err: "nosr" });
    let heard = "", pitch = null, mr = null, chunks = [];
    try {
      const ms = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (key && window.MediaRecorder) {
        try { mr = new MediaRecorder(ms); mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
          mr.onstop = () => { if (chunks.length) { if (tt._recs[key]) URL.revokeObjectURL(tt._recs[key]); tt._recs[key] = URL.createObjectURL(new Blob(chunks, { type: mr.mimeType })); } };
          mr.start(); } catch (e) { mr = null; }
      }
      const ac = new (window.AudioContext || window.webkitAudioContext)();
      const an = ac.createAnalyser(); an.fftSize = 2048; ac.createMediaStreamSource(ms).connect(an);
      const buf = new Float32Array(2048), pts = [], t0 = performance.now(); let run = true;
      const tick = () => { if (!run) return; an.getFloatTimeDomainData(buf); pts.push([performance.now() - t0, acf(buf, ac.sampleRate)]); setTimeout(tick, 30); };
      tick();
      pitch = { stop: () => { run = false; try { mr && mr.state !== "inactive" && mr.stop(); } catch (e) {} ms.getTracks().forEach((t) => t.stop()); ac.close(); return pts; } };
    } catch (e) { pitch = null; }
    const r = new SR(); r.lang = lang || "zh-TW"; r.interimResults = true; r.continuous = false;
    tt._rec = r;
    r.onresult = (e) => { let s = ""; for (const x of e.results) s += x[0].transcript; heard = s; const el = document.getElementById("tt-live"); if (el) el.textContent = s; };
    let err = "";
    r.onerror = (e) => { err = e.error || "err"; };
    r.onend = () => { const pts = pitch ? pitch.stop() : []; resolve({ ok: !!heard, heard, path: curvePath(pts), err }); };
    try { r.start(); } catch (e) { resolve({ ok: false, heard: "", path: "", err: "start" }); }
  });
  tt.playMine = (key) => new Promise((res) => {
    const u = tt._recs[key]; if (!u) return res("none");
    try { speechSynthesis.cancel(); } catch (e) {}
    if (tt._au) tt._au.pause();
    const a = new Audio(u); tt._au = a; a.onended = () => res("done"); a.onerror = () => res("error"); a.play().catch(() => res("blocked"));
  });
  tt.stopListen = () => { try { tt._rec && tt._rec.stop(); } catch (e) {} };

  // ----- tài khoản (Supabase) -----
  const auth = (tt.auth = tt.auth || {});
  let SB = null;
  function loadSB() {
    if (window.supabase) return Promise.resolve();
    return new Promise((ok, no) => { const s = document.createElement("script"); s.src = "/supabase.js"; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  }
  auth.init = async (url, key) => {
    try {
      if (!SB) { await loadSB(); SB = window.supabase.createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true, flowType: "pkce" } }); }
      const { data } = await SB.auth.getSession();
      if (data && data.session && /[?&]code=/.test(location.search)) history.replaceState(null, "", location.pathname);
      return (data && data.session && data.session.access_token) || "";
    } catch (e) { return ""; }
  };
  auth.token = async () => { if (!SB) return ""; try { const { data } = await SB.auth.getSession(); return (data && data.session && data.session.access_token) || ""; } catch (e) { return ""; } };
  auth.google = async () => {
    if (!SB) return "noinit";
    const { error } = await SB.auth.signInWithOAuth({ provider: "google", options: { redirectTo: location.origin + "/account" } });
    return error ? error.message : "ok";
  };
  auth.email = async (addr) => {
    if (!SB) return "noinit";
    const { error } = await SB.auth.signInWithOtp({ email: addr, options: { emailRedirectTo: location.origin + "/account" } });
    return error ? error.message : "ok";
  };
  auth.signOut = async () => { try { SB && (await SB.auth.signOut()); } catch (e) {} return "ok"; };

  // ----- đồng hồ thi -----
  tt.timer = (id, end) => {
    clearInterval(tt._tm);
    const f = () => { const el = document.getElementById(id); if (!el) { clearInterval(tt._tm); return; }
      const ms = Math.max(0, end - Date.now()), m = Math.floor(ms / 60000), s = Math.floor((ms % 60000) / 1000);
      el.textContent = String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0"); if (ms < 300000) el.style.background = "#6e7dca"; };
    f(); tt._tm = setInterval(f, 1000);
  };

  // ----- bảng viết tay -----
  function bg(c) {
    const g = c.getContext("2d"), W = c.width;
    g.fillStyle = "#fffdf8"; g.fillRect(0, 0, W, W);
    g.strokeStyle = "#cfd6f3"; g.setLineDash([6, 6]); g.lineWidth = 1; g.beginPath();
    g.moveTo(W / 2, 0); g.lineTo(W / 2, W); g.moveTo(0, W / 2); g.lineTo(W, W / 2); g.moveTo(0, 0); g.lineTo(W, W); g.moveTo(W, 0); g.lineTo(0, W); g.stroke(); g.setLineDash([]);
    g.strokeStyle = "#6e7dca"; g.lineWidth = 2; g.strokeRect(1, 1, W - 2, W - 2);
  }
  // Bảng viết tay: nét vẽ đồng thời lên một canvas "sạch" (nền trắng, không lưới) để đưa cho mô hình nhận dạng.
  tt.pad = (id) => {
    const c = document.getElementById(id); if (!c || c._ok) return; c._ok = true; bg(c);
    const k = document.createElement("canvas"); k.width = c.width; k.height = c.height; c._clean = k;
    const kg = k.getContext("2d"); kg.fillStyle = "#fff"; kg.fillRect(0, 0, k.width, k.height);
    const g = c.getContext("2d"); let dn = false;
    const pos = (e) => { const r = c.getBoundingClientRect(); return [((e.clientX - r.left) * c.width) / r.width, ((e.clientY - r.top) * c.height) / r.height]; };
    const style = (x, col) => { x.strokeStyle = col; x.lineWidth = 12; x.lineCap = "round"; x.lineJoin = "round"; };
    c.style.touchAction = "none";
    c.onpointerdown = (e) => { dn = true; c.setPointerCapture(e.pointerId); const [x, y] = pos(e); g.beginPath(); g.moveTo(x, y); kg.beginPath(); kg.moveTo(x, y); };
    c.onpointermove = (e) => { if (!dn) return; const [x, y] = pos(e); style(g, "#2b2522"); g.lineTo(x, y); g.stroke(); style(kg, "#000"); kg.lineTo(x, y); kg.stroke(); };
    c.onpointerup = () => { if (!dn) return; dn = false; const b = document.getElementById(id + "-go"); if (b) b.click(); };
  };
  tt.padClear = (id) => { const c = document.getElementById(id); if (!c) return; bg(c); if (c._clean) { const kg = c._clean.getContext("2d"); kg.fillStyle = "#fff"; kg.fillRect(0, 0, c.width, c.height); } };
  tt.padData = (id) => { const c = document.getElementById(id); if (!c) return ""; return (c._clean || c).toDataURL("image/png"); };

  // ----- cài app (PWA) -----
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
    window.addEventListener("load", () => { try { navigator.serviceWorker.register("/sw.js"); } catch (e) {} });
  }
  let deferred = null;
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferred = e; document.documentElement.classList.add("can-install"); });
  tt.install = async () => { if (!deferred) return "none"; deferred.prompt(); const r = await deferred.userChoice; deferred = null; document.documentElement.classList.remove("can-install"); return r.outcome; };
})();
