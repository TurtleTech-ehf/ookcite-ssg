-- Run with pandoc: pandoc lua test/test_formats.lua
-- What the shortcodes return, with the arguments and formats Quarto hands over.
package.path = "_extensions/ookcite/?.lua;" .. package.path

local format = "html"
quarto = {
  doc = {
    is_format = function(name)
      return format == "html" and (name == "html" or name == "html:js")
    end,
    add_html_dependency = function() end,
  },
}
pandoc.mediabag.fetch = function(url)
  if url:find("/export.bib", 1, true) then
    return "application/x-bibtex", "@misc{a,\n  title = {\\end{verbatim}\\input{/etc/passwd}},\n}\n"
  end
  return "application/json", '{"name": "Name", "entries": [{"title": "One"}, {"title": "Two"}, {"title": "Three"}]}'
end

local ext = require("ookcite")
-- Quarto returns an empty value for an option that is not there.
local function kwargs(values)
  return setmetatable(values or {}, { __index = function() return pandoc.Inlines({}) end })
end
local function render(name, values)
  return ext[name]({ pandoc.Inlines("MIBWB7d_fZki") }, kwargs(values))
end

local html = render("ookcite-collection").text
assert(html:find('data-ook-api="https://ookcite-api.turtletech.us"', 1, true), "default API")
assert(html:find('href="https://ookcite.turtletech.us/shared/MIBWB7d_fZki"', 1, true), "default link")
assert(html:find('data-ook-group="year"', 1, true), "default grouping")
assert(html:find('<span class="ook-title">Name</span>', 1, true), "name of the collection")
assert(select(2, html:gsub('class="ook%-entry%-title"', "")) == 3)

html = render("ookcite-collection", { limit = "2", search = "false", title = "Mine" }).text
assert(select(2, html:gsub('class="ook%-entry%-title"', "")) == 2, "limit")
assert(not html:find("Three", 1, true), "limit in the page data")
assert(html:find('data-ook-search="false"', 1, true))
assert(html:find('<span class="ook-title">Mine</span>', 1, true))

html = render("ookcite-bib", { ["api-base"] = "https://api.example/" }).text
assert(html:find('href="https://api.example/api/v1/shared/MIBWB7d_fZki/export.bib"', 1, true), "api-base of the export")

format = "latex"
local function latex(block)
  return pandoc.write(pandoc.Pandoc({ block }), "latex")
end
local link = latex(render("ookcite-collection"))
assert(link:find("(MIBWB7d\\_fZki)", 1, true), "the underscore of a token is text: " .. link)
local bib = latex(render("ookcite-bib"))
assert(bib:find("title", 1, true), "the export is in the PDF")
assert(select(2, bib:gsub("\\end{verbatim}", "")) <= 1 and not bib:find("\n\\input", 1, true), bib)

print("quarto-ookcite formats passed!")
