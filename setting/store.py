from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

import aiosqlite

conn = aiosqlite.connect("database.db", check_same_thread=False)

checkpointer = AsyncSqliteSaver(conn=conn)