from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, StringConstraints

from twiggy.agent.conversations import open_conversation
from twiggy.api.deps import SessionDep, StreamingUser

router = APIRouter(prefix="/api/chat", tags=["chat"])

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    conversation_id: UUID | None = None


@router.post("")
def chat(
    body: ChatRequest, request: Request, user: StreamingUser, session: SessionDep
) -> StreamingResponse:
    """Send Genie a message and stream back text, tool calls and cart changes."""
    conversation_id = open_conversation(session, user, body.conversation_id)
    _, port = request.scope["server"]
    mcp_url = f"http://127.0.0.1:{port}/mcp"

    async def stream() -> AsyncIterator[str]:
        turn = request.app.state.genie.run_turn(conversation_id, body.message, mcp_url)
        async for event in turn:
            yield event.encode()

    return StreamingResponse(stream(), media_type="text/event-stream", headers=SSE_HEADERS)
