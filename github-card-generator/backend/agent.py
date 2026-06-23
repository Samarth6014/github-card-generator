import sys
import os
from pathlib import Path
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import MCPToolset, StdioConnectionParams
from mcp import StdioServerParameters
from dotenv import load_dotenv

load_dotenv()

# Define the path to the MCP server script
_SERVER_SCRIPT = str(Path(__file__).parent / "mcp_server.py")

# Configure the MCP Toolset with stdio transport
# This launches mcp_server.py as a subprocess
mcp_toolset = MCPToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[_SERVER_SCRIPT],
        )
    )
)

# Create the agent
github_card_agent = LlmAgent(
    name="github_card_agent",
    model="gemini-flash-latest",
    instruction=(
        "You are a GitHub profile analyst and dev card generator. "
        "When a user gives you a GitHub username, you ALWAYS follow this exact sequence: "
        "first call scrape_github, then analyze_profile with the result, "
        "then generate_card_html with all three inputs, then save_card. "
        "Never skip steps. Be enthusiastic about developers' work. "
        "If the profile is private or doesn't exist, say so clearly."
    ),
    tools=[mcp_toolset]
)
