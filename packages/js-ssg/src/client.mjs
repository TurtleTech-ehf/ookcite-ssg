import fs from "node:fs";
import path from "node:path";

export const DEFAULT_API_BASE = "https://ookcite-api.turtletech.us";
export const DEFAULT_APP_BASE = "https://ookcite.turtletech.us";

const TOKEN_RE = /^[A-Za-z0-9_-]{6,64}$/;

export function validateToken(raw) {
  let tok = String(raw || "").trim();
  const m = tok.match(/\/shared\/([A-Za-z0-9_-]{6,64})(?:\/|$|\?)/);
  if (m) tok = m[1];
  if (!TOKEN_RE.test(tok)) {
    throw new Error(`Invalid OokCite share token: ${raw}`);
  }
  return tok;
}

export function parseKvBlock(text) {
  const opts = {};
  for (const rawLine of String(text || "").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const idx = line.indexOf(":");
    if (idx !== -1) {
      const k = line.slice(0, idx).trim().toLowerCase();
      const v = line.slice(idx + 1).trim().replace(/^['"]|['"]$/g, "");
      opts[k] = v;
    } else if (!opts.token) {
      opts.token = line;
    }
  }
  return opts;
}

function parsePayload(text) {
  try {
    const payload = JSON.parse(text);
    return payload && typeof payload === "object" && !Array.isArray(payload) ? payload : null;
  } catch {
    return null;
  }
}

export async function fetchCollectionBundle(token, options = {}) {
  const tok = validateToken(token);
  const apiBase = (options.apiBase || DEFAULT_API_BASE).replace(/\/$/, "");
  const cacheDir = options.cacheDir ?? ".ookcite_cache";
  const cacheTtlMs = (options.cacheTtl ?? 3600) * 1000;
  const offline = Boolean(options.offline);

  const jsonPath = cacheDir ? path.join(cacheDir, `${tok}.json`) : null;
  const bibPath = cacheDir ? path.join(cacheDir, `${tok}.bib`) : null;
  if (cacheDir) fs.mkdirSync(cacheDir, { recursive: true });

  // The fresh copy, else the API, else the old copy.
  const load = async (cached, url, accept, parse) => {
    const readCached = () => (cached && fs.existsSync(cached) ? parse(fs.readFileSync(cached, "utf8")) : null);
    if (cached && fs.existsSync(cached)) {
      const age = Date.now() - fs.statSync(cached).mtimeMs;
      const value = offline || cacheTtlMs < 0 || age <= cacheTtlMs ? readCached() : null;
      if (value) return value;
    }
    if (offline) return null;
    try {
      const res = await fetch(url, { headers: { Accept: accept, "User-Agent": "@ookcite/ssg/0.2.6" } });
      const text = res.ok ? await res.text() : "";
      const value = parse(text);
      if (value) {
        if (cached) fs.writeFileSync(cached, text, "utf8");
        return value;
      }
    } catch {
      // The old copy is all there is.
    }
    return readCached();
  };

  const url = `${apiBase}/api/v1/shared/${tok}`;
  const payload = await load(jsonPath, url, "application/json", parsePayload);
  // Some gateways answer with an HTML page and status 200.
  const bib = await load(bibPath, `${url}/export.bib`, "application/x-bibtex, text/plain", (text) =>
    /^\s*[^\s<]/.test(text) ? text : null
  );
  if (!payload) {
    console.warn(`OokCite: collection ${tok} could not be loaded; the page will load it in the browser`);
  }

  return { token: tok, payload, bib: bib || "" };
}
