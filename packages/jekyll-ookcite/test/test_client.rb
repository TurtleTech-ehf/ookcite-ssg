# frozen_string_literal: true

require "minitest/autorun"
require "tmpdir"
require_relative "../lib/jekyll-ookcite"

class TestClient < Minitest::Test
  Client = Jekyll::OokCite::Client

  # Answers of a gateway that is down: a page instead of JSON.
  def with_answer(answer)
    original = Client.method(:http_get)
    Client.define_singleton_method(:http_get) { |_url, _accept| answer }
    yield
  ensure
    Client.define_singleton_method(:http_get, original)
  end

  def test_a_page_instead_of_json_leaves_the_build_running
    with_answer("<html>Bad gateway</html>") do
      payload, bib = Client.fetch_bundle("DemoTok123", cache_dir: nil)
      assert_nil payload
      assert_empty bib
    end
  end

  def test_an_old_copy_is_used_while_the_api_is_down
    Dir.mktmpdir do |dir|
      File.write(File.join(dir, "DemoTok123.json"), '{"name": "Old copy"}')
      File.write(File.join(dir, "DemoTok123.bib"), "@misc{old,\n}\n")
      with_answer(nil) do
        payload, bib = Client.fetch_bundle("DemoTok123", cache_dir: dir, ttl: 0)
        assert_equal "Old copy", payload["name"]
        assert_includes bib, "@misc{old"
      end
    end
  end
end
