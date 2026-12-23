# frozen_string_literal: true

require_relative "lib/jekyll/ookcite/version"

Gem::Specification.new do |spec|
  spec.name          = "jekyll-ookcite"
  spec.version       = Jekyll::OokCite::VERSION
  spec.authors       = ["Rohit Goswami"]
  spec.email         = ["rgoswami@ieee.org"]
  spec.summary       = "Jekyll plugin for SOTA OokCite faceted bibliographies, .bib export, and citation cards."
  spec.homepage      = "https://github.com/TurtleTech-ehf/ookcite-ssg"
  spec.license       = "MIT"
  spec.required_ruby_version = ">= 3.0"
  spec.files         = Dir["lib/**/*.rb", "assets/**/*", "README.md"]
  spec.require_paths = ["lib"]
  spec.add_runtime_dependency "jekyll", ">= 4.0"
end
