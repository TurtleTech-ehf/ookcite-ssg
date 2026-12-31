-- Quarto Lua extension for OokCite: {{< ookcite-collection >}}, {{< ookcite-bib >}}

local DEFAULT_API_BASE = "https://ookcite-api.turtletech.us"
local DEFAULT_APP_BASE = "https://ookcite.turtletech.us"

local function esc_html(s)
  return (tostring(s or ""):gsub("[&<>\"']", {
    ["&"] = "&amp;", ["<"] = "&lt;", [">"] = "&gt;", ['"'] = "&quot;", ["'"] = "&#39;",
  }))
end

-- Without a "<" the text can neither end the script element nor, with
-- "<!--<script>", hide the rest of the page in it.
local function script_json(data)
  local json = pandoc.json.encode(data)
  return (json:gsub("[<>&]", { ["<"] = "\\u003c", [">"] = "\\u003e", ["&"] = "\\u0026" }))
end

local function validate_token(raw)
  local tok = tostring(raw or ""):match("^%s*(.-)%s*$")
  local from_url = tok:match("/shared/([A-Za-z0-9_%-]+)")
  if from_url then
    tok = from_url
  end
  if not tok:match("^[A-Za-z0-9_%-]+$") or #tok < 6 or #tok > 64 then
    error("Invalid OokCite share token: " .. tostring(raw))
  end
  return tok
end

local function ensure_html_deps()
  if quarto and quarto.doc and quarto.doc.is_format("html:js") then
    quarto.doc.add_html_dependency({
      name = "ookcite-ssg",
      version = "0.3.1",
      stylesheets = { "assets/ookcite-ssg.css" },
      scripts = { "assets/ookcite-ssg.js" },
    })
  end
end

local function fetch_url(url)
  if pandoc and pandoc.mediabag and pandoc.mediabag.fetch then
    local ok, _mime, contents = pcall(pandoc.mediabag.fetch, url)
    if ok and contents then
      return contents
    end
  end
  return nil
end

-- Entries of the public API. The rules are those of
-- packages/core/python/records.py; tests/shared holds the records that every
-- plugin has to read the same way.
local VENUE_KEYS = {
  "venue", "journal", "container_title", "container-title", "booktitle", "institution", "school", "publisher",
}

local function text(value)
  if type(value) == "number" then
    return string.format("%.14g", value)
  end
  return type(value) == "string" and value:match("^%s*(.-)%s*$") or ""
end

