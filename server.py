import base64
import json
import os
import uuid
from pathlib import Path

from aiohttp import ClientSession, web

LISTEN_HOST = os.environ.get("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "8091"))
DEFAULT_ENV_FILE = os.environ.get("ENV_FILE", str(Path(__file__).with_name(".env")))


def load_env_file(path: str) -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def normalize_text(text: str) -> str:
    return " ".join(str(text or "").strip().split())


async def health_handler(_: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "volc-tts-service"})


async def tts_handler(request: web.Request) -> web.Response:
    load_env_file(DEFAULT_ENV_FILE)

    appid = os.environ.get("APP_ID")
    bearer_token = os.environ.get("TTS_BEARER_TOKEN") or os.environ.get("Access_Token") or os.environ.get("ACCESS_TOKEN")
    if not appid or not bearer_token:
        return web.json_response({"ok": False, "error": "Missing APP_ID or TTS_BEARER_TOKEN/Access_Token"}, status=500)

    try:
        body = await request.json()
    except Exception:
        body = {}

    text = normalize_text((body or {}).get("text") or "")
    if not text:
        return web.json_response({"ok": False, "error": "Missing text"}, status=400)

    encoding = os.environ.get("TTS_ENCODING", "mp3")
    req = {
        "app": {
            "appid": str(appid),
            "token": "fake",
            "cluster": os.environ.get("TTS_CLUSTER", "volcano_tts"),
        },
        "user": {"uid": os.environ.get("TTS_UID", "volc-tts-service")},
        "audio": {
            "voice_type": os.environ.get("TTS_VOICE_TYPE", "BV001_streaming"),
            "encoding": encoding,
            "rate": int(os.environ.get("TTS_RATE", "24000")),
            "speed_ratio": float(os.environ.get("TTS_SPEED_RATIO", "1.0")),
        },
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "text_type": "text",
            "operation": "query",
        },
    }

    headers = {
        "Authorization": f"Bearer;{bearer_token}",
        "Content-Type": "application/json",
    }
    url = os.environ.get("TTS_V1_HTTP_URL", "https://openspeech.bytedance.com/api/v1/tts")

    async with ClientSession() as session:
        async with session.post(url, headers=headers, json=req) as resp:
            raw = await resp.read()
            if resp.status != 200:
                return web.json_response(
                    {
                        "ok": False,
                        "status": resp.status,
                        "body": raw.decode("utf-8", errors="ignore"),
                    },
                    status=502,
                )

    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid JSON from TTS"}, status=502)

    code = payload.get("code")
    if code not in (3000, 0, "3000"):
        return web.json_response(
            {
                "ok": False,
                "code": code,
                "message": payload.get("message"),
                "reqid": payload.get("reqid"),
            },
            status=502,
        )

    audio_b64 = payload.get("data") or ""
    if not audio_b64:
        return web.json_response({"ok": False, "error": "Missing audio data", "detail": payload}, status=502)

    content_type = "audio/mpeg" if encoding == "mp3" else "audio/wav"
    response = web.Response(body=base64.b64decode(audio_b64), content_type=content_type)
    if isinstance(payload.get("addition"), dict) and "duration" in payload["addition"]:
        response.headers["X-TTS-Duration"] = str(payload["addition"]["duration"])
    return response


def create_app() -> web.Application:
    app = web.Application(client_max_size=4 * 1024 * 1024)
    app.router.add_get("/health", health_handler)
    app.router.add_post("/api/tts", tts_handler)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host=LISTEN_HOST, port=LISTEN_PORT)
