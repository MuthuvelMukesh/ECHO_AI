# Echo AI

[![Studio checks](https://github.com/MuthuvelMukesh/ECHO_AI/actions/workflows/ci.yml/badge.svg)](https://github.com/MuthuvelMukesh/ECHO_AI/actions/workflows/ci.yml) - [MIT license](echo_6/LICENSE) - [Roadmap](ROADMAP.md)

Echo AI is a self-hosted campaign editor for creators and educators. Paste one source, choose from [28 publishing formats](echo_6/backend/formats.json), and use Gemini to draft content for each channel. The app runs locally with Flask, SQLite and vanilla JavaScript.

## From lesson to campaign

1. Create a campaign and paste your source text. Describe the audience, goal, tone and writing style.
2. Select formats such as a LinkedIn feed post, Instagram caption and YouTube outline. Each draft saves separately, so you can retry a failed format without regenerating the others.
3. Edit a draft, highlight a passage to rewrite it, or restore a previous version. Review flagged numbers and quotations against the source. These checks compare text literally and cannot verify factual accuracy.
4. Approve drafts to lock them. Export the approved set as Markdown for manual publishing. Reopen unfinished work from Recent campaigns.

## Run locally

Install Git and Python 3.10 or newer. Gemini credentials are only required for generation.

```sh
git clone https://github.com/MuthuvelMukesh/ECHO_AI.git
cd ECHO_AI
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r echo_6/requirements.txt
Set-Location echo_6/backend
if (!(Test-Path .env)) { Copy-Item ../.env.example .env }
../../.venv/Scripts/python.exe -c "import secrets;print(secrets.token_urlsafe(48))"
```

### macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r echo_6/requirements.txt
cd echo_6/backend
test -f .env || cp ../.env.example .env
../../.venv/bin/python -c "import secrets;print(secrets.token_urlsafe(48))"
```

### Configure and start

Edit **echo_6/backend/.env** using the [example](echo_6/.env.example). Keep this file private.

| Variable | Purpose | Default |
| --- | --- | --- |
| JWT_SECRET | Paste the random value printed during setup. Keep it stable between restarts. | Required |
| GEMINI_API_KEY | Your Gemini API key | Blank |
| GEMINI_MODEL | Available text generation model ID without the models/ prefix | Blank |
| ACCOUNT_LIMIT | Daily calls per account | 50 |
| PROVIDER_LIMIT | Daily calls shared by all accounts | 50 |
| ECHO_DB | SQLite database path | users.db |

From **echo_6/backend**, run the command for your system. Restart after changing the environment file.

- Windows PowerShell - `../../.venv/Scripts/python.exe app.py`
- macOS or Linux - `../../.venv/bin/python app.py`


Visit http://127.0.0.1:5000 and create an account. Keep the working directory consistent. The default users.db is relative to the launch directory as in the original app. To reuse an existing database elsewhere, set ECHO_DB to its absolute path. Back up existing databases first. Startup adds tables without replacing existing accounts.

## Usage and privacy

Each attempted generation, including retries and timeouts, consumes one call. Both per-account and shared limits default to 50 calls per UTC day. Every selected format counts separately. A request rejected before provider dispatch costs no call. Campaigns, including source text and up to five prior edits per draft, are stored in SQLite. Deleting a campaign removes its saved revisions. Generation sends the source, brief, style guidance and selected passage to Gemini. The local server binds to loopback. This is a development setup.

## Verification

Run these commands from the repository root with the virtual environment activated. Use `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux.

```sh
python echo_6/tests/test_app.py
```

For the browser test, install Node.js and Google Chrome. In the first terminal, run the following commands.

```sh
npm install --no-save playwright-core
python echo_6/tests/server.py
```

In a second terminal, run `node echo_6/tests/smoke.cjs`. Stop the test server with Ctrl+C afterward. Both suites use temporary databases and simulated generation. They do not consume Gemini quota or validate live credentials.

## Repository guide

| Path | Contents |
| --- | --- |
| [Backend](echo_6/backend) | Flask routes, account access, campaign storage, quotas and Gemini adapter |
| [Frontend](echo_6/frontend) | Campaign editor, review controls and Markdown export |
| [Tests](echo_6/tests) | API checks and Chrome workflow |
| [CI](.github/workflows/ci.yml) | Automated checks for pushes and pull requests |

Released under the [MIT license](echo_6/LICENSE).
