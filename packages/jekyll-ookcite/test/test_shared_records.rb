# frozen_string_literal: true

require "minitest/autorun"
require "json"
require_relative "../lib/jekyll-ookcite"

# The records in tests/shared are the ones every plugin has to read the same way.
class TestSharedRecords < Minitest::Test
  SHARED = File.expand_path("../../../tests/shared", __dir__)

  %w[antics mixed shapes hostile reading empty].each do |name|
    define_method("test_#{name}") do
      payload = read("collections", name)
      expected = read("expected", name)
      html = Jekyll::OokCite::Renderer.render_collection("DemoTok123", payload)
      script = html[%r{data-ook-data="1">(.*?)</script>}m, 1]
      refute_includes script, "<"
      data = JSON.parse(script)
      assert_equal expected.length, data.length
      expected.zip(data).each { |wanted, entry| assert_equal wanted, entry.slice(*wanted.keys) }
      refute_match(/^\s*$/, html, "a blank line ends an HTML block in Markdown")
      expected.each do |entry|
        assert_includes html, %(<span class="ook-entry-title">#{Jekyll::OokCite::Renderer.esc(entry['title'])}</span>)
        assert_includes html, Jekyll::OokCite::Renderer.esc(entry["authors"].first(6).join(", "))
      end
    end
  end

  def read(kind, name)
    JSON.parse(File.read(File.join(SHARED, kind, "#{name}.json"), encoding: "UTF-8"))
  end
end
