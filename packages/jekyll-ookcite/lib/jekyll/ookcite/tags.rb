# frozen_string_literal: true

begin
  require "liquid"
rescue LoadError
  # Allow unit testing client/renderer even when jekyll/liquid is absent.
end

module Jekyll
  module OokCite
    if defined?(::Liquid::Tag)
      class CollectionTag < ::Liquid::Tag
        def initialize(tag_name, markup, tokens)
          super
          @opts = Renderer.parse_args(markup)
        end

        def render(context)
          site = context.registers[:site]
          cfg = (site && site.config["ookcite"]) || {}
          collections = cfg["collections"] || {}
          raw = @opts["token"].to_s
          token = Client.validate_token(collections[raw] || raw)
          api_base = cfg["api_base"] || DEFAULT_API_BASE
          app_base = cfg["app_base"] || DEFAULT_APP_BASE
          payload, bib = Client.fetch_bundle(
            token,
            api_base: api_base,
            cache_dir: cfg["cache_dir"] || ".ookcite_cache",
            ttl: (cfg["cache_ttl"] || 3600).to_i,
            offline: cfg["offline"] == true
          )
          if site
            site.data["ookcite_bibs"] ||= {}
            site.data["ookcite_bibs"][token] = bib unless bib.empty?
          end
          bib_href = bib.empty? ? nil : "/assets/ookcite/#{token}.bib"
          Renderer.render_collection(token, payload, opts: @opts, api_base: api_base, app_base: app_base, bib_href: bib_href)
        end
      end

      class BibTag < ::Liquid::Tag
        def initialize(tag_name, markup, tokens)
          super
          @opts = Renderer.parse_args(markup)
        end

        def render(context)
          site = context.registers[:site]
          cfg = (site && site.config["ookcite"]) || {}
          collections = cfg["collections"] || {}
          raw = @opts["token"].to_s
          token = Client.validate_token(collections[raw] || raw)
          api_base = cfg["api_base"] || DEFAULT_API_BASE
          app_base = cfg["app_base"] || DEFAULT_APP_BASE
          _payload, bib = Client.fetch_bundle(
            token,
            api_base: api_base,
            cache_dir: cfg["cache_dir"] || ".ookcite_cache",
            ttl: (cfg["cache_ttl"] || 3600).to_i,
            offline: cfg["offline"] == true
          )
          bib_href = bib.empty? ? nil : "/assets/ookcite/#{token}.bib"
          Renderer.render_bib(token, bib, opts: @opts, app_base: app_base, bib_href: bib_href)
        end
      end

      ::Liquid::Template.register_tag("ookcite_collection", CollectionTag)
      ::Liquid::Template.register_tag("ookcite_bib", BibTag)
    end
  end
end
