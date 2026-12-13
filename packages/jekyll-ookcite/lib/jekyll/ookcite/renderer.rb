# frozen_string_literal: true

require "cgi"
require "json"

module Jekyll
  module OokCite
    module Renderer
      module_function

      def esc(val)
        CGI.escapeHTML(val.to_s)
      end

      def parse_args(markup)
        opts = {}
        tokens = markup.to_s.strip.scan(/([a-zA-Z0-9_-]+)=(?:"([^"]*)"|'([^']*)'|(\S+))|(\S+)/)
        tokens.each do |k, dq, sq, bare, positional|
          if k
            opts[k.downcase] = dq || sq || bare || ""
          elsif positional && !opts.key?("token")
            opts["token"] = positional
          end
        end
        opts
      end

      def normalize_entries(payload)
        return [] unless payload.is_a?(Hash)

        raw = payload["entries"] || payload["items"] || []
        raw.filter_map do |it|
          next unless it.is_a?(Hash)

          authors = Array(it["authors"]).map do |a|
            a.is_a?(Hash) ? (a["name"] || [a["given"], a["family"]].compact.join(" ")) : a.to_s
          end.reject(&:empty?)
          doi = it["doi"].to_s.strip.sub(%r{\Ahttps?://(?:dx\.)?doi\.org/}i, "")
          {
            "cite_key" => it["cite_key"] || it["key"] || "",
            "title" => it["title"] || "Untitled",
            "authors" => authors,
            "year" => it["year"] || it["published_year"],
            "venue" => it["venue"] || it["journal"] || "",
            "doi" => doi,
            "url" => it["url"] || "",
            "oa_pdf_url" => it["oa_pdf_url"] || it["pdf_url"] || "",
            "abstract" => it["abstract"] || "",
            "bibtex" => it["bibtex"] || "",
            "entry_type" => (it["entry_type"] || "article").to_s.downcase,
            "tags" => Array(it["tags"]).map(&:to_s),
          }
        end
      end

      def render_collection(token, payload, opts: {}, api_base: DEFAULT_API_BASE, app_base: DEFAULT_APP_BASE, bib_href: nil)
        entries = normalize_entries(payload)
        limit = opts.fetch("limit", "0").to_i
        entries = entries.first(limit) if limit.positive?
        title = opts["title"] || (payload && payload["name"]) || "OokCite Collection (#{token})"
        desc = (payload && payload["description"]).to_s
        group = opts["group"] || "year"
        facets = opts.fetch("facets", "true") != "false"
        search = opts.fetch("search", "true") != "false"
        shared_url = "#{app_base.chomp('/')}/shared/#{esc(token)}"
        export_url = bib_href || "#{api_base.chomp('/')}/api/v1/shared/#{esc(token)}/export.bib"

        list_html = if entries.empty?
                      %(<div class="ook-empty">Loading references from <a href="#{shared_url}" target="_blank" rel="noopener">OokCite</a>&hellip;</div>)
                    else
                      items = entries.map do |e|
                        %(<li class="ook-entry"><div class="ook-entry-main"><span class="ook-entry-title">#{esc(e['title'])}</span><div class="ook-authors">#{esc(e['authors'].first(6).join(', '))}</div></div></li>)
                      end.join
                      %(<ul class="ook-list">#{items}</ul>)
                    end

        json_tag = entries.empty? ? "" : %(<script type="application/json" data-ook-data="1">#{JSON.generate(entries).gsub('</', '<\\/')}</script>)

        <<~HTML
          <div class="ookcite-widget ookcite-widget--rich">
            <div class="ookcite-shell" data-ook-token="#{esc(token)}" data-ook-name="#{esc(title)}" data-ook-custom-title="#{esc(title)}" data-ook-api="#{esc(api_base.chomp('/'))}" data-ook-app="#{esc(app_base.chomp('/'))}" data-ook-group="#{esc(group)}" data-ook-search="#{search}" data-ook-facets="#{facets}" data-ook-limit="#{limit}">
              <div class="ook-header">
                <div class="ook-heading-wrap">
                  <span class="ook-title">#{esc(title)}</span>
                  #{entries.empty? ? '' : %(<span class="ook-count">#{entries.length}</span>)}
                  #{desc.empty? ? '' : %(<p class="ook-desc">#{esc(desc)}</p>)}
                </div>
                <div class="ook-actions">
                  <a class="ook-btn" href="#{esc(export_url)}" download="#{esc(token)}.bib">Export .bib</a>
                  <a class="ook-btn ook-btn--primary" href="#{shared_url}" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a>
                </div>
              </div>
              <div class="ook-controls"></div>
              <div class="ook-body">#{list_html}</div>
              #{json_tag}
              <div class="ook-footer"><span>Filter or select entries to export .bib / CSL-JSON</span><span>Powered by <a href="#{esc(app_base.chomp('/'))}/" target="_blank" rel="noopener">OokCite</a></span></div>
            </div>
          </div>
        HTML
      end

      def render_bib(token, bib_text, opts: {}, app_base: DEFAULT_APP_BASE, bib_href: nil)
        title = opts["title"] || "BibTeX (#{token})"
        open_attr = opts["collapsed"] == "true" ? "" : " open"
        shared_url = "#{app_base.chomp('/')}/shared/#{esc(token)}"
        export_url = bib_href || "#{DEFAULT_API_BASE}/api/v1/shared/#{esc(token)}/export.bib"
        <<~HTML
          <div class="ookcite-bib-block">
            <div class="ook-bib-head">
              <span class="ook-title">#{esc(title)}</span>
              <div class="ook-actions">
                <button type="button" class="ook-btn" data-ook-copy-text="#{esc(bib_text)}">Copy .bib</button>
                <a class="ook-btn" href="#{esc(export_url)}" download="#{esc(token)}.bib">Download .bib</a>
                <a class="ook-btn ook-btn--primary" href="#{shared_url}" target="_blank" rel="noopener noreferrer">Open in OokCite &rarr;</a>
              </div>
            </div>
            <details class="ook-bib-details"#{open_attr}><summary>BibTeX source (#{esc(token)}.bib)</summary><pre class="ook-bib-pre"><code>#{esc(bib_text)}</code></pre></details>
          </div>
        HTML
      end
    end
  end
end
