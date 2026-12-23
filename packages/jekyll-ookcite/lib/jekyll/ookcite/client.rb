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
          payload = parse_json(http_get("#{api_base.chomp('/')}/api/v1/shared/#{tok}", "application/json"))
          if payload
            File.write(json_file, JSON.pretty_generate(payload), encoding: "UTF-8") if json_file
          else
            payload = load_cached(json_file, ttl, true) { |s| JSON.parse(s) }
          end
        end
        warn_missing(tok) if payload.nil?

        bib = load_cached(bib_file, ttl, offline) { |s| s }
        if bib.to_s.empty? && !offline
          bib = http_get("#{api_base.chomp('/')}/api/v1/shared/#{tok}/export.bib", "application/x-bibtex, text/plain")
          # Some gateways answer with an HTML page and status 200.
          if bib.to_s.strip.empty? || bib.lstrip.start_with?("<")
            bib = load_cached(bib_file, ttl, true) { |s| s }
          elsif bib_file
            File.write(bib_file, bib, encoding: "UTF-8")
          end
        end

        [payload, bib.to_s]
      end

      def load_cached(path, ttl, offline)
        return nil unless path && File.exist?(path)

        age = Time.now - File.mtime(path)
        return yield(File.read(path, encoding: "UTF-8")) if offline || ttl.negative? || age <= ttl

        nil
      rescue JSON::ParserError
        nil
      end

      def parse_json(raw)
        data = raw && JSON.parse(raw)
        data.is_a?(Hash) ? data : nil
      rescue JSON::ParserError
        nil
      end

      def warn_missing(token)
        return unless defined?(::Jekyll.logger)

        ::Jekyll.logger.warn "OokCite:", "collection #{token} could not be loaded; the page will load it in the browser"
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
