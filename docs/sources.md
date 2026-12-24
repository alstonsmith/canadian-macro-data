# Source terms and limits (T0)

Read 2026-11-04 from the official pages listed. Anything not confirmed is marked **UNVERIFIED**.

The Bank of Canada terms page and Valet how-to page were read again on 2026-11-23. That reading was done by an automated page fetch, and the quotes recorded below have not been re-checked against the pages by a person.

## Statistics Canada, Web Data Service (WDS)
Page: https://www.statcan.gc.ca/en/developers/wds/user-guide

Confirmed:
- Server limits: "50 requests per second with a individual IP address limit of 25 requests per second."
- Per-request data-point limits exist ("there will be limits to the number of data points per request") but **no number is given** on the pages read.
- Availability: between midnight and 8:30 a.m. Eastern, some methods return no data; tables locked during updates may return HTTP 409. **Refresh jobs must not run in that window and must treat 409 as retry-later.**
- A coordinate has at most 10 dimensions (structural, not a request cap).

Re-read 2026-12-05 (automated page fetch; quotes not re-checked by a person). Confirmed word for word, from the first 39,937 of 235,324 characters of the guide:
- Limits: "Server limits of 50 requests per second with a individual IP address limit of 25 requests per second." Nothing says whether there is also a per-minute or per-day cap.
- "Web Data Service methods are not meant to obtain large data updates, as there will be limits to the number of data points per request." The guide gives **no number** for that limit and points to a "Delta File" for large volumes.
- Full-table CSV: `getFullTableDownloadCSV/<8-digit product id>/en` returns a link to a zip file, for example `https://www150.statcan.gc.ca/n1/tbl/csv/14100287-eng.zip`. No size, frequency or rate guidance is given for it.
- Release timing: "Data updates will be available every business day at 8:30 am Eastern Standard Time." `getChangedCubeList/<ISO date>` lists tables changed on a day; `getChangedSeriesList` lists series changed today. The guide recommends no polling interval and links no separate release-schedule page.
- The midnight to 8:30 a.m. Eastern window and the 409 response are as already recorded above.
- Robots file `https://www150.statcan.gc.ca/robots.txt` sets "Crawl-delay: 2" for all agents and does not disallow `/t1/`. It does disallow `.csv` and `.xlsx` paths on the main site, which is separate from the WDS download links above.

