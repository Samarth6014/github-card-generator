import asyncio
import os
import json
from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card
from dotenv import load_dotenv

async def test_end_to_end():
    load_dotenv()
    username = "torvalds"
    
    print(f"--- Step 1: Scraping {username} ---")
    try:
        github_data = await scrape_github(username)
        if "error" in github_data:
            print(f"Scrape failed: {github_data['error']}")
            return
        print("Scrape successful.")
    except Exception as e:
        print(f"Scrape tool failed with exception: {e}")
        return

    print(f"--- Step 2: Analyzing profile ---")
    try:
        analysis = await analyze_profile(github_data)
        print("Analysis successful.")
        print(f"Vibe: {analysis.get('developer_vibe')}")
        print(f"Theme: {analysis.get('card_theme')}")
    except Exception as e:
        print(f"Analysis tool failed with exception: {e}")
        return

    print(f"--- Step 3: Generating HTML card ---")
    try:
        html = await generate_card_html(username, github_data, analysis)
        print("HTML generation successful.")
    except Exception as e:
        print(f"HTML generation tool failed with exception: {e}")
        return

    print(f"--- Step 4: Saving card ---")
    try:
        path = await save_card(username, html)
        print(f"Card saved to: {path}")
    except Exception as e:
        print(f"Save tool failed with exception: {e}")
        return

    print("\n--- Test Results ---")
    print(f"User: {username}")
    print(f"Developer Vibe: {analysis.get('developer_vibe')}")
    print(f"Card Theme: {analysis.get('card_theme')}")

if __name__ == "__main__":
    asyncio.run(test_end_to_end())
