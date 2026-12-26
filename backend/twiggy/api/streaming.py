from collections.abc import AsyncIterator

from fastapi.responses import StreamingResponse

# Stops proxies from holding events back.
HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


def event_stream(events: AsyncIterator[str]) -> StreamingResponse:
    return StreamingResponse(events, media_type="text/event-stream", headers=HEADERS)
