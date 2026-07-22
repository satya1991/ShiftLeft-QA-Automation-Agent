from sqlalchemy import inspect

from app.database.session import engine

inspector = inspect(engine)

print("Connected Successfully")
print("Tables:", inspector.get_table_names())