const $ = (id) => document.getElementById(id);
const sr = 48000,
  duration = (512 * 60) / 124,
  bar = 240 / 124,
  pad = 0.25,
  frames = Math.round(duration * sr);
const status = (msg) => ($("status").textContent = msg);
const ctx = new AudioContext({ sampleRate: sr });
const master = ctx.createWaveShaper();
const clip = (v) => 0.87 * Math.tanh((v * 1.22) / 0.87);
master.curve = Float32Array.from({ length: 65537 }, (_, i) => clip((i / 32768 - 1) * 16));
const bus = ctx.createGain();
bus.gain.value = 1 / 16;
bus.connect(master).connect(ctx.destination);
let tracks,
  parts,
  key,
  playing = false,
  loop = false,
  pos = 0,
  start = 0,
  section = 0,
  ready = false;
const defaults = () => ({ cuts: [], solo: false, mute: false, db: 0, ms: 0 });
const current = (t) => parts.findLastIndex((part) => t >= part.begin);
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(tracks.map((t) => t.settings)));
    if (ready) status("Mix saved locally");
  } catch {
    status("Storage unavailable");
  }
}
function refresh() {
  const solo = tracks.some((t) => t.settings.solo);
  for (const t of tracks) {
    const v = t.settings;
    t.level = v.mute || (solo && !v.solo) ? 0 : 10 ** (v.db / 20);
    t.node.gain.setTargetAtTime(t.level, ctx.currentTime, 0.006);
    t.row.classList.toggle("quiet", !t.level);
    for (const k of ["solo", "mute"])
      t.row.querySelector("." + k).setAttribute("aria-pressed", v[k]);
    t.row.querySelector("output").textContent = v.db + " dB";
  }
}
function addTrack(t) {
  const row = (t.row = document.createElement("div"));
  row.className = "row";
  row.style.setProperty("--color", t.color);
  row.innerHTML =
    '<div class="strip"><div class="flex"><strong></strong><button class="cut" title="Cut only in the current section" style="width:35px">Cut</button><button class="mute" title="Mute">M</button><button class="solo" title="Solo">S</button></div><div class="flex"><input type="range" min="-48" max="9" step=".5"><output></output><input type="number" min="-250" max="250" step="1" title="Timing offset, milliseconds"><small>ms</small></div></div><div class="wave"><canvas></canvas></div>';
  $("sheet").append(row);
  row.querySelector("strong").textContent = t.name;
  t.node = ctx.createGain();
  t.node.connect(bus);
  t.cut = row.querySelector(".cut");
  t.cut.setAttribute("aria-label", "Cut " + t.name + " in current section");
  t.settings.cuts ??= [];
  t.cut.onclick = () => {
    const cuts = t.settings.cuts;
    if (cuts.includes(section)) cuts.splice(cuts.indexOf(section), 1);
    else cuts.push(section);
    updateCuts(t);
    save();
    if (playing) seek(position());
    else paint();
  };
  for (const k of ["solo", "mute"]) {
    const btn = row.querySelector("." + k);
    btn.setAttribute("aria-label", k + " " + t.name);
    btn.onclick = () => {
      t.settings[k] = !t.settings[k];
      refresh();
      save();
    };
  }
  const [slider, nudge] = row.querySelectorAll("input");
  slider.setAttribute("aria-label", t.name + " level");
  nudge.setAttribute("aria-label", t.name + " timing in milliseconds");
  slider.oninput = () => {
    t.settings.db = +slider.value;
    refresh();
    save();
  };
  slider.ondblclick = () => {
    slider.value = 0;
    slider.oninput();
  };
  nudge.onchange = () => {
    t.settings.ms = Math.max(-250, Math.min(250, Math.round(+nudge.value)));
    nudge.value = t.settings.ms;
    if (playing) seek(position());
    save();
  };
  t.sync = () => {
    slider.value = t.settings.db;
    nudge.value = t.settings.ms;
  };
  t.sync();
  const c = row.querySelector("canvas");
  c.onclick = jump;
  new ResizeObserver(() => {
    const scale = window.devicePixelRatio || 1;
    const w = (c.width = Math.round(c.clientWidth * scale)),
      h = (c.height = Math.round(c.clientHeight * scale));
    const g = c.getContext("2d"),
      p = t.peaks;
    g.fillStyle = t.color;
    g.globalAlpha = 0.1;
    g.fillRect(0, h / 2, w, 1);
    for (let x = 0; x < w; x++) {
      let amp = 0,
        rms = 0;
      const a = Math.floor((x * p.length) / w),
        b = Math.ceil(((x + 1) * p.length) / w);
      for (let i = a; i < b; i++) {
        amp = Math.max(amp, p[i]);
        rms += p[i] ** 2;
      }
      if (!amp) continue;
      let y = amp * h * 0.44;
      g.globalAlpha = 0.48;
      g.fillRect(x, h / 2 - y, 1, 2 * y);
      y = Math.sqrt(rms / (b - a)) * h * 0.36;
      g.globalAlpha = 0.96;
      g.fillRect(x, h / 2 - y, 1, 2 * y);
    }
  }).observe(c);
}
// Sample the section envelope on the same clock as the audio. Ramp edits over 5 ms.
function updateCuts(t) {
  const wave = t.row.querySelector(".wave");
  wave.querySelectorAll(".gap").forEach((el) => el.remove());
  t.env = null;
  if (!t.settings.cuts.length) return;
  const env = (t.env = ctx.createBuffer(1, frames, sr));
  const data = env.getChannelData(0);
  data.fill(1);
  for (const index of t.settings.cuts) {
    const { begin, end } = parts[index];
    const a = Math.round(begin * sr),
      b = Math.round(end * sr);
    data.fill(0, a, b);
    for (let i = 0; i < 240; i++) {
      if (a > 0) data[a - 1 - i] *= i / 240;
      if (b < frames) data[b + i] *= i / 240;
    }
    const el = document.createElement("div");
    el.className = "gap";
    el.style.cssText =
      "position:absolute;inset-block:0;background:#131416e8;pointer-events:none;left:" +
      (begin / duration) * 100 +
      "%;width:" +
      ((end - begin) / duration) * 100 +
      "%";
    wave.append(el);
  }
}
const metronome = ctx.createBuffer(1, Math.round(sr * bar), sr);
const beats = metronome.getChannelData(0);
for (let b = 0; b < 4; b++)
  for (let i = 0; i < 2400; i++) {
    beats[Math.round((b * sr * 60) / 124) + i] =
      0.24 * Math.sin((2 * Math.PI * (b === 0 ? 1720 : 1100) * i) / sr) * Math.exp(-i / 380);
  }
