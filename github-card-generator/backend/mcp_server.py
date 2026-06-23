import os
import httpx
import json
import sys
import google.generativeai as genai
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-flash-latest")

mcp = FastMCP("GitHubDevCard")

GITHUB_API_BASE = "https://api.github.com"
HEADERS = {"Accept": "application/vnd.github.v3+json"}
if token := os.getenv("GITHUB_TOKEN"):
    HEADERS["Authorization"] = f"token {token}"

def log(msg):
    print(msg, file=sys.stderr)

@mcp.tool()
async def scrape_github(username: str) -> dict:
    """Fetch user profile and top repository data from GitHub API."""
    log(f"TOOL: scrape_github({username})")
    async with httpx.AsyncClient(headers=HEADERS) as client:
        # Get User Info
        user_res = await client.get(f"{GITHUB_API_BASE}/users/{username}")
        if user_res.status_code != 200:
            log(f"Error: User {username} not found")
            return {"error": f"User {username} not found"}
        user_data = user_res.json()

        # Get Repos
        repos_res = await client.get(f"{GITHUB_API_BASE}/users/{username}/repos?sort=stars&per_page=100")
        repos = repos_res.json() if repos_res.status_code == 200 else []

        # Process Repos
        sorted_repos = sorted(repos, key=lambda x: x.get("stargazers_count", 0), reverse=True)
        top_6 = []
        languages = {}
        for r in sorted_repos:
            if len(top_6) < 6:
                top_6.append({
                    "name": r.get("name"),
                    "stars": r.get("stargazers_count"),
                    "language": r.get("language"),
                    "description": r.get("description")
                })
            lang = r.get("language")
            if lang:
                languages[lang] = languages.get(lang, 0) + 1

        sorted_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "name": user_data.get("name") or username,
            "avatar_url": user_data.get("avatar_url"),
            "bio": user_data.get("bio"),
            "location": user_data.get("location"),
            "public_repos": user_data.get("public_repos"),
            "followers": user_data.get("followers"),
            "top_repos": top_6,
            "most_used_languages": [l[0] for l in sorted_langs[:5]]
        }

@mcp.tool()
async def analyze_profile(github_data: dict) -> dict:
    """Analyze GitHub data using Gemini to generate dev personality and skills."""
    log(f"TOOL: analyze_profile for {github_data.get('name')}")
    prompt = f"""
    Analyze this GitHub profile data and return a JSON object with:
    1. "developer_vibe": A 1-sentence personality description.
    2. "top_skills": A list of 3 key technical skills or technologies.
    3. "fun_fact": A clever or witty observation inferred from their repositories.
    4. "card_theme": One of ["hacker", "builder", "researcher", "designer", "open-source-hero"].

    Data: {json.dumps(github_data)}
    
    Return ONLY valid JSON.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:].strip()
        return json.loads(text)
    except Exception as e:
        log(f"Gemini analysis failed: {e}")
        langs = github_data.get("most_used_languages", ["Coding"])
        return {
            "developer_vibe": "A dedicated and passionate code craftsman.",
            "top_skills": langs[:3],
            "fun_fact": "A builder who loves open-source contributions.",
            "card_theme": "builder"
        }

@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generate a self-contained HTML dev card."""
    log(f"TOOL: generate_card_html({username})")
    theme = analysis.get("card_theme", "builder")
    
    themes = {
        "hacker": "bg-gray-900 text-green-400 border-green-500",
        "builder": "bg-white text-gray-800 border-blue-500",
        "researcher": "bg-indigo-50 text-indigo-900 border-indigo-300",
        "designer": "bg-pink-50 text-pink-900 border-pink-300",
        "open-source-hero": "bg-orange-50 text-orange-900 border-orange-400"
    }
    theme_class = themes.get(theme, themes["builder"])

    repos_html = ""
    for repo in github_data.get("top_repos", [])[:3]:
        repos_html += f"""
        <div class="border-t pt-2 mt-2">
            <div class="font-bold text-sm">{repo['name']} ⭐ {repo['stars']}</div>
            <div class="text-xs opacity-75">{repo['description'] or 'No description'}</div>
        </div>
        """

    skills_html = "".join([f'<span class="px-2 py-1 bg-opacity-20 bg-gray-500 rounded text-xs mr-1">{s}</span>' for s in analysis.get("top_skills", [])])

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="flex items-center justify-center min-h-screen bg-transparent">
        <div class="w-80 p-6 rounded-xl border-2 shadow-2xl {theme_class}">
            <div class="flex items-center space-x-4 mb-4">
                <img src="{github_data['avatar_url']}" class="w-16 h-16 rounded-full border-2 border-current">
                <div>
                    <h2 class="text-xl font-bold">{github_data['name']}</h2>
                    <p class="text-xs opacity-70">@{username}</p>
                </div>
            </div>
            <p class="italic text-sm mb-3">"{analysis['developer_vibe']}"</p>
            <div class="mb-4">{skills_html}</div>
            <div class="flex justify-between text-xs font-mono mb-4">
                <span>📦 {github_data['public_repos']} Repos</span>
                <span>👥 {github_data['followers']} Followers</span>
            </div>
            <div class="text-xs font-semibold uppercase tracking-wider mb-2">Top Projects</div>
            {repos_html}
            <div class="mt-4 pt-2 border-t text-[10px] opacity-50 flex justify-between">
                <span>{analysis['fun_fact']}</span>
                <span class="font-bold">{theme.upper()}</span>
            </div>
        </div>
    </body>
    </html>
    """
    return html

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Save the HTML card to disk."""
    log(f"TOOL: save_card({username})")
    base_dir = Path("static/cards")
    base_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = base_dir / f"{username}.html"
    file_path.write_text(html, encoding="utf-8")
    
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
