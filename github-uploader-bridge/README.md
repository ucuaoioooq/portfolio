# ChatGPT → GitHub File Uploader MCP

This branch contains a small, private MCP server that accepts original ChatGPT file attachments through OpenAI's `openai/fileParams` tool metadata and uploads the bytes to one fixed GitHub repository.

It does **not** ask ChatGPT to turn a PDF into base64 or confuse a local path with file contents.

## What it does

- Receives a real ChatGPT file attachment (`download_url`, `file_id`) through `openai/fileParams`.
- Downloads the original bytes on the server.
- Uploads the file to `ucuaoioooq/portfolio` through GitHub's Contents API.
- Creates a new file or replaces the existing file at the requested repository path.
- Commits the change to the configured branch.
- Restricts file hosts, file extensions, upload size, repository, and destination paths.

## Required secrets

Set these in the hosting provider's environment settings:

- `GITHUB_TOKEN`: a GitHub fine-grained personal access token restricted to the `ucuaoioooq/portfolio` repository, with **Contents: Read and write** permission. Do not paste it into ChatGPT or commit it to this repository.
- `MCP_BEARER_TOKEN`: a random secret of at least 24 characters. The Render Blueprint generates one automatically.

Other settings are already in `render.yaml`.

## Deploy on Render

1. Sign in to Render and choose **New → Blueprint**.
2. Connect the GitHub repository `ucuaoioooq/portfolio`.
3. Choose branch `mcp-github-uploader`.
4. Render detects the root `render.yaml`. Review and deploy the service.
5. When prompted, provide `GITHUB_TOKEN`. Keep it private.
6. After deployment, copy the service's HTTPS hostname and the generated `MCP_BEARER_TOKEN` from its Environment settings. The MCP endpoint is `https://YOUR-SERVICE.onrender.com/mcp`.

## Connect in ChatGPT

If your ChatGPT account/workspace permits custom MCP servers:

1. Open **Settings → Plugins** (or the custom MCP/app management page available in your account).
2. Choose **Add custom MCP server**.
3. Name it `GitHub File Uploader`.
4. Set the endpoint to `https://YOUR-SERVICE.onrender.com/mcp`.
5. Choose Bearer authentication and enter `MCP_BEARER_TOKEN`.
6. Create the connection and scan the tool list.

The tool `upload_file_to_github` should appear. When asked to upload an attached PDF, ChatGPT passes the original file via `openai/fileParams`; the server handles the binary transfer.

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GITHUB_REPO=ucuaoioooq/portfolio
export GITHUB_BRANCH=main
export GITHUB_TOKEN=YOUR_FINE_GRAINED_TOKEN
export MCP_BEARER_TOKEN=YOUR_RANDOM_SECRET_AT_LEAST_24_CHARS
python server.py
```

The endpoint is `http://localhost:3000/mcp`; health check is `http://localhost:3000/health`.

## Safety notes

- The repository is fixed by `GITHUB_REPO`; the tool cannot select an arbitrary repository.
- The GitHub token is stored only in the hosting provider's secret environment.
- The MCP endpoint requires Bearer authentication.
- Only approved ChatGPT/OpenAI file hosts and a configurable extension allowlist are accepted.
- Maximum file size defaults to 25 MB.
- Overwrites are committed as normal GitHub Contents API commits.

This is a deployment-ready source project, not a live hosted endpoint. A hosting account must deploy it and supply the two secrets before ChatGPT can connect.