local function split(value, separators)
  local parts = {}
  for _, separator in ipairs(separators) do
    value = value:gsub(separator, "\0")
  end
  for part in (value .. "\0"):gmatch("(.-)%z") do
    parts[#parts + 1] = part
  end
  return parts
end

local function split_name(name)
  local family, given = name:match("^%s*([^,]-)%s*,%s*(.-)%s*$")
  if not family then
    given, family = name:match("^(.-)%s+(%S+)$")
  end
  if family and given and family ~= "" and given ~= "" then
    return { family = family, given = (given:gsub("%s+", " ")) }
  end
  return { literal = name }
end

local function read_author(raw)
  if type(raw) == "table" then
    local family, given = text(raw.family or raw.last), text(raw.given or raw.first)
    if family ~= "" and given ~= "" then
      return given .. " " .. family, { family = family, given = given }
    end
    for _, whole in ipairs({ family, given, text(raw.literal) }) do
      if whole ~= "" then
        return whole, { literal = whole }
      end
    end
    raw = raw.name or raw.full_name
  end
  local name = text(raw)
  if name ~= "" then
    return name, split_name(name)
  end
end

local function read_year(value)
  if type(value) == "table" then
    local parts = value["date-parts"]
    if type(parts) == "table" and type(parts[1]) == "table" and parts[1][1] then
      return read_year(parts[1][1])
    end
    value = value.year
  end
  return tonumber((" " .. text(value) .. " "):match("%D([12]%d%d%d)%D"))
end

local function is_blank(value)
  -- JSON null decodes to a userdata value.
  return value == nil or value == "" or type(value) == "userdata" or (type(value) == "table" and next(value) == nil)
end

local read_labels = {
  submittedVersion = "Read (preprint)",
  acceptedVersion = "Read (accepted manuscript)",
  publishedVersion = "Read",
}

local function reading_copy(value)
  if type(value) ~= "table" or not read_labels[value.version] or type(value.url) ~= "string" then
    return nil
  end
  local id = value.url:match("^https://read%.turtletech%.us/read/([0-9a-f]+)$")
  if id and #id == 16 then
    return { url = value.url, version = value.version }
  end
end

local function reading_link(entry)
  local copy = entry.reading_copy
  if not copy then return "" end
  local label = read_labels[copy.version]
  return '<a class="ook-badge ook-read" href="' .. copy.url .. '" rel="noreferrer noopener" aria-label="'
    .. label .. ' - ' .. esc_html(entry.title) .. '">' .. label .. '</a>'
end

local function public_field(value)
  local url = text(value)
  if url:find("/read/", 1, true) and url:lower():match("[?#&]for=") then return "" end
  return url
end

local function normalize_entry(item)
  local meta = type(item.metadata) == "table" and item.metadata or {}
  local function pick(keys)
    for _, source in ipairs({ meta, item }) do
      for _, key in ipairs(keys) do
        if not is_blank(source[key]) then
          return source[key]
        end
      end
    end
  end

  local raw_authors = pick({ "authors", "author" }) or {}
  if type(raw_authors) == "string" then
    raw_authors = split(raw_authors, { "%s+and%s+", ";" })
  elseif raw_authors[1] == nil and next(raw_authors) ~= nil then
    raw_authors = { raw_authors }
  end
  local authors, names = {}, {}
  for _, raw in ipairs(raw_authors) do
    local name, parts = read_author(raw)
    if name then
      authors[#authors + 1] = name
      names[#names + 1] = parts
    end
  end

  -- The API writes types outside its own list as {"Other": "Misc"}.
  local entry_type = pick({ "entry_type", "type" })
  if type(entry_type) == "table" then
    entry_type = select(2, next(entry_type))
  end
  entry_type = text(entry_type):lower()

  local raw_tags = is_blank(item.tags) and pick({ "tags", "keywords" }) or item.tags
  if type(raw_tags) == "string" then
    raw_tags = split(raw_tags, { "," })
  end
  local tags = {}
  for _, tag in ipairs(type(raw_tags) == "table" and raw_tags or {}) do
    if text(tag) ~= "" then
      tags[#tags + 1] = text(tag)
    end
  end

  local year
  for _, key in ipairs({ "year", "published_year", "publication_year", "date", "issued" }) do
    year = year or read_year(pick({ key }))
  end
  local title = text(pick({ "title" }))
  local doi = text(pick({ "doi" }))
  local lower = doi:lower()
  local _, prefix = lower:find("^https?://d?x?%.?doi%.org/")
  if not prefix then
    _, prefix = lower:find("^doi:%s*")
  end

  return {
    cite_key = text(pick({ "cite_key", "citation_key", "key" })),
    title = title ~= "" and title or "Untitled",
    authors = authors,
    names = names,
    year = year,
    venue = text(pick(VENUE_KEYS)),
    doi = doi:sub((prefix or 0) + 1),
    url = public_field(pick({ "url" })),
    oa_pdf_url = public_field(pick({ "oa_pdf_url", "pdf_url", "open_access_url" })),
    reading_copy = reading_copy(item.reading_copy),
    abstract = text(pick({ "abstract", "abstract_text" })),
    entry_type = entry_type ~= "" and entry_type or "article",
    volume = text(pick({ "volume" })),
    issue = text(pick({ "issue", "number" })),
    pages = text(pick({ "pages" })),
    tags = tags,
  }
end

local function normalize_entries(payload)
  local out = {}
  local raw = type(payload) == "table" and (payload.entries or payload.items)
  for _, item in ipairs(type(raw) == "table" and raw or {}) do
    if type(item) == "table" then
      out[#out + 1] = normalize_entry(item)
    end
  end
  return out
end

-- Quarto hands over an empty value for an option that is not there.
local function option(kwargs, name, default)
  local value = kwargs[name] and pandoc.utils.stringify(kwargs[name]) or ""
  return value ~= "" and value or default
end

local function links_of(token, kwargs)
  local api_base = option(kwargs, "api-base", DEFAULT_API_BASE):gsub("/$", "")
  local app_base = option(kwargs, "app-base", DEFAULT_APP_BASE):gsub("/$", "")
  local api_url = api_base .. "/api/v1/shared/" .. token
  return {
    api_base = api_base,
    app_base = app_base,
    api = api_url,
    bib = api_url .. "/export.bib",
    shared = app_base .. "/shared/" .. token,
  }
end

local function render_collection_html(token, kwargs)
  local links = links_of(token, kwargs)
  local custom_title = option(kwargs, "title", "")
  local title = custom_title ~= "" and custom_title or ("OokCite Collection (" .. token .. ")")
  local limit = math.max(0, math.floor(tonumber(option(kwargs, "limit", "0")) or 0))

  local raw_json = fetch_url(links.api)
  local data_script = ""
  local count_html = ""
  local body_html = '<div class="ook-empty">Loading references from <a href="' .. esc_html(links.shared) .. '" target="_blank" rel="noopener">OokCite</a>&hellip;</div>'

  if raw_json and pandoc and pandoc.json then
    local ok, decoded = pcall(pandoc.json.decode, raw_json)
    if ok and type(decoded) == "table" then
      if custom_title == "" and text(decoded.name) ~= "" then
        title = text(decoded.name)
      end
      local entries = normalize_entries(decoded)
      for i = #entries, limit > 0 and limit + 1 or math.huge, -1 do
        entries[i] = nil
      end
      body_html = '<div class="ook-empty">No references.</div>'
      data_script = '<script type="application/json" data-ook-data="1">' .. (#entries > 0 and script_json(entries) or "[]") .. '</script>'
      if #entries > 0 then
        count_html = '<span class="ook-count">' .. tostring(#entries) .. '</span>'
        local items = {}
        for _, e in ipairs(entries) do
          items[#items + 1] = '<li class="ook-entry"><div class="ook-entry-main"><span class="ook-entry-title">' .. esc_html(e.title) .. '</span>'
            .. (#e.authors > 0 and '<div class="ook-authors">' .. esc_html(table.concat(e.authors, ", ", 1, math.min(#e.authors, 6))) .. '</div>' or '')
            .. reading_link(e) .. '</div></li>'
        end
        body_html = '<ul class="ook-list">' .. table.concat(items) .. '</ul>'
      end
    end
  end

  return table.concat({
    '<div class="ookcite-widget ookcite-widget--rich">',
    '<div class="ookcite-shell" data-ook-token="' .. esc_html(token) .. '" data-ook-name="' .. esc_html(title) .. '"',
    ' data-ook-custom-title="' .. esc_html(custom_title) .. '"',
    ' data-ook-api="' .. esc_html(links.api_base) .. '" data-ook-app="' .. esc_html(links.app_base) .. '"',
    ' data-ook-group="' .. esc_html(option(kwargs, "group", "year")) .. '"',
    ' data-ook-search="' .. esc_html(option(kwargs, "search", "true")) .. '"',
    ' data-ook-facets="' .. esc_html(option(kwargs, "facets", "true")) .. '" data-ook-limit="' .. limit .. '">',
    '<div class="ook-header"><div class="ook-heading-wrap"><span class="ook-title">' .. esc_html(title) .. '</span>' .. count_html .. '</div>',
    '<div class="ook-actions"><a class="ook-btn" href="' .. esc_html(links.bib) .. '" download="' .. esc_html(token) .. '.bib">Export .bib</a>',
    '<a class="ook-btn ook-btn--primary" href="' .. esc_html(links.shared) .. '" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a></div></div>',
    '<div class="ook-controls"></div>',
    '<div class="ook-body">' .. body_html .. '</div>',
    data_script,
    '<div class="ook-footer"><span>Filter or select entries to export .bib / CSL-JSON</span><span>Powered by <a href="' .. esc_html(links.app_base) .. '/" target="_blank" rel="noopener">OokCite</a></span></div>',
    '</div></div>',
  })
end

local function token_of(args)
  return validate_token(args[1] and pandoc.utils.stringify(args[1]) or "")
end

local function is_html()
  if not (quarto and quarto.doc) then
    return true
  end
  -- EPUB counts as HTML, but its pages are XHTML and rarely run scripts.
  return quarto.doc.is_format("html:js") or (quarto.doc.is_format("html") and not quarto.doc.is_format("epub"))
end

return {
  ["ookcite-collection"] = function(args, kwargs, _meta)
    local token = token_of(args)
    kwargs = kwargs or {}
    if not is_html() then
      -- Pandoc writes the link and quotes it for the format at hand.
      local title = option(kwargs, "title", "OokCite Collection (" .. token .. ")")
      return pandoc.Blocks({ pandoc.Para({ pandoc.Link({ pandoc.Str(title) }, links_of(token, kwargs).shared) }) })
    end
    ensure_html_deps()
    return pandoc.RawBlock("html", render_collection_html(token, kwargs))
  end,

  ["ookcite-bib"] = function(args, kwargs, _meta)
    local token = token_of(args)
    local links = links_of(token, kwargs or {})
    local bib = fetch_url(links.bib) or ("% Fetch from " .. links.bib .. "\n")
    -- Exports separate the parts of some fields with control characters, which
    -- TeX and XHTML refuse.
    bib = bib:gsub("[%z\1-\8\11\12\14-\31\127]", " ")
    if not is_html() then
      return pandoc.Blocks({ pandoc.CodeBlock(bib, { class = "bibtex" }) })
    end
    ensure_html_deps()
    local html = table.concat({
      '<div class="ookcite-bib-block"><div class="ook-bib-head"><span class="ook-title">BibTeX (' .. esc_html(token) .. ')</span>',
      '<div class="ook-actions"><button type="button" class="ook-btn" data-ook-copy-text="' .. esc_html(bib) .. '">Copy .bib</button>',
      '<a class="ook-btn" href="' .. esc_html(links.bib) .. '" download="' .. esc_html(token) .. '.bib">Download .bib</a>',
      '<a class="ook-btn ook-btn--primary" href="' .. esc_html(links.shared) .. '" target="_blank" rel="noopener">Open in OokCite &rarr;</a></div></div>',
      '<details class="ook-bib-details"><summary>BibTeX source (' .. esc_html(token) .. '.bib)</summary><pre class="ook-bib-pre"><code>' .. esc_html(bib) .. '</code></pre></details></div>',
    })
    return pandoc.RawBlock("html", html)
  end,

  _internal = {
    esc_html = esc_html,
    validate_token = validate_token,
    render_collection_html = render_collection_html,
  },
}
