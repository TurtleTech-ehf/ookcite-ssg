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

export async function fetchCollectionBundle(token, options = {}) {
  const tok = validateToken(token);
  const apiBase = (options.apiBase || DEFAULT_API_BASE).replace(/\/$/, "");
  const cacheDir = options.cacheDir || ".ookcite_cache";
  const cacheTtlMs = (options.cacheTtl ?? 3600) * 1000;
  const offline = Boolean(options.offline);

  const jsonPath = cacheDir ? path.join(cacheDir, `${tok}.json`) : null;
  const bibPath = cacheDir ? path.join(cacheDir, `${tok}.bib`) : null;
  if (cacheDir) fs.mkdirSync(cacheDir, { recursive: true });

  const readFresh = (p, parseJson) => {
    if (!p || !fs.existsSync(p)) return null;
    const age = Date.now() - fs.statSync(p).mtimeMs;
    if (offline || cacheTtlMs < 0 || age <= cacheTtlMs) {
      const txt = fs.readFileSync(p, "utf8");
      return parseJson ? JSON.parse(txt) : txt;
    }
    return null;
  };

  let payload = readFresh(jsonPath, true);
  if (!payload && !offline) {
    try {
      const res = await fetch(`${apiBase}/api/v1/shared/${tok}`, {
        headers: { Accept: "application/json", "User-Agent": "@ookcite/ssg/0.1" },
      });
      if (res.ok) {
        payload = await res.json();
        if (jsonPath) fs.writeFileSync(jsonPath, JSON.stringify(payload, null, 2), "utf8");
      }
    } catch {
      if (jsonPath && fs.existsSync(jsonPath)) {
        payload = JSON.parse(fs.readFileSync(jsonPath, "utf8"));
      }
    }
  }

  let bib = readFresh(bibPath, false) || "";
  if (!bib && !offline) {
    try {
      const res = await fetch(`${apiBase}/api/v1/shared/${tok}/export.bib`, {
        headers: { Accept: "application/x-bibtex, text/plain", "User-Agent": "@ookcite/ssg/0.1" },
      });
      if (res.ok) {
        bib = await res.text();
        if (bibPath && bib.trim()) fs.writeFileSync(bibPath, bib, "utf8");
      }
    } catch {
      if (bibPath && fs.existsSync(bibPath)) {
        bib = fs.readFileSync(bibPath, "utf8");
      }
    }
  }

  return { token: tok, payload, bib };
}
