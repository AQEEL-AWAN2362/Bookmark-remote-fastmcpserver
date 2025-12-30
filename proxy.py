from fastmcp import FastMCP
from dotenv import load_dotenv
import os
load_dotenv()

mcp = FastMCP.as_proxy(
    "https://negative-lavender-landfowl.fastmcp.app/mcp",
    name = "bookmark manager proxy" 
)

if __name__ == "__main__":
    mcp.run()