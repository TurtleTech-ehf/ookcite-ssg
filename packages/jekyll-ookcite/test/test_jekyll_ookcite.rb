# frozen_string_literal: true

require "minitest/autorun"
require "tmpdir"
require "json"
require_relative "../lib/jekyll-ookcite"

class TestJekyllOokCite < Minitest::Test
  def test_validate_token
    assert_equal "MIBWB7dXfZki", Jekyll::OokCite::Client.validate_token("MIBWB7dXfZki")
    assert_equal "Jtd6OVj5WL6W", Jekyll::OokCite::Client.validate_token("https://ookcite.turtletech.us/shared/Jtd6OVj5WL6W")
    assert_raises(ArgumentError) { Jekyll::OokCite::Client.validate_token("../bad") }
  end

  def test_offline_cache_and_render
    Dir.mktmpdir do |dir|
      File.write(File.join(dir, "DemoTok123.json"), JSON.generate({
        "name" => "FemtoLab Demo",
        "entries" => [
          { "title" => "Ultrafast Lens", "authors" => ["D. Goswami"], "year" => 2026, "doi" => "10.1016/j.molliq.2026.129516" }
        ]
      }))
      File.write(File.join(dir, "DemoTok123.bib"), "@article{goswami2026,\n  title = {{Ultrafast Lens}},\n}\n")

      payload, bib = Jekyll::OokCite::Client.fetch_bundle("DemoTok123", cache_dir: dir, offline: true)
      html = Jekyll::OokCite::Renderer.render_collection("DemoTok123", payload, opts: { "group" => "year" }, bib_href: "/assets/ookcite/DemoTok123.bib")
      assert_includes html, "FemtoLab Demo"
      assert_includes html, "Ultrafast Lens"
      assert_includes html, 'data-ook-data="1"'

      bib_html = Jekyll::OokCite::Renderer.render_bib("DemoTok123", bib, opts: { "collapsed" => "true" })
      assert_includes bib_html, "ookcite-bib-block"
      assert_includes bib_html, "@article{goswami2026"
    end
  end
end
