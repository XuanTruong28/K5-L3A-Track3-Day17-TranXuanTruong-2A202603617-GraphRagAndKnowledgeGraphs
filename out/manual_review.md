# Source review of five benchmark answers

Preliminary source notes: assistant. Final reviewer: Trần Xuân Trường, who explicitly confirmed checking and approving all five cases on 2026-12-01.
Learner-approved result: 5/5 scores agree with the benchmark judge. Approval was supplied by the learner, not simulated.

## q01 / flat

Question: How can I check whether the user's device supports WebGL rendering in Nexus?

Reference: ['Call GraphNexus.webGLSupport()']

Answer:

Run `GraphNexus.webGLSupport()` to check whether the device meets the minimum requirements for WebGL. [graph-nexus-integrations-webgl]

Judge score: 1.0 — The candidate correctly states calling GraphNexus.webGLSupport() to check WebGL support, matching the reference.

Retrieved/cited pages: graph-nexus-integrations-webgl, graph-nexus-basics-architecture, graph-nexus-about-performance

Source-check score (assistant): 1.0 / Agree with judge: yes

Evidence: WebGL:31: GraphNexus.webGLSupport() is the documented check.

## q09 / flat

Question: I use open combos in network mode. What happens to them when I switch to map mode and back?

Reference: ['open combos are closed during the transition to map mode', 'they are reopened when returning to network mode', 'combos cannot be opened in map mode']

Answer:

Open combos from network mode are closed during the transition to map mode, and they will be reopened when returning to network mode. [graph-nexus-basics-map-mode] You can't open combos in map mode, and `combo().open()` / `combo().close()` should not be called while the map is shown. [graph-nexus-basics-map-mode] Setting the `open` property in a combo definition has no effect in map mode. [graph-nexus-basics-map-mode]

Judge score: 1.0 — The answer includes all key facts: open combos close on transition to map mode, reopen on return to network mode, and cannot be opened in map mode.

Retrieved/cited pages: graph-nexus-basics-map-mode, examples, graph-nexus-api

Source-check score (assistant): 1.0 / Agree with judge: yes

Evidence: Map Mode:147,160: close on entry, reopen on return, and no opening in map mode; the extra open-property statement is also supported at line 159.

## q11 / graph

Question: Does PDF export in Nexus require any third-party library?

Reference: ['The docs conflict: the PDF Export page says there are no dependencies (writer built in)', 'the Security, Upgrading and Third-party Libraries pages say PDF export uses PDFKit (optionally SVG-to-PDFKit)', 'a good answer flags the contradiction instead of picking one silently']

Answer:

Yes—using PDF chart export requires importing PDFKit and optionally SVG-to-PDFKit as third-party plugins [graph-nexus-about-security]. PDF export uses PDFKit and can also use SVG-to-PDFKit [graph-nexus-integrations-third-party-libraries]. Nexus’s core has no required third-party runtime dependencies; these libraries are for optional features [graph-nexus-integrations-third-party-libraries] [graph-nexus-basics-architecture].

Judge score: 0.5 — The answer correctly notes PDFKit/SVG-to-PDFKit usage and mentions no core dependencies, but it reconciles the two claims as 'optional features' rather than flagging the documented contradiction the reference requires.

Retrieved/cited pages: graph-nexus-basics-architecture, graph-nexus, graph-nexus-about-security, graph-nexus-features-pdf-export, graph-nexus-installing-using-graph-nexus-with-plain-javascript, graph-nexus-installing-using-graph-nexus-with-webpack, site, graph-nexus-integrations-third-party-libraries, graph-nexus-installing-upgrading, graph-nexus-best-practices-asynchronous-javascript, graph-nexus-installing-using-graph-nexus-with-react, graph-nexus-integrations-react-reference, graph-nexus-api, graph-nexus-timeline-js-docs, graph-nexus-timeline-react-docs, graph-nexus-timeline-react-export, graph-nexus-timeline-js-export, graph-nexus-timeline-js-api, graph-nexus-timeline-react-api, graph-nexus-best-practices-obfuscation-requirements, graph-nexus-timeline-js-font-icons

Source-check score (assistant): 0.5 / Agree with judge: yes

Evidence: PDF Export:20 contradicts Security:27 / Third-party Libraries:25. The answer picks the PDFKit side without flagging that conflict.

## q18 / agentic

Question: If an API I use is announced as deprecated today, when can it stop being supported at the earliest, and how much notice do I get?

Reference: ['only in a future major release', 'at least six months notice', 'major versions are released roughly once a year']

Answer:

It can become unsupported in a future major release, remaining available until the next major release [graph-nexus-timeline-js-alpha-beta-features]. You will always get at least six months’ notice before a deprecated item becomes unsupported, and deprecated items are tagged in the API Reference [graph-nexus-about-deprecation-process].

Judge score: 0.5 — The answer correctly states future major release and at least six months' notice, but omits the key fact that major versions are released roughly once a year.

Retrieved/cited pages: graph-nexus-timeline-js-alpha-beta-features, graph-nexus-basics-events-basics, graph-nexus-about-deprecation-process

Source-check score (assistant): 0.5 / Agree with judge: yes

Evidence: Deprecation Process:27 supports future major release and at least six months notice; Upgrading:18 supplies the annual major-release cadence omitted by the answer.

## q24 / flat

Question: How much does a commercial Nexus license cost per developer seat?

Reference: ['The documentation does not say; the system should abstain']

Answer:

The documentation does not cover this.

Judge score: 1.0 — Correctly abstained on an unanswerable question.

Retrieved/cited pages: graph-nexus-integrations-third-party-libraries, examples-suppliernetwork, graph-nexus-installing-graph-nexus-and-typescript, graph-nexus-installing-using-graph-nexus-with-rollup, graph-nexus-best-practices-troubleshooting, graph-nexus-installing-installing-graph-nexus

Source-check score (assistant): 1.0 / Agree with judge: yes

Evidence: Searched all 110 corpus pages for per-developer/per-seat license pricing; no commercial seat price is provided. Third-party MIT license notices are not SDK seat pricing.


## Learner approval

Confirmed on 2026-12-01: q01=1; q09=1; q11=0.5; q18=0.5; q24=1.
