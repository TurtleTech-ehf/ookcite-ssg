# frozen_string_literal: true

require "fileutils"

module Jekyll
  module OokCite
    if defined?(::Jekyll::Hooks)
      ::Jekyll::Hooks.register :site, :post_write do |site|
        dest = File.join(site.dest, "assets", "ookcite")
        FileUtils.mkdir_p(dest)
        assets_dir = File.expand_path("../../../assets", __dir__)
        %w[ookcite-ssg.css ookcite-ssg.js].each do |fname|
          src = File.join(assets_dir, fname)
          FileUtils.cp(src, File.join(dest, fname)) if File.exist?(src)
        end
        (site.data["ookcite_bibs"] || {}).each do |tok, bib|
          File.write(File.join(dest, "#{tok}.bib"), bib) unless bib.to_s.empty?
        end
      end
    end
  end
end
