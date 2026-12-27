# frozen_string_literal: true

module Jekyll
  module OokCite
    # Normalize entries of the public OokCite API. The rules are those of
    # packages/core/python/records.py; tests/shared holds the records that every
    # plugin has to read the same way.
    module Records
      VENUE_KEYS = %w[venue journal container_title container-title booktitle institution school publisher].freeze
      DOI_PREFIX = %r{\A(?:https?://(?:dx\.)?doi\.org/|doi:\s*)}i.freeze

      READ_LABELS = {
        "submittedVersion" => "Read (preprint)",
        "acceptedVersion" => "Read (accepted manuscript)",
        "publishedVersion" => "Read",
      }.freeze

      module_function

      def reading_copy(value)
        return unless value.is_a?(Hash) && READ_LABELS.key?(value["version"])

        url = value["url"]
        return unless url.is_a?(String) && url.match?(%r{\Ahttps://read\.turtletech\.us/read/[0-9a-f]{16}\z})

        { "url" => url, "version" => value["version"] }
      end

      def public_field(value)
        url = text(value)
        url.include?("/read/") && url.match?(/[?#&]for=/i) ? "" : url
      end

      def text(value)
        case value
        when nil, true, false, Hash, Array then ""
        else value.to_s.strip
        end
      end

      def split_name(name)
        if name.include?(",")
          family, given = name.split(",", 2).map(&:strip)
          return family.empty? || given.empty? ? { "literal" => name } : { "family" => family, "given" => given }
        end
        words = name.split
        words.length > 1 ? { "family" => words.pop, "given" => words.join(" ") } : { "literal" => name }
      end

      def author(raw)
        if raw.is_a?(Hash)
          family = text(raw["family"] || raw["last"])
          given = text(raw["given"] || raw["first"])
          return ["#{given} #{family}", { "family" => family, "given" => given }] unless family.empty? || given.empty?

          whole = [family, given, text(raw["literal"])].find { |part| !part.empty? }
          return [whole, { "literal" => whole }] if whole

          raw = raw["name"] || raw["full_name"]
        end
        name = text(raw)
        name.empty? ? nil : [name, split_name(name)]
      end

      def authors(raw)
        raw = raw.split(/\s+and\s+|;/) if raw.is_a?(String)
        raw = [raw] if raw.is_a?(Hash)
        raw.is_a?(Array) ? raw.filter_map { |item| author(item) } : []
      end

      def year(value)
        if value.is_a?(Hash)
          parts = value["date-parts"]
          return year(parts[0][0]) if parts.is_a?(Array) && parts[0].is_a?(Array) && !parts[0].empty?

          return year(value["year"])
        end
        text(value)[/(?<!\d)[12]\d{3}(?!\d)/]&.to_i
      end

      def tags(raw)
        raw = raw.split(",") if raw.is_a?(String)
        raw.is_a?(Array) ? raw.map { |tag| text(tag) }.reject(&:empty?) : []
      end

      def blank?(value)
        value.nil? || (value.respond_to?(:empty?) && value.empty?)
      end

      def normalize(item)
        meta = item["metadata"].is_a?(Hash) ? item["metadata"] : {}
        pick = lambda do |*keys|
          [meta, item].each do |source|
            keys.each { |key| return source[key] unless blank?(source[key]) }
          end
          nil
        end
        people = authors(pick.call("authors", "author"))
        # The API writes types outside its own list as {"Other": "Misc"}.
        type = pick.call("entry_type", "type")
        type = type.values.first if type.is_a?(Hash)
        type = text(type).downcase
        title = text(pick.call("title"))
        record = {
          "cite_key" => text(pick.call("cite_key", "citation_key", "key")),
          "title" => title.empty? ? "Untitled" : title,
          "authors" => people.map(&:first),
          "names" => people.map(&:last),
          "year" => %w[year published_year publication_year date issued].lazy.filter_map { |key| year(pick.call(key)) }.first,
          "venue" => text(pick.call(*VENUE_KEYS)),
          "doi" => text(pick.call("doi")).sub(DOI_PREFIX, ""),
          "url" => public_field(pick.call("url")),
          "oa_pdf_url" => public_field(pick.call("oa_pdf_url", "pdf_url", "open_access_url")),
          "abstract" => text(pick.call("abstract", "abstract_text")),
          "entry_type" => type.empty? ? "article" : type,
          "volume" => text(pick.call("volume")),
          "issue" => text(pick.call("issue", "number")),
          "pages" => text(pick.call("pages")),
          "tags" => tags(blank?(item["tags"]) ? pick.call("tags", "keywords") : item["tags"]),
        }
        copy = reading_copy(item["reading_copy"])
        record["reading_copy"] = copy if copy
        record
      end

      def normalize_all(payload)
        return [] unless payload.is_a?(Hash)

        raw = payload["entries"] || payload["items"]
        raw.is_a?(Array) ? raw.grep(Hash).map { |item| normalize(item) } : []
      end
    end
  end
end
