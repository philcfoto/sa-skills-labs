"""Minimal MCP client: launches server.py over stdio, lists capabilities, calls a tool."""
import asyncio, sys
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession
async def main():
    p=StdioServerParameters(command=sys.executable, args=["server.py"])
    async with stdio_client(p) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            tools=await s.list_tools()
            print("tools:", [t.name for t in tools.tools])
            res=await s.call_tool("segment_size", {"segment_id":"open_basket","channel":"sms"})
            print(res.content[0].text)
            pr=await s.list_prompts(); print("prompts:", [x.name for x in pr.prompts])
            rs=await s.list_resources(); print("resources:", [str(x.uri) for x in rs.resources])
if __name__ == "__main__":
    asyncio.run(main())
