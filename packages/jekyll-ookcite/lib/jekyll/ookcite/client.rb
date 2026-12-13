# frozen_string_literal: true

require "json"
require "net/http"
require "fileutils"
require "uri"

module Jekyll
  module OokCite
    TOKEN_RE = /\A[A-Za-z0-9_-]{6,64}\z/.freeze
    DEFAULT_API_BASE = "https://ookcite-api.turtletech.us"
    DEFAULT_APP_BASE = "https://ookcite.turtletech.us"

    module Client
      module_function

      def validate_token(raw)
        tok = raw.to_s.strip
        if (m = tok.match(%r{/shared/([A-Za-z0-9_-]{6,64})(?:/|$|\?)}))
          tok = m[1]
        end
        raise ArgumentError, "Invalid OokCite share token: #{raw.inspect}" unless TOKEN_RE.match?(tok)

        tok
      end

      def fetch_bundle(token, api_base: DEFAULT_API_BASE, cache_dir: ".ookcite_cache", ttl: 3600, offline: false)
        tok = validate_token(token)
        FileUtils.mkdir_p(cache_dir) if cache_dir
        json_file = cache_dir ? File.join(cache_dir, "#{tok}.json") : nil
        bib_file  = cache_dir ? File.join(cache_dir, "#{tok}.bib") : nil

        payload = load_cached(json_file, ttl, offline) { |s| JSON.parse(s) }
        if payload.nil? && !offline
          raw = http_get("#{api_base.chomp('/')}/api/v1/shared/#{tok}", "application/json")
          if raw
            payload = JSON.parse(raw)
            File.write(json_file, JSON.pretty_generate(payload)) if json_file
          elsif json_file && File.exist?(json_file)
            payload = JSON.parse(File.read(json_file))
          end
        end

        bib = load_cached(bib_file, ttl, offline) { |s| s }
        if (bib.nil? || bib.empty?) && !offline
          raw_bib = http_get("#{api_base.chomp('/')}/api/v1/shared/#{tok}/export.bib", "application/x-bibtex, text/plain")
          if raw_bib && !raw_bib.strip.empty?
            bib = raw_bib
            File.write(bib_file, bib) if bib_file
          elsif bib_file && File.exist?(bib_file)
            bib = File.read(bib_file)
          end
        end

        [payload, bib.to_s]
      end

      def load_cached(path, ttl, offline)
        return nil unless path && File.exist?(path)

        age = Time.now - File.mtime(path)
        return yield(File.read(path)) if offline || ttl.negative? || age <= ttl

        nil
      rescue JSON::ParserError
        nil
      end

      def http_get(url, accept)
        uri = URI.parse(url)
        Net::HTTP.start(uri.host, uri.port, use_ssl: uri.scheme == "https", open_timeout: 8, read_timeout: 10) do |http|
          req = Net::HTTP::Get.new(uri.request_uri)
          req["Accept"] = accept
          req["User-Agent"] = "jekyll-ookcite/#{VERSION}"
          res = http.request(req)
          res.is_a?(Net::HTTPSuccess) ? res.body.force_encoding("UTF-8") : nil
        end
      rescue StandardError
        nil
      end
    end
  end
end
