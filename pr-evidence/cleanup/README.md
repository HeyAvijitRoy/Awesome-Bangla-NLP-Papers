# SonarCloud cleanup — regression verification

Feature commit: [1e766ba](https://github.com/HeyAvijitRoy/Awesome-Bangla-NLP-Papers/commit/1e766ba985a3240368bc53eb95c8f2a6dc450527)
Baseline: d14f0c785141e1ae85cdb27350eb1c614a8cf95a

## Verification

- 38 unit/integration tests passed; all five site JavaScript files passed syntax checks.
- Both variants rebuilt the same 1,631 existing bibliography records plus five controlled fixture records: 1,636 paper pages, 3,677 authors, 12 topics.
- 5,426 generated HTML files and all 8 JSON files matched byte-for-byte, including graph nodes, edges and map positions. All 5,448 HTML/JSON/XML paths matched. 13 XML feeds differed only in generated updated timestamps; sitemap matched exactly.
- 5,369 card-rendering inputs matched exactly; all 5,369 cards were rendered again and validated as unique, intact 1200 × 630 PNGs. All 5,369 generated-page Open Graph card references resolved.
- 1,000 randomized identity datasets and 10,000 randomized identifier strings produced identical results before and after cleanup.
- Desktop and mobile browser regressions passed on both builds. Seven of eight screenshot pairs had identical pixels; the remaining map screenshot differed in 40 pixels while map data, route behavior and assertions matched.
- The OpenAlex cache was byte-for-byte unchanged.

Screenshots from the cleaned build: [same-name author directory](01-same-name-directory.png), [no false co-author connection](05-no-false-connection.png), [mobile directory](07-mobile-directory.png). Artificial fixture IDs and names are not claims about real researchers. These files are not on the PR feature branch.

A live authenticated OpenAlex refresh remains outstanding. The SonarCloud reanalysis was still running when this comparison completed.