const monitor = ctx.createGain();
monitor.gain.value = 0;
monitor.connect(ctx.destination);
let pulse;
$("click").onclick = () => {
  const enable = $("click").getAttribute("aria-pressed") === "false";
  $("click").setAttribute("aria-pressed", enable);
  monitor.gain.setTargetAtTime(enable ? 1 : 0, ctx.currentTime, 0.003);
};
function position() {
  if (!playing) return pos;
  const now = pos + Math.max(0, ctx.currentTime - start),
    p = parts[section];
  return loop && now >= p.end ? p.begin + ((now - p.begin) % (p.end - p.begin)) : now;
}
function run() {
  const p = parts[section];
  start = ctx.currentTime + 0.04;
  pulse?.stop(start);
  pulse = ctx.createBufferSource();
  pulse.buffer = metronome;
  pulse.loop = true;
  pulse.connect(monitor);
  pulse.start(start, pos % bar);
  for (const t of tracks) {
    const src = ctx.createBufferSource();
    src.buffer = t.buffer;
    const offset = pad - t.settings.ms / 1000;
    src.loop = loop;
    src.loopStart = offset + p.begin;
    src.loopEnd = offset + p.end;
    t.automation?.stop(start);
    t.automation = null;
    if (t.env) {
      const gate = ctx.createGain();
      gate.gain.value = 0;
      src.connect(gate).connect(t.node);
      const automation = (t.automation = ctx.createBufferSource());
      automation.buffer = t.env;
      automation.loop = loop;
      automation.loopStart = p.begin;
      automation.loopEnd = p.end;
      automation.connect(gate.gain);
      automation.start(start, pos);
    } else src.connect(t.node);
    src.start(start, offset + pos);
    if (!loop) src.stop(start + duration - pos);
    if (t.src) t.src.stop(start);
    t.src = src;
  }
  playing = true;
  paint();
}
function pause() {
  pos = position();
  for (const t of tracks) {
    t.src?.stop();
    t.automation?.stop();
    t.src = null;
    t.automation = null;
  }
  pulse?.stop();
  playing = false;
  if (pos >= duration) pos = 0;
  paint();
}
function seek(seconds) {
  pos = Math.max(0, Math.min(duration - 0.001, seconds));
  section = current(pos);
  if (playing) run();
  else paint();
}
function jump(e) {
  const r = e.currentTarget.getBoundingClientRect();
  seek((duration * (e.clientX - r.left)) / r.width);
}
function paint() {
  const now = position();
  if (now >= duration) {
    pause();
    return;
  }
  section = current(now);
  for (const t of tracks) {
    const pressed = String(t.settings.cuts.includes(section));
    if (t.cut.getAttribute("aria-pressed") !== pressed) t.cut.setAttribute("aria-pressed", pressed);
  }
  $("cursor").style.left = (now / duration) * 100 + "%";
  $("time").textContent =
    Math.floor(now / 60) + ":" + ((Math.floor(now * 10) % 600) / 10).toFixed(1).padStart(4, "0");
  $("bar").textContent =
    "Bar " + (1 + Math.floor(now / bar)) + "." + (1 + (Math.floor((now / bar) * 4) % 4));
  if ($("part").selectedIndex !== section) $("part").selectedIndex = section;
  parts.forEach((p, i) => p.el.classList.toggle("current", section === i));
  const p = parts[section];
  $("range").hidden = !loop;
  $("range").style.left = (p.begin / duration) * 100 + "%";
  $("range").style.width = ((p.end - p.begin) / duration) * 100 + "%";
  $("loop").setAttribute("aria-pressed", loop);
  const label = playing ? "Pause" : "Play";
  if ($("play").textContent !== label) {
    const icon = playing ? "M6 5h4v14H6zM14 5h4v14h-4z" : "M6 4v16l13-8Z";
    $("play").innerHTML =
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' +
      icon +
      '" fill="currentColor"/></svg>' +
      label;
  }
}
function frame() {
  if (playing) paint();
  requestAnimationFrame(frame);
}
async function load() {
  const data = await fetch("session.json", { cache: "no-store" }).then((r) => r.json());
  tracks = data.tracks;
  parts = data.sections;
  key = "lust-v3:" + tracks.map((t) => t.file).join("|");
  let saved;
  try {
    saved = JSON.parse(localStorage.getItem(key));
  } catch {}
  parts.forEach((p, i) => {
    p.begin = (p.bar - 1) * bar;
    p.end = ((parts[i + 1]?.bar ?? 129) - 1) * bar;
    p.el = document.createElement("button");
    p.el.style.width = ((p.end - p.begin) / duration) * 100 + "%";
    p.el.title = p.el.textContent = p.name;
    p.el.onclick = () => seek(p.begin);
    $("parts").append(p.el);
    $("part").add(new Option(p.name, i));
  });
  for (let i = 1; i <= 128; i += 8)
    $("ruler").append(Object.assign(document.createElement("span"), { textContent: i }));
  $("ruler").onclick = jump;
  $("part").onchange = (e) => seek(parts[e.target.selectedIndex].begin);
  $("loop").onclick = () => {
    const time = position();
    loop = !loop;
    seek(time);
  };
  $("home").onclick = () => seek(0);
  $("play").onclick = async () => {
    await ctx.resume();
    if (playing) pause();
    else run();
  };
  document.onkeydown = (e) => {
    if (e.code === "Space" && !["INPUT", "SELECT", "A"].includes(e.target.tagName)) {
      e.preventDefault();
      if (!e.repeat) $("play").click();
    }
  };
  tracks.forEach((t, i) => {
    t.settings = saved?.[i] ?? defaults();
    addTrack(t);
    updateCuts(t);
  });
  $("reset").onclick = () => {
    for (const t of tracks) {
      t.settings = defaults();
      t.sync();
      updateCuts(t);
    }
    refresh();
    save();
    seek(position());
  };
  refresh();
  paint();
  frame();
  let next = 0,
    done = 0;
  async function worker() {
    while (next < tracks.length) {
      const t = tracks[next++];
      status("Loading audio " + done + " / " + tracks.length);
      const response = await fetch(t.file);
      if (!response.ok) throw Error(t.file);
      const buf = await ctx.decodeAudioData(await response.arrayBuffer());
      t.buffer = ctx.createBuffer(2, frames + 2 * pad * sr, sr);
      for (let c = 0; c < 2; c++)
        t.buffer.copyToChannel(
          buf.getChannelData(Math.min(c, buf.numberOfChannels - 1)),
          c,
          sr * pad,
        );
      done++;
    }
  }
  await Promise.all([worker(), worker()]);
  ready = true;
  status("Ready · " + tracks.length + " tracks");
  $("play").disabled = $("export").disabled = false;
  $("export").onclick = () => render(false);
  $("bounce").disabled = false;
  $("bounce").onclick = () => render(true);
}
load().catch((e) => {
  status("Could not load audio · " + e.message);
  console.error(e);
});
async function render(selected) {
  const part = parts[section];
  const first = selected ? Math.round(part.begin * sr) : 0;
  const count = selected ? Math.round(part.end * sr) - first : frames;
  $("bounce").disabled = true;
  $("export").disabled = true;
  try {
    const sources = tracks
      .filter((t) => t.level)
      .map((t) => ({
        env: t.env?.getChannelData(0),
        level: t.level,
        offset: first + sr * pad - 48 * t.settings.ms,
        left: t.buffer.getChannelData(0),
        right: t.buffer.getChannelData(1),
      }));
    const bytes = count * 4,
      buf = new ArrayBuffer(bytes + 44),
      d = new DataView(buf);
    const str = (i, v) => [...v].forEach((c, j) => d.setUint8(i + j, c.charCodeAt(0)));
    const u32 = (i, v) => d.setUint32(i, v, true),
      u16 = (i, v) => d.setUint16(i, v, true);
    str(0, "RIFF");
    u32(4, 36 + bytes);
    str(8, "WAVEfmt ");
    u32(16, 16);
    u16(20, 1);
    u16(22, 2);
    u32(24, sr);
    u32(28, 4 * sr);
    u16(32, 4);
    u16(34, 16);
    str(36, "data");
    u32(40, bytes);
    for (let i = 0; i < count; i++) {
      if (i % 480000 === 0) {
        status("Exporting " + Math.round((i / count) * 100) + "%");
        await new Promise((r) => setTimeout(r, 0));
      }
      let l = 0,
        r = 0;
      for (const t of sources) {
        const gain = t.level * (t.env?.[first + i] ?? 1);
        l += t.left[i + t.offset] * gain;
        r += t.right[i + t.offset] * gain;
      }
      u16(44 + i * 4, Math.round(32767 * clip(l)));
      u16(46 + i * 4, Math.round(32767 * clip(r)));
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([buf], { type: "audio/wav" }));
    a.download = "Lust for Life - " + (selected ? part.name : "My mix") + ".wav";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    status("WAV exported");
  } catch (e) {
    status("Export failed · " + e.message);
  } finally {
    $("bounce").disabled = $("export").disabled = false;
  }
}
