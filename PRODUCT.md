# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
In-house legal teams (confirmed), mainly in Lebanon and the Gulf, working in Arabic and English on the same screen. They review vendor and lease contracts and need to check them against local law before advising the business.

## Product Purpose
Clausewise answers questions about a contract using only the contract text. When a question needs outside law (statute, regulation, case), it hands a research task to the ChatbotAi Chrome extension, which browses and returns findings with sources. Success: the lawyer can verify every claim in a few seconds.

## Positioning
Contract answers and outside research stay separate and labelled. Research is sourced (link, quoted excerpt, date fetched) and never blended into contract facts. Contract text is never sent to web searches.

## Operating Context
- Runs in a browser, as a Windows desktop window (pywebview), or in Docker.
- Research runs through the ChatbotAi side-panel extension on the same machine, paired by a token.
- Inputs: pasted text, PDF, .txt. Scanned PDFs have no text and are rejected.

## Capabilities and Constraints
- Answers come from the contract only; "Not found in the document." when absent.
- Research is started by the lawyer, who approves the query first (confidential text must not leak).
- Mixed RTL and LTR text everywhere (`dir=auto`).
- Open decision: whether Clausewise must work without the extension (default: yes, research button disabled with a clear reason).
- Inferred, not confirmed: jurisdiction is not auto-applied to searches.

## Brand Commitments
Existing name "Clausewise". No logo guidance beyond `assets/icon.ico`.

## Evidence on Hand
`sample-contract.txt` and `sample-contract.pdf` (fictional lease, English and Arabic). No real client data, testimonials or benchmarks; do not fabricate any.

## Product Principles
1. Sources first: a finding without a checkable source is not shown as a finding.
2. Contract facts and outside research never merge unlabelled.
3. The lawyer stays in control: nothing browses or leaves the machine without their approval.
4. Arabic is first-class, not an afterthought.
5. Smallest working feature set; no unrequested options.

## Accessibility & Inclusion
Arabic and English RTL/LTR support; keyboard-operable; readable contrast in light and dark.
