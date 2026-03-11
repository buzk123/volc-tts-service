# volc-tts-service

A tiny Python HTTP wrapper around ByteDance / Volcengine TTS.

## Features

- `POST /api/tts` -> returns audio bytes directly
- `GET /health` -> service health
- reads config from `.env`
- based on `aiohttp`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python server.py
```

## API

### `POST /api/tts`

Request:

```json
{
  "text": "平安，愿主赐你安息。"
}
```

Response:

- success: `audio/mpeg` or `audio/wav`
- failure: JSON error body

## Env vars

- `APP_ID`
- `TTS_BEARER_TOKEN` or `ACCESS_TOKEN`
- `TTS_CLUSTER`
- `TTS_VOICE_TYPE`
- `TTS_ENCODING`
- `TTS_RATE`
- `TTS_SPEED_RATIO`
- `TTS_V1_HTTP_URL`
- `LISTEN_HOST`
- `LISTEN_PORT`

## Notes

- This repo only contains the TTS slice extracted from the larger OpenClaw workspace service code.
- Do not commit your real `.env` file.
