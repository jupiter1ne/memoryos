const CANDIDATE_URLS = ["http://127.0.0.1:7860", "http://127.0.0.1:7861"];

let currentContext = { url: "", title: "", selection: "", media_meta: null };

function $(id) {
  return document.getElementById(id);
}

async function getActiveBaseUrl() {
  const stored = await chrome.storage.local.get(["jupiterBaseUrl"]);
  return stored.jupiterBaseUrl || $("port-select").value || CANDIDATE_URLS[0];
}

async function probeEndpoint(preferred) {
  const pill = $("conn-pill");
  const candidates = preferred ? [preferred, ...CANDIDATE_URLS.filter((u) => u !== preferred)] : CANDIDATE_URLS;
  for (const base of candidates) {
    try {
      const res = await fetch(`${base}/api/health`, { method: "GET" });
      if (res.ok) {
        $("port-select").value = base;
        await chrome.storage.local.set({ jupiterBaseUrl: base });
        pill.textContent = `Online · ${base.split(":").pop()}`;
        pill.className = "pill online";
        loadPatterns(base);
        return base;
      }
    } catch (_e) {
      // Try next port
    }
  }
  pill.textContent = "Offline (start Jupiter Studio)";
  pill.className = "pill offline";
  return null;
}

async function grabActiveTabContext() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) return;
  try {
    const res = await chrome.tabs.sendMessage(tab.id, { type: "JUPITER_GRAB_CONTEXT" });
    if (res) {
      applyContext(res);
      return;
    }
  } catch (_e) {
    // Fallback for restricted pages or freshly loaded extension
  }
  applyContext({ url: tab.url || "", title: tab.title || "", selection: "", media_meta: null });
}

function applyContext(ctx) {
  currentContext = {
    url: ctx.url || "",
    title: ctx.title || "",
    selection: ctx.selection || "",
    media_meta: ctx.media_meta || null
  };
  $("ctx-title").value = (ctx.media_meta && ctx.media_meta.video_title) || ctx.title || "";
  const lines = [];
  if (ctx.media_meta) {
    if (ctx.media_meta.channel) lines.push(`Channel/Artist: ${ctx.media_meta.channel}`);
    if (ctx.media_meta.timestamp) lines.push(`Timestamp: ${ctx.media_meta.timestamp}`);
  }
  if (ctx.selection) lines.push(ctx.selection);
  $("ctx-selection").value = lines.join("\n");
}

async function loadPatterns(base) {
  const sel = $("pattern-select");
  const chips = $("pattern-chips");
  if (!sel) return;
  try {
    const res = await fetch(`${base}/api/patterns/list`, { method: "GET" });
    if (!res.ok) return;
    const data = await res.json();
    const patterns = Array.isArray(data.patterns) ? data.patterns : [];
    const prev = sel.value;
    sel.innerHTML = `<option value="">None (Direct Prompt)</option>`;
    patterns.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = `${p.label} (${p.id})`;
      sel.appendChild(opt);
    });
    if (prev && patterns.some((p) => p.id === prev)) sel.value = prev;
    if (chips && patterns.length) {
      chips.querySelectorAll(".dyn-pattern").forEach((el) => el.remove());
      patterns.slice(0, 6).forEach((p) => {
        const b = document.createElement("button");
        b.className = "preset-btn dyn-pattern";
        b.textContent = p.label;
        b.title = p.preview || p.id;
        b.addEventListener("click", () => {
          sel.value = p.id;
          sendToStudio("ask");
        });
        chips.appendChild(b);
      });
    }
  } catch (_e) {
    // Ignore if offline
  }
}

async function sendToStudio(mode = "ask") {
  const out = $("resp-out");
  const meta = $("resp-meta");
  const btn = $("btn-ask");
  const base = (await probeEndpoint($("port-select").value)) || (await getActiveBaseUrl());
  if (!base) {
    out.textContent = "Jupiter Studio is not running. Start it with: python -B apps/jupiter_studio.py";
    return;
  }

  btn.disabled = true;
  out.textContent = "Routing to Jupiter Studio...";
  try {
    const res = await fetch(`${base}/api/extension/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: currentContext.url,
        title: $("ctx-title").value.trim(),
        selection: $("ctx-selection").value.trim(),
        media_meta: currentContext.media_meta,
        pattern_id: $("pattern-select") ? $("pattern-select").value : "",
        prompt: $("user-prompt").value.trim(),
        mode
      })
    });
    const data = await res.json();
    if (!res.ok) {
      out.textContent = `Error (${res.status}): ${data.error || "Request failed"}`;
      return;
    }
    if (mode === "send_to_chat") {
      meta.textContent = `Saved Session ${data.session_id}`;
      out.textContent = `Clipped to Jupiter Studio (${base}). Open Jupiter Studio to continue in Chat.`;
      return;
    }
    const model = data.model_used || data.target || "Local Router";
    meta.textContent = `Response · ${model}`;
    out.textContent = data.response || data.content || data.text || JSON.stringify(data, null, 2);
  } catch (err) {
    out.textContent = `Connection failed: ${err.message || err}`;
  } finally {
    btn.disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const stored = await chrome.storage.local.get(["jupiterBaseUrl", "jupiterPendingContext"]);
  if (stored.jupiterBaseUrl) $("port-select").value = stored.jupiterBaseUrl;
  await probeEndpoint(stored.jupiterBaseUrl);

  if (stored.jupiterPendingContext) {
    applyContext(stored.jupiterPendingContext);
    await chrome.storage.local.remove(["jupiterPendingContext"]);
  } else {
    await grabActiveTabContext();
  }

  $("btn-probe").addEventListener("click", () => probeEndpoint($("port-select").value));
  $("port-select").addEventListener("change", () => probeEndpoint($("port-select").value));
  $("btn-grab").addEventListener("click", grabActiveTabContext);
  $("btn-ask").addEventListener("click", () => sendToStudio("ask"));
  $("btn-send-chat").addEventListener("click", () => sendToStudio("send_to_chat"));

  document.querySelectorAll(".preset-btn").forEach((b) => {
    b.addEventListener("click", () => {
      $("user-prompt").value = b.dataset.prompt || "";
      sendToStudio(b.dataset.mode || "ask");
    });
  });
});
