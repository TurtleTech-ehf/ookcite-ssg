-- Run with pandoc, which supplies the JSON reader: pandoc lua test/test_shared.lua
-- The records in tests/shared are the ones every plugin has to read the same way.
package.path = "_extensions/ookcite/?.lua;" .. package.path
local ext = require("ookcite")._internal

local function read(kind, name)
  local file = assert(io.open("../../tests/shared/" .. kind .. "/" .. name .. ".json"))
  local content = file:read("a")
  file:close()
  return content
end

local function assert_same(actual, expected, where)
  if type(expected) == "userdata" then
    expected = nil
  end
  if type(expected) ~= "table" then
    assert(actual == expected, where .. ": " .. tostring(actual) .. " is not " .. tostring(expected))
    return
  end
  assert(type(actual) == "table", where .. ": not a table")
  assert(#actual == #expected, where .. ": wrong length")
  for key, value in pairs(expected) do
    assert_same(actual[key], value, where .. "." .. tostring(key))
  end
end

for _, name in ipairs({ "antics", "mixed", "shapes", "hostile", "reading", "empty" }) do
  local payload = read("collections", name)
  local expected = pandoc.json.decode(read("expected", name), false)
  pandoc.mediabag.fetch = function(_url)
    return "application/json", payload
  end
  local html = ext.render_collection_html("DemoTok123", {})
  assert(not html:find("private-fixture", 1, true))
  assert(not html:find("not-in-the-record", 1, true))
  assert(not html:find("source=untrusted", 1, true))
  local data = html:match('data%-ook%-data="1">(.-)</script>')
  assert(not data:find("<", 1, true), name .. ": < in script data")
  assert_same(pandoc.json.decode(data, false), expected, name .. " page data")
  for _, entry in ipairs(expected) do
    if entry.reading_copy then
      assert(html:find('href="' .. entry.reading_copy.url .. '"', 1, true))
    end
    local title = ext.esc_html(entry.title)
    assert(html:find('<span class="ook-entry-title">' .. title .. "</span>", 1, true), title)
    assert(html:find(ext.esc_html(table.concat(entry.authors, ", ", 1, math.min(#entry.authors, 6))), 1, true))
  end
end

print("quarto-ookcite shared records passed!")
