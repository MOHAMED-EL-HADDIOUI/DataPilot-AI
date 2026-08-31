from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Conversation, Message, Dataset
from app.schemas.common import ChatRequest
from app.services.agent import AgentOrchestrator
import json, uuid, asyncio

router = APIRouter(prefix="/api", tags=["chat"])

@router.post("/chat")
async def chat(payload: ChatRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not member of organization")
    # get or create conversation
    conv_id = payload.conversation_id
    if conv_id:
        res = await db.execute(select(Conversation).where(Conversation.id==conv_id, Conversation.organization_id==payload.organization_id))
        conv = res.scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        title = payload.message[:50] or "New conversation"
        conv = Conversation(organization_id=payload.organization_id, user_id=current_user.id, dataset_id=payload.dataset_id, title=title)
        db.add(conv)
        await db.flush()
        conv_id = conv.id

    # save user message
    user_msg = Message(conversation_id=conv_id, role="user", content=payload.message, meta={"dataset_id": payload.dataset_id})
    db.add(user_msg)
    await db.flush()

    orchestrator = AgentOrchestrator(db)
    result = await orchestrator.run(payload.message, payload.organization_id, payload.dataset_id, conv_id)

    assistant_msg = Message(conversation_id=conv_id, role="assistant", content=result["content"], meta={"trace": result.get("trace",[]), "chart": result.get("chart"), "sql": result.get("sql"), "evidence": result.get("evidence")})
    db.add(assistant_msg)
    await db.commit()

    return {
        "conversation_id": conv_id,
        "message_id": assistant_msg.id,
        "content": result["content"],
        "trace": result.get("trace",[]),
        "chart": result.get("chart"),
        "sql": result.get("sql"),
        "evidence": result.get("evidence"),
        "rows": result.get("rows",[]),
        "columns": result.get("columns",[])
    }

@router.get("/conversations")
async def list_conversations(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Conversation).where(Conversation.organization_id==organization_id, Conversation.user_id==current_user.id).order_by(Conversation.updated_at.desc()).limit(50))
    convs = res.scalars().all()
    return [{"id": c.id, "title": c.title, "created_at": c.created_at.isoformat(), "dataset_id": c.dataset_id} for c in convs]

@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    conv = (await db.execute(select(Conversation).where(Conversation.id==conversation_id))).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==conv.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    msgs = await db.execute(select(Message).where(Message.conversation_id==conversation_id).order_by(Message.created_at.asc()))
    messages = msgs.scalars().all()
    return {"id": conv.id, "title": conv.title, "messages": [{"id": mm.id, "role": mm.role, "content": mm.content, "meta": mm.meta, "created_at": mm.created_at.isoformat()} for mm in messages]}

@router.post("/query")
async def run_query(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # payload: sql, dataset_id, organization_id
    organization_id = payload.get("organization_id")
    dataset_id = payload.get("dataset_id")
    sql = payload.get("sql")
    if not all([organization_id, dataset_id, sql]):
        raise HTTPException(status_code=400, detail="Missing fields")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    mem = m.scalar_one_or_none()
    if not mem:
        raise HTTPException(status_code=403, detail="Forbidden")
    if mem.role == "viewer":
        raise HTTPException(status_code=403, detail="Viewers cannot execute arbitrary SQL")
    ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id))).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    from app.services.sql_security import validate_sql
    from app.services.agent import AgentOrchestrator
    # validate
    ok, err, sanitized = validate_sql(sql, {ds.table_name})
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    orchestrator = AgentOrchestrator(db)
    result = await orchestrator._execute_sql_safe(sanitized, {ds.table_name})
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
