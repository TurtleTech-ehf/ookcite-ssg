# frozen_string_literal: true

require "minitest/autorun"
require "json"
require_relative "../lib/jekyll-ookcite"

# The records in tests/shared are the ones every plugin has to read the same way.
class TestSharedRecords < Minitest::Test
  SHARED = File.expand_path("../../../tests/shared", __dir__)

  %w[antics mixed shapes].each do |name|
    define_method("test_#{name}") do
      payload = read("collections", name)
      expected = read("expected", name)
      html = Jekyll::OokCite::Renderer.render_collection("DemoTok123", payload)
      data = JSON.parse(html[%r{data-ook-data="1">(.*?)</script>}m, 1])
      assert_equal expected.length, data.length
      expected.zip(data).each { |wanted, entry| assert_equal wanted, entry.slice(*wanted.keys) }
      expected.each do |entry|
        assert_includes html, %(<span class="ook-entry-title">#{CGI.escapeHTML(entry['title'])}</span>)
        assert_includes html, CGI.escapeHTML(entry["authors"].first(6).join(", "))
      end
    end
  end

  def read(kind, name)
    JSON.parse(File.read(File.join(SHARED, kind, "#{name}.json"), encoding: "UTF-8"))
  end
end
