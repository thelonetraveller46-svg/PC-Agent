import asyncio
import os
import sys
from sqlalchemy import select
from backend.database import AsyncSessionLocal, FieldIssueRequirementDB

async def main():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(FieldIssueRequirementDB))
        rows = result.scalars().all()
        print(f"Total rows: {len(rows)}")
        for r in rows:
            print(f"ID: {r.request_id} | Product: {r.product} | Assignee: {r.assignee}")

if __name__ == "__main__":
    asyncio.run(main())
