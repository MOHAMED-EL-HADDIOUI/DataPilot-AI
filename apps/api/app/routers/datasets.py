from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Organization, Membership, Dataset, DatasetColumn, DataSource, AuditLog
from app.schemas.common import DatasetOut, DatasetColumnOut
from app.services.ingestion import load_dataframe, ingest_dataframe, validate_upload
import uuid

router = APIRouter(prefix="/api/datasets", tags=["datasets"])

@router.get("", response_model=List[DatasetOut])
async def list_datasets(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # check membership
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not member")
    res = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id).order_by(Dataset.row_count.desc(), Dataset.created_at.asc()))
    return res.scalars().all()

@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(dataset_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Dataset).where(Dataset.id==dataset_id))
    ds = res.scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ds.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    return ds

@router.get("/{dataset_id}/columns", response_model=List[DatasetColumnOut])
async def get_columns(dataset_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id))).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ds.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    cols = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset_id))
    return cols.scalars().all()

@router.get("/{dataset_id}/schema")
async def get_schema(dataset_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id))).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ds.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    cols = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset_id))
    columns = cols.scalars().all()
    # sample rows via direct SQL
    from app.core.config import settings
    import sqlalchemy
    sync_url = settings.database_url_sync if "sqlite" not in settings.database_url else settings.database_url.replace("sqlite+aiosqlite","sqlite")
    engine = sqlalchemy.create_engine(sync_url)
    sample = []
    try:
        with engine.connect() as conn:
            # Validate identifier to prevent injection (table_name is sanitized via sanitize_table_name)
            import re
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,63}$', ds.table_name):
                raise ValueError(f"Invalid table name: {ds.table_name}")
            # Use SQLAlchemy table construct for safe identifier handling
            from sqlalchemy import table as sa_table, select as sa_select
            tbl = sa_table(ds.table_name)
            result = conn.execute(sa_select(tbl).limit(5))
            cols_names = list(result.keys())
            sample = [dict(zip(cols_names, r)) for r in result.fetchall()]
    except Exception as e:
        sample = []
    finally:
        engine.dispose()
    return {"dataset": {"id": ds.id, "name": ds.name, "table": ds.table_name, "profile": ds.profile}, "columns": [{"name": c.name, "type": c.data_type, "description": c.description, "stats": c.stats} for c in columns], "sample_rows": sample}

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    organization_id: str = Form(...),
    name: str = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    membership = m.scalar_one_or_none()
    if not membership or membership.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Insufficient role to upload")
    content = await file.read()
    ok, err = validate_upload(file.filename or "data.csv", content)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    # role check for PII later
    try:
        df = load_dataframe(content, file.filename or "data.csv")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {e}")
    dataset_name = name or (file.filename or "dataset").rsplit(".",1)[0]
    # ingest
    try:
        table_name, profile = await ingest_dataframe(df, dataset_name, None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")
    ds = Dataset(
        organization_id=organization_id,
        name=dataset_name,
        description=f"Uploaded {file.filename}",
        table_name=table_name,
        row_count=profile["row_count"],
        column_count=profile["column_count"],
        quality_score=profile["quality_score"],
        profile=profile,
    )
    db.add(ds)
    await db.flush()
    # add columns
    for col, stats in profile["columns"].items():
        dc = DatasetColumn(
            dataset_id=ds.id,
            name=col,
            display_name=col.replace("_"," ").title(),
            data_type=stats["dtype"],
            stats=stats,
            is_pii=stats.get("is_pii", False),
            description="",
        )
        db.add(dc)
    # audit
    audit = AuditLog(organization_id=organization_id, user_id=current_user.id, action="dataset.upload", resource_type="dataset", resource_id=ds.id, detail={"filename": file.filename, "rows": profile["row_count"]})
    db.add(audit)
    await db.commit()
    return {"id": ds.id, "table": table_name, "profile": profile, "name": dataset_name}

@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id))).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ds.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Only owner/admin can delete")
    # drop table
    from app.core.config import settings
    import sqlalchemy
    sync_url = settings.database_url_sync if "sqlite" not in settings.database_url else settings.database_url.replace("sqlite+aiosqlite","sqlite")
    engine = sqlalchemy.create_engine(sync_url)
    try:
        with engine.connect() as conn:
            import re
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,63}$', ds.table_name):
                raise ValueError(f"Invalid table name: {ds.table_name}")
            from sqlalchemy import table as sa_table
            from sqlalchemy.schema import DropTable
            tbl = sa_table(ds.table_name)
            conn.execute(DropTable(tbl, if_exists=True))
            conn.commit()
    finally:
        engine.dispose()
    await db.delete(ds)
    await db.commit()
    return {"deleted": True}

@router.patch("/{dataset_id}/columns/{column_id}")
async def update_column(dataset_id: str, column_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    col = (await db.execute(select(DatasetColumn).where(DatasetColumn.id==column_id, DatasetColumn.dataset_id==dataset_id))).scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="Column not found")
    ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id))).scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    m_res = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ds.organization_id))
    membership = m_res.scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=403, detail="Forbidden")
    if "description" in payload:
        col.description = payload["description"]
    if "business_definition" in payload:
        col.business_definition = payload["business_definition"]
    if "is_blocked" in payload:
        # only admin/owner
        if membership.role not in ("owner","admin"):
            raise HTTPException(status_code=403, detail="Only admin can block columns")
        col.is_blocked = bool(payload["is_blocked"])
    await db.commit()
    return {"updated": True}
