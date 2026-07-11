import asyncio
import os
import json
from google.cloud.sql.connector import Connector
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def main():
    # Require connection env vars
    for var in ["INSTANCE_CONNECTION_NAME", "DB_USER", "DB_PASSWORD", "DB_NAME"]:
        if var not in os.environ:
            print(f"Error: {var} environment variable is not set.")
            return

    print("Connecting to Cloud SQL...")
    loop = asyncio.get_running_loop()
    connector = Connector(loop=loop)

    async def getconn():
        return await connector.connect_async(
            os.environ["INSTANCE_CONNECTION_NAME"],
            "asyncpg",
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            db=os.environ["DB_NAME"],
        )

    engine = create_async_engine(
        "postgresql+asyncpg://",
        async_creator=getconn,
    )

    try:
        async with engine.connect() as conn:
            # 1. List of tables
            print("\n=== 1. List of Tables ===")
            tables_res = await conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';")
            )
            tables = [row[0] for row in tables_res.fetchall()]
            for t in tables:
                print(f" - {t}")

            # 2. Structure of tables
            print("\n=== 2. Structure of Tables ===")
            for t in tables:
                print(f"\nTable: {t}")
                cols_res = await conn.execute(
                    text("SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = :table_name;"),
                    {"table_name": t}
                )
                cols = cols_res.fetchall()
                for col in cols:
                    nullable = "NULL" if col[2] == "YES" else "NOT NULL"
                    print(f"  - {col[0]}: {col[1]} ({nullable})")

            # 3. Content of all tables (including sessions content)
            print("\n=== 3. Content of Tables ===")
            for t in tables:
                print(f"\n--- Content of table '{t}' ---")
                rows_res = await conn.execute(text(f"SELECT * FROM {t};"))
                cols_names = list(rows_res.keys())
                rows = rows_res.fetchall()
                if not rows:
                    print("  (empty table)")
                else:
                    for i, row in enumerate(rows):
                        print(f"  Row #{i+1}:")
                        row_dict = dict(zip(cols_names, row))
                        # format dict pretty
                        for k, v in row_dict.items():
                            # if it's a dict or list, format as JSON for readability
                            if isinstance(v, (dict, list)) or (isinstance(v, str) and (v.startswith('{') or v.startswith('['))):
                                try:
                                    if isinstance(v, str):
                                        v = json.loads(v)
                                    val_str = json.dumps(v, indent=4)
                                except Exception:
                                    val_str = str(v)
                            else:
                                val_str = str(v)
                            
                            # Indent value lines nicely
                            val_lines = val_str.split("\n")
                            if len(val_lines) > 1:
                                print(f"    {k}:")
                                for line in val_lines:
                                    print(f"        {line}")
                            else:
                                print(f"    {k}: {val_str}")
                        print()

    except Exception as e:
        print("Error executing query:", e)
    finally:
        await engine.dispose()
        # Clean up connector background task loop
        await connector.close_async()

if __name__ == "__main__":
    asyncio.run(main())
