-- Standalone Lua unit tests for quarto-ookcite
package.path = "_extensions/ookcite/?.lua;" .. package.path
local ext = require("ookcite")

assert(ext._internal.validate_token("MIBWB7dXfZki") == "MIBWB7dXfZki")
assert(ext._internal.validate_token("https://ookcite.turtletech.us/shared/Jtd6OVj5WL6W") == "Jtd6OVj5WL6W")

local ok = pcall(ext._internal.validate_token, "../bad")
assert(not ok, "expected invalid token to error")

local html = ext._internal.render_collection_html("MIBWB7dXfZki", {})
assert(html:find('data-ook-token="MIBWB7dXfZki"', 1, true))
assert(html:find("Export .bib", 1, true))

print("quarto-ookcite lua tests passed!")
