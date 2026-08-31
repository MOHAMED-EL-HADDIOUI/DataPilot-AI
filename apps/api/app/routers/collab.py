from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Comment
from app.schemas.common import CommentCreate, CommentOut

router = APIRouter(prefix="/api/comments", tags=["comments"])

@router.get("", response_model=List[CommentOut])
async def list_comments(organization_id: str, target_type: str = None, target_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    q = select(Comment).where(Comment.organization_id==organization_id).order_by(desc(Comment.created_at))
    if target_type:
        q = q.where(Comment.target_type==target_type)
    if target_id:
        q = q.where(Comment.target_id==target_id)
    res = await db.execute(q)
    return res.scalars().all()

@router.post("", response_model=CommentOut)
async def create_comment(payload: CommentCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Simple mention extraction: @email
    import re
    mentions = re.findall(r'@(\S+@\S+)', payload.content)
    comment = Comment(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        parent_id=payload.parent_id,
        content=payload.content,
        mentions={"users": mentions},
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return comment

@router.delete("/{comment_id}")
async def delete_comment(comment_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Comment).where(Comment.id==comment_id))
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==c.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or (c.created_by != current_user.id and mem.role not in ("owner","admin")):
        raise HTTPException(status_code=403, detail="Forbidden")
    await db.delete(c)
    await db.commit()
    return {"deleted": True}
