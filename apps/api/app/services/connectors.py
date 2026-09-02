"""
DataConnector Protocol and implementations.
Status:
- Implemented: CSV, XLSX, JSON (via ingestion), PostgreSQL (direct), SQLite (internal)
- Interface only (planned): MySQL, SQL Server, BigQuery, Snowflake, MongoDB, REST APIs
"""
from typing import Protocol, Dict, Any, List, Optional
import sqlalchemy

class DataConnector(Protocol):
    async def connect(self, config: Dict[str, Any]) -> Any: ...
    async def introspect(self, connection: Any) -> Dict[str, Any]: ...
    async def execute(self, connection: Any, sql: str, params: Dict = None) -> List[Dict[str, Any]]: ...
    async def health_check(self, connection: Any) -> bool: ...

class PostgreSQLConnector:
    """Implemented: Direct PostgreSQL via asyncpg/sqlalchemy."""
    def __init__(self, dsn: str):
        self.dsn = dsn
        self.sync_dsn = dsn.replace("postgresql+asyncpg", "postgresql").replace("postgresql+psycopg2", "postgresql")
        self.engine = None

    async def connect(self, config: Dict[str, Any] = None):
        # Config can override DSN
        dsn = config.get("dsn") if config else self.dsn
        import sqlalchemy.ext.asyncio
        self.engine = sqlalchemy.ext.asyncio.create_async_engine(dsn)
        return self.engine

    async def introspect(self, connection=None) -> Dict[str, Any]:
        eng = connection or self.engine
        if not eng:
            raise RuntimeError("Not connected")
        async with eng.connect() as conn:
            from sqlalchemy import text
            # List tables in public schema
            r = await conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'"))
            tables = [row[0] for row in r.fetchall()]
            # For each table, get columns (use bound parameters for values)
            schema = {}
            for t in tables:
                # Validate table name from DB (already via information_schema, but still validate)
                import re
                if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]{0,63}$', t):
                    continue
                r2 = await conn.execute(text("SELECT column_name, data_type FROM information_schema.columns WHERE table_name=:t"), {"t": t})
                schema[t] = [{"name": row[0], "type": row[1]} for row in r2.fetchall()]
            return {"tables": tables, "schema": schema}

    async def execute(self, connection, sql: str, params: Dict = None) -> List[Dict[str, Any]]:
        # Always via validated SQL (caller should validate)
        from sqlalchemy import text
        eng = connection or self.engine
        async with eng.connect() as conn:
            result = await conn.execute(text(sql), params or {})
            cols = list(result.keys())
            return [dict(zip(cols, row)) for row in result.fetchall()]

    async def health_check(self, connection=None) -> bool:
        try:
            eng = connection or self.engine
            async with eng.connect() as conn:
                from sqlalchemy import text
                await conn.execute(text("SELECT 1"))
            return True
        except:
            return False

# Interface-only connectors (planned) - provide structure but not implemented
class MySQLConnector:
    """Planned: MySQL via aiomysql/sqlalchemy. Interface only."""
    async def connect(self, config): raise NotImplementedError("MySQL connector planned, not yet implemented")
    async def introspect(self, connection): raise NotImplementedError
    async def execute(self, connection, sql, params=None): raise NotImplementedError
    async def health_check(self, connection): raise NotImplementedError

class BigQueryConnector:
    """Planned: BigQuery via google-cloud-bigquery. Interface only."""
    async def connect(self, config): raise NotImplementedError("BigQuery connector planned")
    async def introspect(self, connection): raise NotImplementedError
    async def execute(self, connection, sql, params=None): raise NotImplementedError
    async def health_check(self, connection): raise NotImplementedError

class SnowflakeConnector:
    """Planned: Snowflake via snowflake-connector. Interface only."""
    async def connect(self, config): raise NotImplementedError("Snowflake connector planned")
    async def introspect(self, connection): raise NotImplementedError
    async def execute(self, connection, sql, params=None): raise NotImplementedError
    async def health_check(self, connection): raise NotImplementedError

class MongoDBConnector:
    """Planned: MongoDB via motor. Interface only (no SQL)."""
    async def connect(self, config): raise NotImplementedError("MongoDB connector planned")
    async def introspect(self, connection): raise NotImplementedError
    async def execute(self, connection, sql, params=None): raise NotImplementedError("MongoDB uses aggregation pipeline, not SQL")
    async def health_check(self, connection): raise NotImplementedError

class RESTAPIConnector:
    """Planned: REST API via httpx + JSON normalization. Interface only."""
    async def connect(self, config): raise NotImplementedError("REST API connector planned")
    async def introspect(self, connection): raise NotImplementedError
    async def execute(self, connection, sql, params=None): raise NotImplementedError
    async def health_check(self, connection): raise NotImplementedError

REGISTRY = {
    "postgresql": PostgreSQLConnector,
    "postgres": PostgreSQLConnector,
    "mysql": MySQLConnector,
    "bigquery": BigQueryConnector,
    "snowflake": SnowflakeConnector,
    "mongodb": MongoDBConnector,
    "rest": RESTAPIConnector,
}

def get_connector(type: str, dsn: str = None):
    cls = REGISTRY.get(type.lower())
    if not cls:
        raise ValueError(f"Unknown connector type: {type}")
    if type.lower() in ("postgresql","postgres"):
        return cls(dsn or "")
    return cls()
