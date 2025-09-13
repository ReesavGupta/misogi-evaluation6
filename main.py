import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
import os
from langchain_openai import ChatOpenAI
from mcp.server.fastmcp import Context, FastMCP
from pydantic import SecretStr
from db import Database
from mcp.server.session import ServerSession 
from langchain_community.utilities.sql_database import SQLDatabase
from dotenv import load_dotenv

load_dotenv()

@dataclass
class AppContext:
    db: Database
    sql_db: SQLDatabase

@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    db = Database("database.sqlite")
    db.connect()
    sql_db = SQLDatabase.from_uri("sqlite:///database.sqlite")
   
    try:
        yield AppContext(db=db, sql_db=sql_db)
    except Exception as e:
        db.disconnect()
        raise e

mcp = FastMCP("sql-agent", lifespan=app_lifespan)

@mcp.tool()
async def query_sql(ctx: Context[ServerSession, AppContext], sql: str, params: list = []):
    """
    Query the database with the given SQL query and parameters.
    Args:
        sql: The SQL query to execute.
        params: The parameters to pass to the SQL query.
    Returns:
        The result of the SQL query.

    Example:
        query_sql(sql="SELECT * FROM users", params=[1])
        query_sql(sql="SELECT * FROM users WHERE id = %s", params=[1])
    """
    db = ctx.request_context.lifespan_context.db
    tuple_params = tuple(params)
    result = db.query(sql, tuple_params)

    if not db.cursor:
        return "No active cursor. Please connect first."
    
    if result is None:
        return "Query Failed"
    
    if result["type"] == "select":
        return json.dumps(result["rows"], indent=2)
    elif result["type"] == "update":
        return f"{result['rowcount']} row(s) affected"
    else:
        return "Unknown result type"

@mcp.tool()
async def get_table_info(ctx: Context[ServerSession, AppContext]):
    # toolkit = ctx.request_context.lifespan_context.toolkit
    """
    Get the table info for the database with throwing an error.
    Returns:
        The table info for the database.

    Example:
        get_table_info()
    """
    sql_db = ctx.request_context.lifespan_context.sql_db
    return sql_db.get_table_info()

@mcp.tool()
async def get_table_info_no_throw(ctx: Context[ServerSession, AppContext]):
    """
    Get the table info for the database without throwing an error.
    Returns:
        The table info for the database.

    Example:
        get_table_info_no_throw()
    """
    sql_db = ctx.request_context.lifespan_context.sql_db
    return sql_db.get_table_info_no_throw()

@mcp.tool()
async def verify_sql(ctx: Context[ServerSession, AppContext], sql: str):
    """
    Verify the SQL query is valid with respect to the database schema.
    Args:
        sql: The SQL query to verify.
    Returns:
        The verification result.

    Example:
        verify_sql(sql="SELECT * FROM users where id = 1")
    """

    sql_db = ctx.request_context.lifespan_context.sql_db
    llm = ChatOpenAI(api_key=SecretStr(os.getenv("OPENAI_API_KEY")), model="gpt-4o", verbose=True)
    prompt = f"""
    You are a helpful assistant who is verifying the SQL query is valid with respect to the database schema. If the query is invalid, you should return the reason why the query is invalid. and how to fix it. if the query is valid, you should return "The query is valid".
    The database schema is as follows:
    {sql_db.get_table_info()}
    The SQL query to verify is:
    {sql}
    """

    response = llm.invoke(prompt)
    return response.content

if __name__ == "__main__":
    print("Starting mcp sql agent (HTTP mode)")
    mcp.run(transport="streamable-http")