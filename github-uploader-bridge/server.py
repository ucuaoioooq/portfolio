import asyncio
import hmac
import ipaddress
import os
import re
import socket
from contextlib import asynccontextmanager
from pathlib import PurePosixPath
from urllib.parse import quote, urlparse

import httpx
import uvicorn
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

SERVER_NAME = "chatgpt-github-file-uploader"
VERSION = "1.0.0"
MAX_FILE_BYTES = int(os.getenv("MAX_FILE_MB", "25")) * 1024 * 1024
ALLOWED_EXTENSIONS = {
    item.strip().lower()
    for item in os.getenv(
        "ALLOWED_EXTENSIONS",
        ".pdf,.png,.jpg,.jpeg,.webp,.svg,.zip,.glb,.gltf,.mp3,.wav,.mp4"
    ).split(",")
    if item.strip()
}
ALLOWED_HOST_SUFFIXES = tuple(
    item.strip().lower().lstrip(".")
    for item in os.getenv(
        "ALLOWED_FILE_HOST_SUFFIXES",
        "oaiusercontent.com,openai.com,chatgpt.com"
    ).split(",")
    if item.strip()
)

server = Server(SERVER_NAME, version=VERSION)


def validate_download_url(raw_url: str) -> str:
    parsed = urlparse(raw_url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("ChatGPT file download URL must use HTTPS.")
    host = parsed.hostname.lower().rstrip(".")
    if not any(host == suffix or host.endswith("." + suffix) for suffix in ALLOWED_HOST_SUFFIXES):
        raise ValueError("The file URL host is not an approved ChatGPT/OpenAI file host.")
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if not ip.is_global:
                raise ValueError("The file URL resolves to a non-public address.")
    except socket.gaierror as exc:
        raise ValueError("Could not resolve the ChatGPT file host.") from exc
    return raw_url


def validate_repo_and_path(path_value: str, original_name: str) -> tuple[str, str]:
    repo = os.getenv("GITHUB_REPO", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise RuntimeError("Set GITHUB_REPO to an owner/repository value.")
    path = (path_value or original_name or "upload.bin").strip().replace("\\", "/")
    if path.startswith("/") or any(part in ("", ".", "..") for part in path.split("/")):
        raise ValueError("Destination path must be a safe repository-relative path.")
    if len(path) > 240:
        raise ValueError("Destination path is too long.")
    suffix = PurePosixPath(path).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "File type is not allowed. Allowed extensions: "
            + ", ".join(sorted(ALLOWED_EXTENSIONS))
        )
    return repo, path


async def download_chatgpt_file(download_url: str) -> bytes:
    # Re-validate every redirect target to prevent an approved file URL from
    # redirecting the server to an arbitrary host or private network address.
    current_url = validate_download_url(download_url)
    timeout = httpx.Timeout(60.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        for _ in range(6):
            async with client.stream("GET", current_url) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise ValueError("The file host returned a redirect without a location.")
                    current_url = validate_download_url(str(httpx.URL(current_url).join(location)))
                    continue
                response.raise_for_status()
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > MAX_FILE_BYTES:
                    raise ValueError(f"File exceeds the {MAX_FILE_BYTES // (1024 * 1024)} MB upload limit.")
                chunks = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > MAX_FILE_BYTES:
                        raise ValueError(f"File exceeds the {MAX_FILE_BYTES // (1024 * 1024)} MB upload limit.")
                    chunks.append(chunk)
                if total == 0:
                    raise ValueError("The uploaded file is empty.")
                return b"".join(chunks)
    raise ValueError("The file host returned too many redirects.")


async def upload_to_github(repo: str, path: str, content: bytes, message: str) -> dict:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    branch = os.getenv("GITHUB_BRANCH", "main").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured on the hosting service.")
    if not branch:
        raise RuntimeError("GITHUB_BRANCH must not be empty.")

    api_base = f"https://api.github.com/repos/{repo}/contents/{quote(path, safe='/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": SERVER_NAME,
    }
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        existing = await client.get(api_base, headers=headers, params={"ref": branch})
        payload = {
            "message": message,
            "content": __import__("base64").b64encode(content).decode("ascii"),
            "branch": branch,
        }
        operation = "created"
        if existing.status_code == 200:
            current = existing.json()
            if isinstance(current, dict) and current.get("type") == "file":
                payload["sha"] = current["sha"]
                operation = "replaced"
            else:
                raise RuntimeError("The destination exists but is not a regular file.")
        elif existing.status_code != 404:
            raise RuntimeError(
                f"GitHub could not inspect the destination ({existing.status_code}): "
                f"{existing.text[:500]}"
            )

        written = await client.put(api_base, headers=headers, json=payload)
        if written.status_code not in (200, 201):
            raise RuntimeError(
                f"GitHub rejected the upload ({written.status_code}): {written.text[:700]}"
            )
        result = written.json()
        commit = result.get("commit", {})
        return {
            "repository": repo,
            "branch": branch,
            "path": path,
            "size_bytes": len(content),
            "operation": operation,
            "commit_url": commit.get("html_url"),
            "commit_sha": commit.get("sha"),
            "file_sha": result.get("content", {}).get("sha"),
        }


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="upload_file_to_github",
            title="Upload a ChatGPT file to GitHub",
            description=(
                "Use this when the user explicitly asks to upload a file attached to this ChatGPT "
                "conversation into the configured GitHub repository. ChatGPT supplies the original "
                "file through the openai/fileParams mechanism; do not ask the model to convert the "
                "file to base64. Creates a new file or replaces the existing file at the destination "
                "path and commits it to the configured branch. The repository is fixed by server "
                "configuration for safety."
            ),
            inputSchema={
                "type": "object",
                "$defs": {
                    "OpenAIFile": {
                        "type": "object",
                        "properties": {
                            "download_url": {"type": "string"},
                            "file_id": {"type": "string"},
                            "mime_type": {"type": "string"},
                            "file_name": {"type": "string"},
                        },
                        "required": ["download_url", "file_id"],
                        "additionalProperties": False,
                    }
                },
                "properties": {
                    "file": {"$ref": "#/$defs/OpenAIFile"},
                    "path": {
                        "type": "string",
                        "description": "Repository-relative destination, such as qilin.pdf or assets/cover.png. Defaults to the original file name.",
                    },
                    "message": {
                        "type": "string",
                        "description": "Optional Git commit message.",
                    },
                },
                "required": ["file"],
                "additionalProperties": False,
            },
            annotations=types.ToolAnnotations(
                readOnlyHint=False,
                openWorldHint=True,
                destructiveHint=True,
            ),
            _meta={
                "openai/fileParams": ["file"],
                "openai/toolInvocation/invoking": "Uploading file to GitHub…",
                "openai/toolInvocation/invoked": "GitHub upload complete",
            },
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> types.CallToolResult:
    if name != "upload_file_to_github":
        raise ValueError(f"Unknown tool: {name}")

    file_info = arguments.get("file")
    if not isinstance(file_info, dict):
        raise ValueError("A ChatGPT file attachment is required.")
    download_url = file_info.get("download_url")
    file_id = file_info.get("file_id")
    if not isinstance(download_url, str) or not isinstance(file_id, str):
        raise ValueError("The file attachment is missing its ChatGPT file reference.")

    original_name = file_info.get("file_name") or "upload.pdf"
    repo, path = validate_repo_and_path(arguments.get("path", ""), original_name)
    content = await download_chatgpt_file(download_url)
    message = (arguments.get("message") or f"Upload {PurePosixPath(path).name} via ChatGPT").strip()
    if not message:
        message = f"Upload {PurePosixPath(path).name} via ChatGPT"
    result = await upload_to_github(repo, path, content, message)

    return types.CallToolResult(
        content=[
            types.TextContent(
                type="text",
                text=(
                    f"Successfully {result['operation']} {result['path']} in "
                    f"{result['repository']} ({result['size_bytes']} bytes)."
                ),
            )
        ],
        structuredContent=result,
    )


class BearerAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/mcp":
            expected = os.getenv("MCP_BEARER_TOKEN", "").strip()
            if len(expected) < 24:
                return JSONResponse(
                    {"error": "MCP_BEARER_TOKEN is not configured securely."},
                    status_code=503,
                )
            supplied = request.headers.get("authorization", "")
            wanted = f"Bearer {expected}"
            if not hmac.compare_digest(supplied, wanted):
                return JSONResponse(
                    {"error": "Unauthorized"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
        return await call_next(request)


async def health(_: Request):
    return JSONResponse({"ok": True, "service": SERVER_NAME, "version": VERSION})


sessions = StreamableHTTPSessionManager(
    server,
    json_response=True,
    stateless=True,
    security_settings=TransportSecuritySettings(
        allowed_hosts=[
            "localhost:*",
            "127.0.0.1:*",
            f"{os.getenv('RENDER_EXTERNAL_HOSTNAME', 'localhost')}:*",
        ],
        allowed_origins=[],
    ),
)


class McpEndpoint:
    async def __call__(self, scope, receive, send):
        await sessions.handle_request(scope, receive, send)


@asynccontextmanager
async def lifespan(app):
    async with sessions.run():
        yield


app = Starlette(
    lifespan=lifespan,
    routes=[
        Route("/health", health, methods=["GET"]),
        Route("/mcp", McpEndpoint(), methods=["GET", "POST", "DELETE"]),
    ],
    middleware=[],
)
app.add_middleware(BearerAuthMiddleware)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "3000")))
