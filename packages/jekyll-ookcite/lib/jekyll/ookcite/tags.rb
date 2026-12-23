# frozen_string_literal: true

begin
  require "liquid"
rescue LoadError
  # Allow unit testing client/renderer even when jekyll/liquid is absent.
end

module Jekyll
  module OokCite
    if defined?(::Liquid::Tag)
      # What both tags need: the collection, and where its BibTeX file will be.
      class BaseTag < ::Liquid::Tag
        def initialize(tag_name, markup, tokens)
          super
          @opts = Renderer.parse_args(markup)
        end

        def load(context)
          site = context.registers[:site]
          cfg = (site && site.config["ookcite"]) || {}
          raw = @opts["token"].to_s
          token = Client.validate_token((cfg["collections"] || {})[raw] || raw)
          api_base = cfg["api_base"] || DEFAULT_API_BASE
          payload, bib = Client.fetch_bundle(
            token,
            api_base: api_base,
            cache_dir: cfg["cache_dir"] || ".ookcite_cache",
            ttl: (cfg["cache_ttl"] || 3600).to_i,
            offline: cfg["offline"] == true
          )
          urls = { api_base: api_base, app_base: cfg["app_base"] || DEFAULT_APP_BASE }
          if site && !bib.empty?
            # The generator writes these files after the pages.
            (site.data["ookcite_bibs"] ||= {})[token] = bib
            urls[:bib_href] = "#{site.config['baseurl'].to_s.chomp('/')}/assets/ookcite/#{token}.bib"
          end
          [token, payload, bib, urls]
        end
      end

      class CollectionTag < BaseTag
        def render(context)
          token, payload, _bib, urls = load(context)
          Renderer.render_collection(token, payload, opts: @opts, **urls)
        end
      end

      class BibTag < BaseTag
        def render(context)
          token, _payload, bib, urls = load(context)
          Renderer.render_bib(token, bib, opts: @opts, **urls)
        end
      end

      ::Liquid::Template.register_tag("ookcite_collection", CollectionTag)
      ::Liquid::Template.register_tag("ookcite_bib", BibTag)
    end
  end
end