Statistics Canada Open Licence (page "Date modified: 2025-07-10", https://www.statcan.gc.ca/en/reference/licence), read 2026-12-05:
- For information reproduced as is: "Source: Statistics Canada, name of product, reference date. Reproduced and distributed on an "as is" basis with the permission of Statistics Canada."
- For a product that adapts or incorporates the information (so our charts and derived values such as year-over-year change): "Adapted from Statistics Canada, name of product, reference date. This does not constitute an endorsement by Statistics Canada of this product."
- Conditions include: do not suggest StatCan endorses us or our use, reproduce the information accurately, and do not misrepresent the information or its source. StatCan's name and logos may not be used without written authorization.
- The licence says StatCan "may modify this licence at any time". Re-read it before each publication cycle.
- Our current CPI attribution in `catalog.py` does not use this wording. T24 fixes that.

UNVERIFIED:
- **Per-request data-point and vector limits.** No number is published in the text read. A third-party R package says to split batches over 300; not confirmed.
- About 155,000 characters of the user guide (characters 39,937 to 139,937 and 179,874 to 235,324 of 235,324) came back only as a model-written summary, not word for word. That span is mostly code-set tables; a person should skim it for any extra limits.
- The table pages for 14-10-0287-01, 36-10-0434-01 and 17-10-0009-01 returned HTTP 403 to the automated fetch, so those tables' titles, frequencies and reference periods are unconfirmed. T25 to T27 confirm them through the WDS metadata.
- Which of the two notices above applies to each output, since the licence page does not say. This is a reading of the wording; the author should confirm it in T24.

Decision for the code: default throttle is far below the limit (1 request per second), prefer full-table CSV (one download per table), and schedule StatCan checks after 8:30 a.m. ET.

## Bank of Canada
Terms: https://www.bankofcanada.ca/terms/  Valet how-to: https://www.bankofcanada.ca/valet-api-how-to/

Confirmed:
- Free use, copy, distribution and transmission of website content, subject to conditions.
- Attribution: "You must attribute the Bank of Canada as the source of the content, and indicate if changes were made."
- Non-endorsement: use must not suggest the Bank endorses us or our use of the content.
- Due diligence: "You must exercise due diligence in ensuring the accuracy of any content you reproduce."
- Commercial use: the terms do not prohibit it. If content is provided through paid services or put in documents for sale, buyers must be told before sale that the content came from the Bank's site and is free there (section 1.3). Not relevant while outputs are free. **Open question for the author:** whether posting to a paid Substack tier counts as a paid service. The terms do not say.
- Exceptions: no bank note images; logo and wordmark not reproducible without written permission; third-party content not covered. **Do not use the Bank's logo in charts.**
- Must not circumvent request limits. No numeric Valet limit is published. Guidance: cache data that updates daily, start slowly, back off on failure.
- Exchange rates are not intended as a benchmark for executing trades (relevant if exchange rates are added later).
- No named licence: the terms page does not mention the Open Government Licence or any other named licence. The permission is the one in the terms themselves.
- No exact credit wording is required. Attribution may be given "in any reasonable manner".
- Nothing specific about charts or calculated values. The only related duties are "indicate if changes were made" and the accuracy duty above.
- Third-party content (section 2.3) is not licensed to us "unless it expressly indicates that You may do so". The policy rate is the Bank's own series. Check this again for any series the Bank sources from a vendor, such as exchange rates.
- No last-updated date is shown, and the Bank may change the terms "at any time without prior notice". Re-read them before any new publication cycle, and keep the read date above current.

Attribution line for the policy rate (as stored in `catalog.py` and drawn on the chart). On 2026-11-23 this was judged to meet the terms: it names the Bank as the source, says values are reproduced as published and that derived values are calculated by this project, and says nothing that suggests the Bank endorses us.
> Source: Bank of Canada, Valet API, series V39079. Figures are reproduced as published; any derived values are calculated by this project.

An "accessed <date>" part, which an earlier draft had, is not required by the terms and is not in the stored text. The data release date is drawn separately on the chart.

UNVERIFIED:
- Whether the Valet API has terms beyond the terms page above. See the Valet section below. The Valet how-to page points to the terms page only, but the Valet endpoint documentation could not be read.

Resolved:
- Policy-rate series: `V39079`, labelled "Target for the overnight rate (business daily)" in the live Valet response (`seriesDetail`), unit "Percent".
- Fixture `tests/fixtures/boc_policy_rate.json` (3 observations, 2026-11-09 to 2026-11-11) matches the live Valet response: identical `seriesDetail` and `terms` blocks, same observation shape and values. Checked against one live fetch on 2026-11-13 (4,568 observations, 2009-04-21 to 2026-11-11). Valet publishes no release date, so the latest observation date is stored as the release date.

## Bank of Canada Valet API
Pages: how-to https://www.bankofcanada.ca/valet-api-how-to/  Endpoint documentation https://www.bankofcanada.ca/valet/docs  Governing terms: https://www.bankofcanada.ca/terms/

Confirmed (how-to page, read 2026-11-23):
- Terms: "When using the Valet API, be sure to read and follow our terms of use and disclaimers." It links to the terms page above, so the Bank of Canada terms in the previous section apply. The how-to page states no separate licence, attribution rule or redistribution rule of its own.
- Access: no registration, no access key and no cost.
- Request shape: every route begins with `https://www.bankofcanada.ca/valet/` (or the French-language `https://www.banqueducanada.ca/valet/`). Every call must include at least one of `seriesName`, `groupName` or `format`. Formats are JSON, CSV and XML.
- Limits: **no numeric limit is published** on the page read. The terms page names the Valet API as an example of a service whose request limits must not be circumvented. The how-to guidance is "Start slow during peak times", "Retry with care: If a request fails, wait before trying again", and "Use caching when possible", for example for data that updates once a day.
- Timing: "there may be a brief processing delay before data appears in the Valet API." The how-to page gives no release schedule per series. This is why the app stores the latest observation date as the release date (see the Bank of Canada section).

UNVERIFIED:
- The endpoint documentation page (`/valet/docs`) could not be read: it is built in the browser, and the automated fetch returned only the words "Valet API". It may state request limits or terms that the how-to page does not. **A person should read it in a browser, and the result should be recorded here.**
- The observations endpoint format. The how-to page does not describe it. The code relies on the saved sample response, which matched a live response on 2026-11-13 (see "Resolved" above).
- The how-to page shows no last-updated date.

Decision for the code: keep the default throttle, back off on failure, and cache daily data instead of re-fetching it. T3 already records the throttle and back-off (see "Consequences for the build"). Whether the code caches daily Valet data has not been checked.

## Consequences for the build
- Valet: before the first scheduled live refresh, read `/valet/docs` in a browser and record any limits above.
- T3: default throttle 1 request per second; honour 409 and 5xx with backoff; no jobs in the StatCan 00:00 to 08:30 ET window.
- T4: record the chosen series id from the live series list once, then save it as a fixture.
- T7: read the StatCan Open Licence page before writing the final acknowledgement.
- Chart and narrative text must say "indicate if changes were made" when values are derived (e.g. YoY %).

## Bank of Canada: more series (checked 2026-12-04)
Source: the Valet series list (16,489 series) and the `FX_RATES_DAILY` and `bond_yields_benchmark` group pages, fetched once each. Both group pages point to the same terms page as the policy rate, https://www.bankofcanada.ca/terms/. The author chose these series on 2026-12-05.

| Dataset to add | Valet series | Label in the series list | Frequency |
|---|---|---|---|
| `boc_usd_cad` | `FXUSDCAD` | "USD/CAD" | Daily, one US dollar in Canadian dollars |
| `boc_yield_2y` | `BD.CDN.2YR.DQ.YLD` | "Benchmark bond yield, 2-year" | Daily |
| `boc_yield_5y` | `BD.CDN.5YR.DQ.YLD` | "Benchmark bond yield, 5-year" | Daily |
| `boc_yield_10y` | `BD.CDN.10YR.DQ.YLD` | "Benchmark bond yield, 10-year" | Daily |

- The exchange-rate group says: "All Bank of Canada exchange rates are indicative rates only, obtained from averages of aggregated price quotes from financial institutions", and is "typically published once each business day by 16:30 (ET)". Narratives and sources notes must not call these trading rates.
- Neither group page, as read, states that the content is third-party. That is not a confirmation: the Bank's research charts do cite outside sources (for example the London Stock Exchange). **Whether these series are the Bank's own content under terms section 2.3 is UNVERIFIED.** T21 settles it before any live fetch.
- Each request counts toward the Bank's "start slow" guidance. Six requests were made on 2026-12-04 (the two series lists were each fetched twice, because the first copies were discarded by mistake, plus the two group pages), spaced a few seconds apart. No numeric Valet limit is published.

## Canada Mortgage and Housing Corporation (read 2026-12-05)
Terms: https://www.cmhc-schl.gc.ca/about-us/terms-conditions ("Date Published: March 31, 2018"). Read by an automated page fetch; the quotes have not been re-checked by a person, and the French version was not read.

Confirmed:
- Copyright clause: "You are entitled to copy, download and print any content for your own personal use but you may not otherwise, copy, modify, rent, lease, loan, sell, redistribute, republish or reproduce, in whole or in part, any such content in any manner including electronic reproduction by "uploading" or "downloading," or create any derivative works based on such content, without CMHC's prior written consent."
- "CMHC may revise these Terms of Use at any time." Other rules forbid disrupting the site and disguising the origin of requests.
- The Open Government Licence – Canada (version 2.0) does not apply to CMHC's website content. It excludes "Information subject to other intellectual property rights", and no CMHC dataset on open.canada.ca was confirmed.
- No API, bulk download, rate limit or automated-access rule was found on the pages read.
- `https://www.cmhc-schl.gc.ca/robots.txt` disallows only PDF paths for all agents.

**Consequence:** an automated program that downloads CMHC data and republishes charts of it is not covered by the personal-use permission. This is a reading of the terms, not legal advice. CLAUDE.md forbids automating CMHC before a licence review, so T28 is a written request to CMHC and T29 stays blocked until CMHC answers.

### Data licence and decision (read 2026-12-24)
The reading above covered only the website terms. CMHC also publishes a **Licence Agreement for the Use of Data** ("Date Published: May 30, 2018"): https://www.cmhc-schl.gc.ca/professionals/housing-markets-data-and-research/housing-data/cmhc-licence-agreement-use-of-data . Statistics Canada carries a copy: https://www.statcan.gc.ca/en/reference/agreement_CMHC . Read through a page-fetch tool that returns mostly paraphrase, so it has not been checked word for word.

- It grants a revocable, royalty-free, non-exclusive licence to use, reproduce, publish, distribute or sell the Information and products made from it, and to sub-license those rights. Recipients must agree to the same terms.
- Conditions: reproduce accurately; acknowledge CMHC ("Source: Canada Mortgage and Housing Corporation (CMHC), name of product or information, reference date." to start, or "Adapted from ..." for derived products); imply no endorsement; use no CMHC marks; do not link data to identify people or businesses.
- CMHC may require use to be limited or discontinued, and may modify the agreement.
- It does not mention automated access, AI agents or request limits. Neither it nor the website terms says which prevails.

**Open data.** Some CMHC housing starts, under-construction and completion figures are Statistics Canada tables listed on open.canada.ca under the Open Government Licence - Canada, for example 34-10-0151-01 (https://open.canada.ca/data/en/dataset/ce77d11e-f70b-4203-ad99-b47e30378b19) and 34-10-0103-01 (https://open.canada.ca/data/en/dataset/0e5aeca2-9fc9-4eec-978e-dc30130d35d6). Rental and vacancy tables were not checked.

**Decision (author, 2026-12-24).** The project's use cases are judged covered and no request will be sent to CMHC. Figures are collected only from the Statistics Canada tables, so nothing is fetched automatically from CMHC's sites. This replaces the "Consequence" paragraph above. It is not legal advice.

UNVERIFIED:
- The Housing Market Information Portal (`www03.cmhc-schl.gc.ca/hmip-pimh/`) could not be read: the fetch failed with a parse error. Its download options, file formats and any rules for automated access are unknown.
- Robots rules for the `www03` host. Its robots address redirected to a non-root path and was not followed.
- The individual data-table pages (for example "Rental Market Survey – Data Tables") were not opened, so file formats are unknown.
- Whether CMHC has any datasets on open.canada.ca. Not searched.
- Request limits: none stated. Absence of a stated limit does not mean automated access is allowed.
