"""Every customer's conversations, for the admin to find out why the agent answered something. Read only."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from sales_agent.web import conversations
from sales_agent.web.conversations import CustomerSummary, Entry
from sales_agent.web.session import CurrentUser, connect


def only_admins(user: CurrentUser) -> None:
    if user.role != "admin":
        raise PermissionError("only admins read other people's conversations")


# On the router, so an endpoint added later cannot forget it.
router = APIRouter(prefix="/api/all-chats", dependencies=[Depends(only_admins)])


@router.get("")
def chats() -> list[CustomerSummary]:
    with connect() as conn:
        return conversations.list_everyones(conn)


@router.get("/{conversation_id}")
def chat(conversation_id: UUID) -> list[Entry]:
    with connect() as conn:
        entries = conversations.get_anyones_entries(conn, conversation_id)
    if entries is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such conversation")
    return entries
