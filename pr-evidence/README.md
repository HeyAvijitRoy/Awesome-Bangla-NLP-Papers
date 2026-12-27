# Author disambiguation — validation evidence

**Tested feature commit:** [d14f0c7](https://github.com/HeyAvijitRoy/Awesome-Bangla-NLP-Papers/commit/d14f0c785141e1ae85cdb27350eb1c614a8cf95a)

This separate evidence branch is not part of the upstream PR diff. It contains genuine local browser screenshots and rendered social preview PNGs using the project's original fonts. Names beginning with "Identity Fixture" and their checksum-valid ORCID-like values are artificial test data, not claims about real researchers. No synthetic papers, evidence images, or refreshed metadata were committed to the feature branch.

## Results

- 38 automated unit/integration tests passed, including refresh-to-site integration with mocked OpenAlex responses and failed-refresh cache preservation.
- Existing bibliography (1,631 records) plus five synthetic test papers generated 1,636 paper pages, 3,677 author profiles, 12 topic pages and 5,369 social preview PNGs.
- Every generated PNG passed size (1200 × 630), integrity and unique output path checks.
- 5,358 author/paper/topic/year Open Graph image references resolved to generated images.
- Desktop and mobile browser checks passed; JavaScript syntax checks passed.
- Full live refresh is pending because the unauthenticated OpenAlex API returned HTTP 429. The old cache was byte-for-byte unchanged. No claim is made that mocked responses were live data.

## Evidence

- [Same-name directory](01-same-name-directory.png)
- [Author profile](02-orcid-author-profile.png)
- [Ambiguous legacy URL](04-legacy-name-choice.png)
- [Prevention of false co-author connection](05-no-false-connection.png)
- [Correct co-author connection](06-correct-coauthor-link.png)
- [Mobile author directory](07-mobile-directory.png)
- [Existing paper regression](08-existing-paper-regression.png)
- [Preview A](social-preview-fixture-alpha.png) and [Preview B](social-preview-fixture-beta.png)
- [Final automated tests](regression-tests.log), [browser checks](browser-check.txt), [card-build results](social-card-build.log), [live refresh attempt](live-refresh-attempt.log)

A full authenticated OpenAlex refresh on an isolated test branch is recommended before merging. An ORCID checksum validates format, not ownership; author attribution depends on the accuracy of the source metadata.
