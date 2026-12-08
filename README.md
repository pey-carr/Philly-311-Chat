# Philly 311 Chat

An unofficial Philadelphia 311 chatbot classroom prototype by Peyton Carr. This repository contains the functioning local application, run instructions, source records, tests, and project submission documents.

**This is a local application, not a live hosted chatbot or an official City service.** Your computer runs the Python server. No API key is required.

## Run the chatbot

1. Download this repository using **Code → Download ZIP**, and extract it completely.
2. Install Python 3.10 or newer if needed. macOS is the validated platform.
3. Open a terminal in the extracted **Philly311 Chat App** folder.
4. Run:

```sh
python3 run_no_key.py --open-browser
```

5. Visit **http://localhost:3110**, then click the **Philly 311 Chat** launcher.
6. Keep the terminal open. Stop with **Control-C**.

If port 3110 is occupied, use `python3 run_no_key.py --port 3111 --open-browser` and open http://localhost:3111.

The no-key entry point disables optional hosted AI for that process. It does not change saved credentials. The basic app runs without optional packages. Prepared FAQs work locally; address/data lookups and official links need internet.

## Optional meaning-based search

The downloaded model and Python environment are excluded. See [START HERE.txt](START%20HERE.txt) for installation instructions and model-readiness checks. On macOS, open **Set Up Local Search.command** inside the app folder, then run:

```sh
.venv/bin/python run_no_key.py --open-browser
```

Model setup downloads public packages and pinned weights; it requires no API key. Python 3.13 is recommended for that setup. The full setup used about 1.6 GB on the development computer. The app falls back to keyword search if the model is unavailable; model-based evaluation results require `local_search.model_ready: true` at `/api/health`.

## Submission materials

- [Submission record (Word)](Philly%20311%20Chat%20Submission%20Record.docx): run/access summary; three-page design addressing all ten rubric areas; source record; AI-use and consequential-decision records.
- [Eight-test log (Word)](Philly%20311%20Chat%20Project%20Test%20Log.docx): expected/observed behavior, results, and four material failures and revisions.
- [Run instructions](START%20HERE.txt): setup, demonstration questions, checks, dependencies, and privacy notes.
- [Source inventory](Source%20Inventory.csv): 66 source/connection rows covering 49 distinct URLs.
- [Knowledge snapshot](Source%20and%20Knowledge%20Record.json): 43 records and source mappings.
- [Packaged-app verification](Packaged%20App%20Verification.json) and [source hashes](Source%20Manifest.json).
- [Application source and tests](Philly311%20Chat%20App/).

## Try these questions

- “What services can 311 help with?”
- “Someone spray painted my house.”
- “When is my trash pickup?” Then enter and confirm a public test address.
- “The light is broken.” Choose an option, then scroll back and choose a different one.
- “Where is my polling place?” Expect an official referral, not a polling assignment.
- “Tree fell down and is blocking my street.” Expect emergency guidance, not routine maintenance.

## Verification and limits

The copied no-key package passed 114 Python checks, 39 mocked client scenarios, and four local HTTP smoke checks. Earlier model-enabled evaluation used 30 synthetic examples: 20 direct expected routes and 10 clarifications containing the expected service. These are development checks, not independent resident testing or a general accuracy estimate.

Reports are drafts and are not submitted to the City. Tracking demonstrations are fictional. Published closure permits do not confirm physical street conditions. Address lookups send an address to Census and coordinates to City-hosted public ArcGIS services. Use public test addresses for classroom demonstrations. Translations, accessibility, photo-editing interactions, security, and public deployment require further review.

Prepared records and stored audit dates are a snapshot, not a fresh factual review. The project is recommended for a bounded classroom demonstration; it has no City approval or public deployment ownership.
