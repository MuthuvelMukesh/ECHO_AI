# Echo AI product and engineering roadmap

The campaign editor, persistent quotas, retry controls, source comparisons and automated tests are implemented. The assessment below describes the original code. Live model evaluation and creator interviews remain open. See the [README](README.md) for current behavior.

## The first customer and the job

Start with independent educators who publish a weekly lesson or tutorial. Treat this audience as a hypothesis. Interview five creators about their last published lesson, watch them adapt one real source, and record time spent, edits and which channels they actually use. If few repeat this task, reconsider the audience before building profiles or integrations.

**Product promise** — Turn one lesson into a reviewable campaign in under ten minutes, with the original evidence available for every important claim.

For example, paste a tutorial on reducing spreadsheet errors. Choose beginners as the audience and newsletter signups as the goal. Echo proposes a LinkedIn walkthrough, an Instagram carousel outline and a short YouTube script. The creator checks the example against the original, revises just the video hook, approves two pieces, exports them and returns tomorrow to finish the third.

## Repository assessment before implementation

| Observation | Consequence |
| --- | --- |
| echo_6/backend/app.py combines Flask routes, authentication, SQLite, quota logic, prompts and Gemini calls. Only users have a database table. | Returning users have no server-side campaign history. |
| /repurpose hardcodes gemini-1.5-flash, calls platforms sequentially and puts errors into content fields under HTTP 200. | Provider availability needs a live check. Failed items can look copyable. |
| echo_6/frontend/index.html stores a single browser draft, clears it on HTTP success and animates progress after results arrive. | Partial failures can erase the source draft. Progress does not reflect completed work. |
| The daily counter is in process memory, keyed by date. Admission happens once before the platform loop and counting happens inside it. | Users share a resettable allowance. A multi-output request can exceed the remaining budget. |
| The root README assumes a different directory layout. The tracked workflow sits under echo_6/.github and there are no tracked tests. | Setup and automated verification need a reproducible baseline. |

The existing platform prompts, login flow, draft saving and copy controls are useful starting points. Keep Flask, SQLite and vanilla JavaScript through the pilot. Separate modules as features change.

## Build order

Estimated effort for one developer, assuming text input and manual publishing. Re-estimate after the first live generation test.

### 1. Make one generation dependable (3–5 days)

- Correct setup paths and environment loading instructions. Move CI to the repository root with echo_6 as the working directory. Run backend tests with a fake provider and a browser smoke test.
- Extract a provider adapter with configurable model, timeout and explicit error handling. Verify a configured model with a small non-sensitive sample before release.
- Return a status, output and error separately for each requested item. Preserve source and successful results on failure. Offer retry for failed items only. Show a waiting state until actual results arrive.
- Render generated strings as text, remove raw payload and response logs, disable default debug mode and validate input lengths and allowed formats on the server.
- Reserve quota atomically per provider call in SQLite. Distinguish account allowance from the shared provider budget. Document when a reservation is released.

**Done when** a three-item run with one simulated timeout retains two usable outputs and the source. Retry makes one call. Two simultaneous requests for the last slot admit only one. Reloading or restarting the server does not reset usage.

### 2. Make campaigns worth returning to (1–2 weeks)

- Add migrations for campaigns (owner, source, audience, goal, timestamps), assets (campaign, format, review state) and revisions (asset, text, version, creation time). Enforce ownership on every read and write. Include deletion.
- Build a recent campaigns view and an editor with source beside output, autosave status, editable cards, restore version, approve and export approved items as Markdown.
- Split frontend code into API, editor and rendering modules. Keep existing formats available, with three recommended formats in the primary workflow.

**Done when** a user can resume after signing out, restore a prior edit and export only approved items. Another account cannot open or edit the campaign even with its ID.

### 3. Improve editorial quality (1–2 weeks)

- Extract a short brief of key points with exact source excerpts. Let the creator correct it before generation. Check excerpts against the source and flag unsupported numbers or quotes for human review.
- Collect optional writing examples, preferred wording and phrases to avoid. Apply these alongside the campaign goal. Give each format its own output structure and length checks.
- Regenerate a selected section while preserving approved text. Store prompt version and model with revisions.
- Compare against today's prompts on 20 permission-cleared examples. Blindly rate factual accuracy, voice, channel fit and editing time. Include sparse inputs and instructions embedded in source text.

**Done when** reviewers prefer the new outputs on at least 14 of 20 examples, with no increase in unsupported claims and no changes to locked sections.

### 4. Pilot and decide what to scale (2 weeks of observation)

Track campaign started, item completed or failed, edited, approved, exported and reopened. Record durations, provider calls and estimated cost without logging source text. Ask creators which exports they published. Export alone cannot establish publication.

| Proposed pilot target | If missed |
| --- | --- |
| At least 4 of 5 creators export two approved pieces within ten minutes | Observe where they pause and simplify that step. |
| At least 3 of 5 return with another lesson the following week | Interview non-returners before adding channels. |
| At least 95% of requested items succeed over 100 attempts | Group failures by provider, format and timeout before adding capacity. |

Use these as directional targets for a small pilot. Compare time to each creator's manual baseline. If generation latency dominates, add durable background jobs with per-item progress and cancellation. If transfer to publishing tools dominates, integrate the most requested destination with explicit approval. Defer autonomous posting, billing and multi-user workspaces until there is repeat use and a demonstrated need.

## Original first pull request proposal

Reproduce the mixed-success case with a fake provider, change the response contract and result cards together, and verify retry, draft retention and literal rendering of HTML-like output. This gives the next feature a reliable foundation and can ship independently.
