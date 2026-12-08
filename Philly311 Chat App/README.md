# Philly 311 Chat

A working, unofficial Philadelphia 311 chatbot prototype. It answers supported FAQs with official source links and uses a confirmed address to look up published collection days, sanitation districts, and police districts.

## Local service search (December 7, 2026)

The chatbot now searches a reviewed English/Spanish directory using a local multilingual sentence-similarity model. It selects existing topic IDs; all factual answers and official links still come from prepared records. Strong matches receive guidance, weaker matches ask the resident to choose, and unsupported questions offer the City directory and human help. Existing specific intent rules and emergency handling retain priority. Non-311 services remain excluded from proactive suggested chats.

Added 15 reviewed directory records (14 searchable services and one home-light clarification destination), for 43 total FAQ/directory records. New subjects include recycling bins, drop-off centers, household hazardous waste, donation, dead animals, vacant lots, rats, traffic signals, certificates, marriage services, property records, rental maintenance, and industrial noise. Reviewed sources and bilingual text live in `service_directory.json`; add services there rather than inventing responses in matching code. Review the official source and both translations before changing a record.

The local model is installed on this computer. Double-click **Start Philly 311 Chat.command** to use the project’s `.venv` environment. First startup loads the model in the background; keyword search works while it loads or if unavailable. `GET /api/health` reports actual readiness. For a copied project or fresh computer, **Set Up Local Search.command** installs the optional packages and downloads the pinned public model without an API key. This needs internet and roughly 1.6 GB of disk space here. Setup does not change global Python packages. To force the lightweight fallback, set `PHILLY311_SEARCH_MODE=lexical`. Running system `python3 server.py` also works without optional packages, with less phrase recognition.

