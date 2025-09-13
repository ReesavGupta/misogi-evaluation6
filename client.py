import os
import asyncio
from pydantic import SecretStr
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

async def main():
    client = MultiServerMCPClient({
        "sql": {
            "transport": "streamable_http",
            "url": "http://127.0.0.1:8000/mcp/"
        }
    })

    tools = await client.get_tools()

    llm = ChatOpenAI(api_key=SecretStr(api_key), model="gpt-4o", verbose=True)

    prompt = """
    You are a helpful assistant who has mcp tools to help you answer the user's question.
    you will be given cricket related questions and you will need to use the mcp tools to answer the question. the tools you will have are:
    {tools}
    here are some of the db tables and their columns:
    # match columns: Match_Id, Team_1, Team_2, Match_Date, Season_Id, Venue_Id, Toss_Winner, Toss_Decide, Win_Type, Win_Margin
    # player columns: Player_Id, Player_Name, DOB, Batting_hand, Bowling_skill, Country_Name
    # venue columns: Venue_Id, Venue_Name, City_Id
    similiarly the other tables are: Ball_by_Ball, Batsman_Scored, Batting_Style, Bowling_Style, City, Country, Extra_Runs, Extra_Type, Match, Out_Type, Outcome, Player, Player_Match, Rolee, Season, Team, Toss_Decision, Umpire, Venue, Wicket_Taken, Win_By
    you will need to use the tools to answer the question.
    """

    agent = create_react_agent(llm, tools, prompt=prompt)

    while True:
        user_input = input("Enter your question: ")
        if user_input.lower() == "exit":
            break
        response = await agent.ainvoke({
            "messages": [
                {"role": "user", "content": user_input}
            ]
        })
        
        print(response)


if __name__ == "__main__":
    asyncio.run(main())
