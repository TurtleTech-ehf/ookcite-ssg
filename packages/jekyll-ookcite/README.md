# Jekyll publication lists

Jekyll fetches a public [OokCite](https://ookcite.turtletech.us/) collection, caches the records and writes a `.bib` file. Visitors can filter by year or venue and [read a paper](https://read.turtletech.us/) when the author has shared a public copy.

## Install

Add the gem from this repository to your `Gemfile` and run `bundle install`.

```ruby
group :jekyll_plugins do
  gem "jekyll-ookcite",
      git: "https://github.com/TurtleTech-ehf/ookcite-ssg",
      glob: "packages/jekyll-ookcite/*.gemspec"
end
```

## Usage

Add to `_config.yml`:

```yaml
plugins:
  - jekyll-ookcite

ookcite:
  collections:
    femtolab: MIBWB7dXfZki
```

Include assets in your layout `<head>`:

```html
<link rel="stylesheet" href="{{ '/assets/ookcite/ookcite-ssg.css' | relative_url }}">
<script defer src="{{ '/assets/ookcite/ookcite-ssg.js' | relative_url }}"></script>
```

Embed collections and `.bib` exports in any page or post:

```liquid
{% ookcite_collection femtolab group=year facets=true %}
{% ookcite_bib femtolab collapsed=true %}
```