Model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`; sentence-transformers 6.3.0. Runtime uses local files, safetensors, offline mode, and no remote model code. `.local-search/` stores downloaded model data and prepared catalog embeddings, never resident questions or rankings. Local matching has no hosted inference charges. Existing address/data requests still use their documented public services; separately configured optional hosted features retain their existing behavior.

Clarification buttons remain reusable throughout the conversation: scroll to an earlier answer and select another option to append guidance for that original question and make it the current topic. Each card retains its original question/options/context, even after unrelated turns. New chat and Clear this visit invalidate earlier cards. Numbered or exact-label text replies apply to the current pending clarification. Clarification selections preserve the original question and options. If the selected service needs an address, confirming one continues that question automatically. Starting a new chat or clearing the visit clears the pending clarification.

Validation: 114 Python checks with the real local model loaded; 36 client scenarios; Chrome verification of the initially closed launcher, light-service clarification, traffic-signal selection, and recycling-bin answer. A separate **synthetic** set of 30 routing examples produced 20 direct expected routes and 10 clarification choices containing the expected service, with zero incorrect routes. These examples are a development check, not a general accuracy estimate or independent resident testing. The remaining practical validation is testing new wording with residents/classmates and reviewing translations/accessibility.

Run the evaluation with `.venv/bin/python scripts/evaluate_routing.py --model`; omit `--model` for the keyword fallback. The examples in `tests/routing_evaluation.json` are never loaded into the matching corpus. The saved result is `routing_evaluation_report.json`. Ask testers to try their own descriptions before showing examples, record the expected department and observed answer/choices, and review wrong referrals before expanding coverage. Do not record personal addresses or other private information in test files.

## Embedded chat preview (December 1, 2026)

The default interface is now a compact bottom-right chat widget on a simplified, clearly labeled Philly311-style preview page. It uses the City blue/yellow palette and sans-serif typography, with a short greeting, five FAQ suggestions, and a message box. The launcher and minimize button preserve the conversation. The widget starts closed, showing only the chat launcher. Residents choose when to open it; minimizing returns to the launcher.

**Your location** opens address entry inside the conversation. Confirming a match collapses it and automatically continues the pending question. The **•••** menu contains New chat, Clear this visit, report preparation, fictional tracking, agency referrals, human help, service status, and privacy information. Official sources stay visible below answers; review dates/type labels are under **About this answer**, and feedback/corrections/tools are under **Feedback & more options**. Source-age warnings remain visible. On narrow or short viewports, the panel expands vertically and hides the redundant launcher while open.

This is a local design preview inspired by [the current official Philly311 page](https://www.phila.gov/departments/philly311/), not an integration deployed to that site. No external assets or new dependencies were added. Chrome review covered desktop and 250% zoom, minimize/reopen, public-address confirmation and automatic collection response, tools, Spanish labels, and clearing. Validation: 82 Python checks, 19 client scenarios, and browser script syntax checks. Photo editor interactions still need their own browser review.

## Start here

On a Mac, double-click **Start Philly 311 Chat.command**. Keep its window open while using the app. If macOS blocks the launcher, open Terminal in this folder and run:

```sh
python3 server.py
```

Then open **http://localhost:3110**. Python 3.10 or newer is required. No packages, API keys, paid accounts, or Node installation are needed. Address lookups require internet access. General FAQs work without internet once the page is loaded.

If port 3110 is in use, run `python3 server.py --port 3111` and open http://localhost:3111 instead. Stop the app with Control-C. The app listens only on your own computer.

## Try it

1. Ask “How do I report a pothole?” Check the linked official source.
2. Enter `1400 John F Kennedy Blvd` in **Your location**. This is a public example address.
3. Confirm the address returned by the Census Geocoder.
4. Ask “When is my trash day?”, “What is my sanitation district?”, or “What is my police district?”
5. Ask “What about holiday collection?” The app points to current City instructions rather than inventing a next-pickup date.
6. Remove the address to clear the active location. New chat clears messages while retaining the selected address. Closing or refreshing the tab clears both.

## What is working

- Responsive, keyboard-accessible chat interface with source links and suggested follow-up questions.
- 21 supported topics, including closure permits, voting, transit, parking tickets, water billing, language assistance, streetlights, plus: regular collection, sanitation district, police district, missed pickups, holidays, potholes, graffiti, dumping, abandoned vehicles, bulky items, request tracking, contact information, and submitting reports.
- Live address matching through the **U.S. Census Geocoder**, with Philadelphia County validation and user confirmation.
- Coordinate-based queries to **Philadelphia’s public ArcGIS boundary layers**. No restricted AIS key is used.
- Primary collection day, additional rubbish day when present in the dataset, sanitation district, and published police district.
- Dataset edit dates, clear unavailable/ambiguous-result messages, and links to current City channels.
- No database, browser storage, analytics, saved chat transcripts, or address logging by this application. Drafts, local photo previews, and feedback stay in this tab for the visit; report text is processed by the local server but not saved.

## Scope and accuracy

This is a local student prototype, not an official City application. It does not file requests, access private case status, verify property eligibility, calculate a holiday-adjusted next pickup date, or promise service response times.

By default it is a topic-matching chatbot, not a general-purpose language model. It recognizes common wording and a few follow-ups. Unsupported questions receive a fallback and contact information. Prepared FAQ wording was reviewed against official sources on **November 19, 2026** and does not update automatically.

The Census Geocoder interpolates locations from address ranges; a match does not prove an individual property exists or belongs to a person. Street-side and boundary-edge matches can select an incorrect service area. The app asks users to confirm a match and refuses to choose between conflicting boundary results. Use the official City lookup for final confirmation.

Published boundary data may be old. In initial testing the police layer’s edit date was September 17, 2020; the collection layer’s edit date was December 29, 2025. A successful live query does not mean the underlying data is current. The app displays the returned date and specifically warns about the police layer. Additional collection can be seasonal and collection policies can change independently of map updates.

Addresses go to the Census Bureau; confirmed coordinates go to Philadelphia’s ArcGIS service. Those providers have their own data handling and logs. The signed location token lives only in the browser tab, expires after one hour, and becomes invalid if the server restarts. Tokens are signed, not encrypted. They are not authentication credentials for any City system.

## Optional OpenAI topic recognition

The working default needs no AI key. If you want broader recognition of phrasing, the server includes an optional OpenAI connection. It classifies otherwise-unrecognized questions into one supported topic; all actual City answers still come from the prepared FAQs or map data. This deliberately prevents the model from inventing schedules, fees, or case statuses.

Set these variables in the same Terminal window before starting the app:

```sh
read -s 'OPENAI_API_KEY?Paste your OpenAI API key (hidden): '
echo
export OPENAI_API_KEY
export OPENAI_MODEL='YOUR_CHAT_COMPLETIONS_MODEL_WITH_STRUCTURED_OUTPUTS'
python3 server.py
```

Replace the model placeholder with a model available to your OpenAI project that supports Chat Completions and JSON-schema structured outputs. This project does not read `.env` files automatically. Do not paste the key into chat, the browser, source files, or this README. API use may incur charges. Without both variables, the app stays in FAQ mode. AI errors fall back to the supported-topic message.

When enabled, unmatched questions and the previous topic name are sent to OpenAI. The selected address token is not included, but an address or other information typed into a question would be part of that question. The UI explains this in its privacy dialog. This mode is optional and was not tested with a real key during the initial build.

## Project files

- `server.py` — local web server, address and boundary lookups, signed location context, topic routing, optional AI recognition.
- `closures.py` — fresh closure-permit queries, date filters, pagination, street-name joins, and safe permit links.
- `faqs.json` — editable answers, official source URLs, suggested questions.
- `static/index.html`, `static/styles.css`, `static/app.js` — interface.
- `tests/test_app.py` — address validation, boundary failures, response routing, and HTTP behavior.

Run the checks with:

```sh
python3 -m unittest discover -s tests -v
```

## Official data and documentation

- [Census Geocoder API](https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html)
- [Philadelphia collection boundary layer](https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/Rubbish_Recyc_Coll_Bnd/FeatureServer/0)
- [Philadelphia police district layer](https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/police_districts/FeatureServer/0)
- [Official collection lookup](https://www.phila.gov/services/trash-recycling-city-upkeep/find-your-trash-and-recycling-collection-day/)
- [Official Philly311](https://www.phila.gov/departments/philly311/)
- [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

## Next development steps

Expand the verified FAQ collection, add more question phrasings, validate addresses against a City-approved locator if external AIS access is granted, and review fresher district data before treating results as authoritative. Before public deployment, replace the development server, add request throttling and spend controls if AI is enabled, serve over HTTPS, and review third-party data handling. The current launcher is for local use.

## Referrals outside 311

Polling-place questions route to Philadelphia Atlas voting and Pennsylvania’s official polling-place finder. Other election questions route to the Philadelphia City Commissioners. The chatbot gives a labeled referral and a prominent link; it does not determine voting assignments or send the selected address to election websites.

To add another verified referral, add a topic to `faqs.json` with a `referral` object containing `agency`, `label`, and an official HTTPS `url`, then add its wording to `classify()` in `server.py`. Add a routing test, particularly if its words overlap existing topics. Unsupported topics still receive an honest fallback and the City service directory.

## Nearby closure-permit updates

Add and confirm an address, then ask **“Are there road closures near me today?”** or use **Nearby road closures** in the sidebar. Results query Philadelphia’s public StreetSmartPHL closure layer within a quarter mile (402.336 meters) of the estimated address location. No new API key is needed.

- The search defaults to today in Philadelphia time. “Tomorrow,” “this week” (today through the next six days), and explicit `YYYY-MM-DD` dates are recognized. Other date wording defaults to today; the exact search dates are displayed. Use the From/Through controls to choose another period of up to 31 days.
- Each question and **Refresh updates** submission requests the published feed again. There is no automatic polling, background monitoring, or saved notification subscription.
- Road closures include full and partial street closure permits. Sidewalk-only permits are excluded unless you select **Include sidewalk closures** or specifically ask about sidewalk closures.
- Permit segments are grouped by permit number, closure type, and schedule. Street names and address ranges come from the City’s street centerline layer. These ranges describe the mapped segment; they are not verified construction boundaries. Approximate straight-line distance orders results; this is not walking or driving distance.
- Results show permit purpose, date/time range, published status, and an official permit link when supplied by the City. Dates and times display in America/New_York, including daylight saving changes.
- **Checked** is this app’s retrieval time. **Source last edited** is the layer’s published data edit time. A successful query does not mean the source changed recently. Source data older than 24 hours receives a notice. Missing metadata is shown as unavailable, not as a fresh source timestamp.
- Missing or inconsistent permit dates appear separately and are not counted as matching dated permits. An unavailable feed is never described as zero closures. No matching permits never means a road is confirmed open.
- Queries paginate up to 1,000 source records and display up to 20 grouped dated permits and five records with unverified dates. Partial searches are labeled. A street-name service failure leaves permit results available with segment identifiers.
- Changing or removing the selected address prevents an old result card from sending its previous location on refresh. Ask the question again after selecting a new address. If the server restarts or the signed location expires, look up and confirm the address again.

Permit data is evidence of authorized work, **not live confirmation that the road is physically blocked**. It can omit emergency incidents and event restrictions, and does not calculate safe routes or detours. Follow posted signs and use official current notices. The app sends selected coordinates to the City’s ArcGIS closure service only when the user asks or refreshes.

Official connections:

- [StreetSmartPHL closure permits](https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/StreetSmartPHL/FeatureServer/1)
- [City street centerlines](https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/Street_Centerline/FeatureServer/0)
- [StreetSmartPHL map](https://streetsmartphl.phila.gov/)
- [City street closures and event guidance](https://www.phila.gov/services/streets-sidewalks-alleys/street-closures/)

A live connection check on November 24, 2026 near the public City Hall address returned dated permits with street names and official permit links. Automated checks cover date overlap, daylight saving changes, pagination, duplicate segments, missing data, unavailable services, refreshed results, and routing.

## Resident service toolkit

Use the toolbar above the conversation to open the toolkit. The same reporting and human-help options also appear beneath relevant chat answers.

### Guided reporting and reviewable summaries

**Prepare a report** is a three-step flow: describe the problem; confirm or change a suggested category and add a location/details/photos; review a draft. Supported categories are potholes/street damage, streetlight outages, graffiti, illegal dumping that already happened, possibly abandoned vehicles, missed collection, and other non-emergency issues.

The category is suggested from the written description using prepared matching rules. The user confirms it before creating the summary. The draft can be copied or downloaded as text and edited by going back. The final link opens official 311 reporting. **Nothing is submitted to the City, no case number is created, and no turnaround time is promised.** Location text is supplied by the resident; a selected address can prefill it but does not verify the issue itself.

Report text is sent to the local server only to produce the summary. It is not written to application logs or a database. Closing the toolkit keeps the draft in this tab; New chat clears the draft and selected photos. The selected service-area address is kept until removed, refreshed, or the tab closes.

### Photo attachments and optional AI suggestions

Residents can select up to three JPEG, PNG, or WebP images, each up to 4 MB. Local previews use browser object URLs. Text summaries record only the number of selected photos; users must attach the photos separately in the official form.

Without an API key, **no photo-content analysis happens**. The interface states that categories come from the description or the resident’s selection. Optional photo category recognition uses the existing OpenAI connection only when both environment variables are configured. The configured model must also support image input and structured Chat Completions outputs.

To use that optional feature, the resident must select a consent checkbox and click **Analyze first photo with AI**. Only then is the first image sent through the local server to OpenAI. It is not sent to the City. AI results are suggestions that the resident must confirm, not diagnoses or official service classifications. If the model or service fails, the resident can still choose a category manually. No real paid image request was made during development; this integration was verified with a mocked service response and consent/format checks.

### English and Spanish

The **Language / Idioma** selector enables English or Spanish for core interface labels, toolkit flows, and prepared FAQ responses. Spanish questions are recognized for the supported service topics. Existing answers and user-entered draft text keep their original language; new answers use the current selection. Some source data, validation messages, official agency names, and linked documents remain in English. These are prototype translations, not certified translations. Human help links to official interpreter assistance for other languages.

### Clearly fictional tracking

**Tracking demo** accepts only `DEMO-1001`, `DEMO-1002`, and `DEMO-1003`. It shows sample stages with prominent fictional-case labeling. Other numbers are rejected and directed to the official tracker. The app never queries a real case or presents a fictional case as a real report. No sample timeline implies an actual service deadline.

### Referrals and human assistance

**Other agencies** includes verified official links for polling places, SEPTA, parking tickets, water bills, and language access. The chat also routes supported questions directly to these agencies. Links do not contain the selected address or transcript.

**Human help** provides official Philly311 contact links, a telephone link, and interpreter guidance. It does not connect to a live chat agent or dispatch services.

### Feedback

Each answer has a **Was this answer helpful?** section with rating and optional comment. Feedback is held only in this tab’s memory; it is not sent to the City or developer. **Your feedback** in the toolkit lets the resident review or download a JSON copy to share themselves. New chat clears it. Do not include personal information in feedback.

### New implementation files

- `assistant_features.py`: report validation/suggestions/summaries, resource directory, fictional tracking, and consent-gated optional photo recognition.
- `localization.py`: prepared Spanish FAQ translations and dynamic response text.
- `static/features.js`: toolkit, local photo previews, copying/downloads, language selection, and session feedback.
- `tests/test_features.py`: draft and demo boundaries, referrals, Spanish routing, and photo consent/validation.

The expanded build passed 51 automated checks. Browser verification covered category suggestion, local photo attachment, draft generation and copying, fictional tracking, a Spanish question and response, feedback entry/review, referrals, and human-help screens.

## Conversation rules (November 27, 2026)

The chatbot now uses local English/Spanish conversation rules before optional AI topic recognition. Profanity by itself does not block access to service information. Common insults directed at the bot receive a short redirect when no service question is present. Recognized requests to generate hateful or explicit sexual material or harmful instructions receive a brief boundary. Recognized first-person threats or immediate attacks receive serious guidance, with an explicit statement that this chatbot cannot dispatch help. Quoted evidence and reporting context are handled separately so a resident can ask about offensive graffiti or harassment.

This is a small, transparent prototype phrase matcher, not comprehensive content moderation. It can miss unfamiliar wording and misinterpret context. Additional representative user testing and a reviewed moderation system would be needed before public deployment. It does not notify police, create incident reports, or ban residents.

Browser chat requests carry a random visit identifier kept only in the tab. Four substantially identical messages in 30 seconds, or more than eight messages in 15 seconds, start a 15-second pause. During that pause the bot still provides recognized immediate-danger/emergency guidance and official contact links. The server stores only timestamps and message hashes for these soft limits, never the original message text. Inactive rate-limit records are removed after five minutes and the store is bounded to 256 visits. New chat keeps the same visit identifier; a page refresh or direct API client can bypass these prototype limits. This is not a production abuse-control system.

Conversation-rule tests cover frustrated complaints, bot insults, abusive requests, direct threats, quoted graffiti, English and Spanish responses, repeated messages, recovery, emergency access, and bounded in-memory rate records. The complete suite now passes 62 checks.

## Trust and privacy additions (November 27, 2026)

When a question needs an address, confirming an address now automatically continues that question and displays the location-specific answer in chat. Residents do not need to repeat the question. The latest pending question is held in tab memory; asking a different question, New chat, or Clear this visit removes it. Failed address confirmation keeps it available for another attempt. This covers all supported address-dependent topics: collection days, sanitation districts, police districts, and nearby closure permits. The recognized topic, original wording, and options such as closure dates and sidewalk filters are preserved. Clicking an older answer’s Add an address button selects that question to continue. The mechanism also supports future topics marked as needing an address. Official referrals, such as polling-place links, continue to direct residents to the responsible website and do not claim an address-based assignment. Regression coverage: `tests/client_address_flow.cjs` exercises 16 continuation scenarios, including Spanish, with mocked APIs against the actual browser handlers; run it with Node.js.

- **That’s not what I meant:** beneath each answer, choose a supported topic or clarify the question. Topic overrides still pass through conversation rules and cannot suppress recognized emergencies.
- **Answer labels:** prepared FAQ, current data query, location snapshot, official referral, or conversation guidance. Tracking screens remain explicitly fictional. FAQ review dates and older boundary-data notices are displayed; a link check does not refresh those review dates.
- **Source checks:** Service status shows aggregate request/error counts, optional AI attempts, and official-link reachability. All 21 registered links were reachable in the November 27 check. Run `python3 audit_sources.py` to refresh `source_health.json`; this is a manual check, not a scheduled job or factual review. Checks older than seven days are flagged. Known broken links are flagged on relevant answers.
- **Local photo privacy:** after attaching a photo, choose Crop / cover details. Drag a rectangle or enter keyboard-accessible pixel coordinates, crop or cover the area in solid black, undo, review, then apply. Processing stays in the browser. Edited images and optional AI copies are re-encoded without copying original metadata, with a maximum dimension of 1600 pixels. Review for remaining identifying details; this is not automatic face detection. There is no paid image request without explicit consent and configuration.
- **Clear this visit:** removes the selected address, conversation, drafts, selected photos, and feedback; revokes preview URLs and cancels pending browser requests. Generation checks prevent delayed results restoring cleared content. Already transmitted requests cannot be recalled, and clipboard/download copies remain outside the app. New chat still keeps the selected address.
- **Context-aware emergency rules:** procedural or hypothetical questions and municipal phrases such as “fire hydrant” are handled separately from recognized active danger. This remains a limited phrase matcher requiring representative user testing.
- **Connection and AI controls:** outbound data requests allow only approved HTTPS hosts, rejecting cross-host redirects. Optional AI output is restricted to supported categories/topics, limited to 160 completion tokens, and requested with `store: false`. `OPENAI_DAILY_CALL_LIMIT` defaults to 20 attempted AI calls per New York calendar day per server process; set it to 0 to disable paid calls. `APP_REQUESTS_PER_MINUTE` defaults to 120 aggregate POST requests per minute, with recognized emergency-chat requests exempted. Failed AI attempts also count. Counters contain no transcripts, addresses, IP addresses, or visitor identifiers and reset on restart. A call allowance is not a provider dollar spending cap.

The final build passes **75 automated checks** and JavaScript syntax checks. New safeguards cover corrections, emergency context, quota/reset behavior, aggregate-only counters, approved connections, and invalid AI outputs. Native browser control was unavailable for this change, so the new visual controls still need an interactive browser review. Earlier toolkit workflows were browser-verified in the previous build. This local development server still requires production hosting, access controls, persistent operational limits, reviewed translations, accessibility/user testing, and provider billing controls before any public pilot.

## City top-five FAQ coverage (November 27, 2026)

The home screen now features all five topics from [the City’s September 10 article](https://www.phila.gov/2026-09-10-top-5-questions-people-ask-philly311/): L&I district offices, collection days, Rental Licenses, Permit and License Center appointments, and police districts. Answers summarize the City guidance and link to the article and relevant official service page. The three licensing topics work without an address or AI key; collection and police lookups retain automatic continuation after address confirmation. The bot links to the L&I office directory rather than inventing an office assignment, and directs appointment booking through the City page’s QLESS link or 311. It does not process licenses, payments, or bookings.

Prepared English and Spanish answers are included, with per-topic review dates for these five topics. Other FAQ review dates remain unchanged. The PPD district-map URL comes directly from the article; it may block automated checks, which are marked unverified rather than broken. Tests cover exact article questions, common variants, followups, Spanish parity, source attribution, key guidance, and emergency priority. The full Python suite passes 82 checks.

## Natural-language graffiti matching (December 1, 2026)

Chat and report preparation now share a matcher for phrases such as “someone spray painted my house,” spray-painted garages or doors, buildings that were tagged, spray-paint cleanup requests, and common graffiti misspellings. It distinguishes ordinary DIY painting and social-media tagging. English descriptions still receive the selected English or Spanish prepared response. Emergency and conversation safeguards run before chat topic matching. Regression coverage in `tests/test_graffiti_matching.py` brings the Python suite to 86 checks; the exact resident phrase was also verified through the running local API.

## Broader phrasing recognition (December 1, 2026)

`intent_matching.py` supplies local, context-sensitive phrase rules used by chat and the guided report category suggestion. Residents can describe holes or crumbling asphalt in a road, lights on poles that are out, skipped bins, vehicles sitting for weeks, dumped debris or furniture, and other supported topics without using their formal category names. It also recognizes more everyday wording for collection days, bulky items, closure permits, service districts, request followups, human help, agency referrals, and licensing. Common spelling variants and English/Spanish phrases are included. New facts are never generated by this matcher; the existing prepared guidance, official sources, and address-lookup boundaries still apply. No new API key or dependency is required.

Specific billing/election/transit referrals and existing-case followups take priority over incidental words such as “status” or the original report category. Household lights, social tags, and unrelated missed events are not City report suggestions. A resident who forgot to set out their bins receives collection information rather than a missed-City-pickup classification. Short followups such as “How can I get that fixed?” retain the previous supported topic; a newly described service takes priority. This remains a bounded phrase matcher, not comprehensive language understanding: unfamiliar or ambiguous wording can still need clarification, topic correction, or human help.

Closure date interpretation now includes tomorrow/mañana, weekend ranges, and next week; explicit date filters retain priority. “This week” retains the existing rolling seven-day window, which is shown in the date controls. It does not verify physical road conditions.

The full suite passes 93 checks, including 90 resident wording examples across 23 non-graffiti topics in `tests/test_phrase_variations.py`, existing graffiti examples, negative cases, context precedence, safety boundaries, and date windows. Ten representative phrases were checked through the running local HTTP API.

## Full-window chat option (December 1, 2026)

Use the expand icon beside Minimize in the chat header to fill the browser viewport. Click it again or press Escape to return to the compact widget. Conversation, confirmed address, pending question, and unsent text remain in place. Minimizing an expanded chat returns it to compact mode for the next opening. The control has English/Spanish accessible labels and an announced pressed state; the preview background becomes inert while expanded. The expanded view stays inside the browser page and does not require browser full-screen permissions.

Validation: all 22 client scenarios and browser script syntax checks passed, including expansion/restoration, retained draft and pending question, Escape/minimize behavior, and Spanish labels. Chrome visually verified expansion and Escape restoration.

## Type an address in the conversation (December 1, 2026)

Residents can enter a street address directly into the message box, either before asking a question or in response to an address prompt. Examples: `1400 John F Kennedy Blvd`, `My address is 1400 John F Kennedy Blvd`, `I live at 1400 John F Kennedy Blvd`, and `Mi dirección es 1400 John F Kennedy Blvd`. A recognized address is sent to the existing Census address endpoint instead of chat topic matching; it is not sent to optional AI topic recognition. This supports standalone address replies, not extracting an address from an arbitrary combined question. The existing Your location form and Add an address button remain available.

Candidate addresses appear as buttons inside the conversation. No candidate is selected automatically. After the resident confirms one, the existing City map lookup runs and resumes the pending question for any supported address-dependent topic. An address-only first message selects a location without inventing a question. New candidate searches supersede old match buttons, failed lookups preserve the pending question for retry, and Clear this visit prevents delayed requests restoring removed content. Addresses in chat remain visible until the conversation is cleared; nothing is saved to application storage. Census/City providers may retain their own logs, as described in privacy information.

Validation: 93 Python checks, 31 client scenarios, and browser script syntax checks passed. New client scenarios cover typed/prefixed/Spanish addresses, excluding phone/case numbers and incident descriptions, all four automatic location continuations, address-first input, failures/retry, superseded matches, and clearing during lookup.

Chrome verification also confirmed the complete flow using the public City Hall example address: ask about collection, type the address in chat, confirm the inline match, and receive the collection answer automatically.

## Service overview questions (December 7, 2026)

Questions such as “What services can 311 help with?”, “What does 311 do?”, “What can you help with?”, and “What can I report to 311?” now return a short prepared overview with official Philly311 contact information. The answer lists non-emergency assistance, City-service requests and department referrals, phone numbers and hours, website/app options, interpreter help, and the emergency/prototype boundary. English and Spanish answers link to the official Philly311 page; content was checked on December 7. Specific service questions continue to use their own topics, and the overview does not require an address or API key. Validation: 97 Python checks passed, including 28 overview wording variations; the exact resident question was verified through the running HTTP API.

## Suggestions stay focused on 311 (December 7, 2026)

Polling-place, election, SEPTA, parking-ticket, and water-billing topics remain available as official website referrals when the resident asks, but are marked `suggest_in_chat: false` in the FAQ catalog. They are excluded from suggested chat questions, including the English/Spanish greeting and unknown-question fallback. The server applies the suggestion policy after localization to prevent future prepared suggestions from introducing those referral topics. The explicit Other agencies directory and user-selected topic corrections remain available. Validation: 101 Python checks passed; running HTTP checks confirmed 311 suggestions and a working on-request polling referral.

## Fallen trees and routine tree service (December 7, 2026)

The exact description “tree fell down and is blocking my street” and related tree/branch obstruction reports now receive the City’s 911 guidance instead of a closure-permit lookup. Tree contact with electrical wires receives the PECO emergency number, with 911 guidance for blocked access or an impacted home/car. These responses do not require an address or optional AI, cannot be overridden by a selected routine topic, remain available during message/request cooldowns, and are not offered as suggested chats. The report-preparation tool flags active tree hazards rather than generating an ordinary draft; wire-contact descriptions show PECO guidance. English and Spanish prepared answers link to the official downed-tree and street-tree FAQ pages, reviewed December 7.

`trees.py` distinguishes active obstructions, wire contact, and routine tree questions, with negation checks. Routine street-tree questions direct to 311/Parks & Recreation; yard-tree maintenance is identified as the property owner’s responsibility. This is still limited phrase matching, not a hazard assessment or dispatch service. The source pages are https://www.phila.gov/services/trees-parks-the-environment/tree-related-services/storms-and-downed-trees/ and https://www.phila.gov/departments/philadelphia-parks-recreation/street-tree-frequently-asked-questions/.

Validation: 108 Python checks and browser script syntax checks passed. Live local HTTP checks verified the exact resident sentence, electrical-wire contact, and routine pruning questions. Tests cover variations, Spanish, negations, unrelated branch meanings, emergency priority over permit searches/corrections/cooldowns, and blocking ordinary drafts for tree hazards.

Latest interface verification (December 7, 2026): 39 client scenarios pass, including reselecting an earlier clarification after another answer, preserving original context/options, automatic address continuation, and rejecting stale choices after chat resets.
