import random, uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import User, Organization, Membership, Dataset, DatasetColumn, Memory, MetricDefinition, Dashboard
from app.core.security import hash_password
import pandas as pd
import numpy as np
import sqlalchemy

async def seed_demo(db: AsyncSession):
    # check if already seeded
    existing = await db.execute(select(User).where(User.email=="demo@datapilot.ai"))
    if existing.scalar_one_or_none():
        return
    print("Seeding demo data...")
    # Create demo org/user
    user = User(email="demo@datapilot.ai", hashed_password=hash_password("demo1234"), full_name="Demo User", is_verified=True)
    db.add(user)
    await db.flush()
    org = Organization(name="Demo Corp", slug="demo-corp")
    db.add(org)
    await db.flush()
    mem = Membership(user_id=user.id, organization_id=org.id, role="owner")
    db.add(mem)
    await db.flush()

    # Memories
    memories = [
        ("business_definition","revenue","Revenue excludes taxes and is calculated after discounts."),
        ("metric_definition","enterprise_threshold","Enterprise customers are those with >100 employees or >$50k lifetime value."),
        ("dataset_context","fiscal_calendar","July reporting uses calendar month June 1 - July 31 comparison."),
        ("user_preference","currency","Company operates in EUR."),
    ]
    for t,k,v in memories:
        db.add(Memory(organization_id=org.id, type=t, key=k, value=v))

    # Metrics
    db.add(MetricDefinition(organization_id=org.id, name="revenue", expression="SUM(orders.amount)", description="Net revenue excluding refunds", format="currency"))
    db.add(MetricDefinition(organization_id=org.id, name="average_order_value", expression="SUM(orders.amount)/COUNT(DISTINCT orders.id)", description="AOV", format="currency"))
    await db.commit()  # commit org/user before sync engine usage to avoid sqlite lock
    print("Committed base org/user, now generating tables...")

    # Generate synthetic datasets
    # Orders table
    np.random.seed(42)
    n = 2000
    start = datetime(2024,1,1, tzinfo=timezone.utc)
    regions = ["France","Morocco","Spain","Germany","UK"]
    segments = ["Enterprise","SMB","Startup"]
    products = ["Product A","Product X","Product Z","Product Y"]
    dates = [start + timedelta(days=random.randint(0, 400)) for _ in range(n)]
    # Create declining pattern: Product X declines after March 2025, Europe decline July
    orders_data = []
    for i in range(n):
        d = dates[i]
        region = random.choice(regions)
        product = random.choice(products)
        amount = np.random.lognormal(5, 0.8)
        # seasonal
        amount *= (1 + 0.15*np.sin(2*np.pi*d.timetuple().tm_yday/365))
        # Product X decline mid 2025
        if product=="Product X" and d > datetime(2025,3,1, tzinfo=timezone.utc):
            amount *= 0.68
        # Europe slowdown July 2025
        if region in ("France","Germany") and d.month==7 and d.year==2025:
            amount *= 0.77
        orders_data.append({"order_id": f"ORD-{i:05d}", "order_date": d.date().isoformat(), "customer_id": f"CUST-{random.randint(1,200):04d}", "region": region, "product": product, "segment": random.choice(segments), "amount": round(float(amount),2), "quantity": random.randint(1,5), "status": random.choice(["delivered","refunded","pending"])})

    df_orders = pd.DataFrame(orders_data)
    # Customers table
    customers = []
    for i in range(1,201):
        customers.append({"customer_id": f"CUST-{i:04d}", "name": f"Customer {i}", "region": random.choice(regions), "segment": random.choice(segments), "employees": random.randint(5,500), "lifetime_value": round(float(np.random.lognormal(9,1)),2)})

    df_customers = pd.DataFrame(customers)

    # Store via ingestion logic but directly
    from app.core.config import settings
    sync_url = settings.database_url_sync if "sqlite" not in settings.database_url else settings.database_url.replace("sqlite+aiosqlite","sqlite")
    sync_engine = sqlalchemy.create_engine(sync_url)
    table_orders = "orders_demo_" + uuid.uuid4().hex[:6]
    table_customers = "customers_demo_" + uuid.uuid4().hex[:6]
    df_orders.to_sql(table_orders, sync_engine, if_exists="replace", index=False)
    df_customers.to_sql(table_customers, sync_engine, if_exists="replace", index=False)
    sync_engine.dispose()

    from app.services.analytics_engine import profile_dataframe
    profile_o = profile_dataframe(df_orders)
    profile_c = profile_dataframe(df_customers)

    # Need fresh session after commit - add datasets
    ds_o = Dataset(organization_id=org.id, name="Orders", description="Synthetic e-commerce orders with intentional patterns for demo (seasonal, Product X decline, Europe July slowdown)", table_name=table_orders, row_count=len(df_orders), column_count=len(df_orders.columns), quality_score=profile_o["quality_score"], profile=profile_o, is_demo=True)
    ds_c = Dataset(organization_id=org.id, name="Customers", description="Synthetic customers", table_name=table_customers, row_count=len(df_customers), column_count=len(df_customers.columns), quality_score=profile_c["quality_score"], profile=profile_c, is_demo=True)
    db.add_all([ds_o, ds_c])
    await db.flush()
    for col, stats in profile_o["columns"].items():
        db.add(DatasetColumn(dataset_id=ds_o.id, name=col, display_name=col.replace("_"," ").title(), data_type=stats["dtype"], stats=stats, is_pii=stats.get("is_pii",False)))
    for col, stats in profile_c["columns"].items():
        db.add(DatasetColumn(dataset_id=ds_c.id, name=col, display_name=col.replace("_"," ").title(), data_type=stats["dtype"], stats=stats, is_pii=stats.get("is_pii",False)))

    # Default dashboard
    db.add(Dashboard(organization_id=org.id, created_by=user.id, name="Executive Overview", description="Demo dashboard", layout={"cols":12}))

    await db.commit()
    print(f"Seeded demo user demo@datapilot.ai / demo1234, org {org.id}, tables {table_orders}, {table_customers}")
