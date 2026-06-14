import os
import requests
import json
import re
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# --- Configuration ---
# Fetch credentials from the environment
API_KEY = os.getenv("MONDAY_API_KEY")
BOARD_ID = os.getenv("MONDAY_BOARD_ID") 

# Check to ensure the variables actually loaded
if not API_KEY or not BOARD_ID:
    print("Error: Missing MONDAY_API_KEY or MONDAY_BOARD_ID in the .env file.")
    exit(1)

# The convention to look for
TARGET_PREFIX = "Fysio Camp Skovdalen"
# The base phrase to remove when naming the file
BASE_PHRASE = "Fysio Camp"

# --- API Setup ---
API_URL = "https://api.monday.com/v2"
HEADERS = {
    "Authorization": API_KEY,
    "API-Version": "2024-01",
    "Content-Type": "application/json"
}

# GraphQL query to get all groups for a specific board
QUERY = """
query ($boardId: [ID!]) {
  boards(ids: $boardId) {
    groups {
      title
    }
  }
}
"""

def clean_string(text):
    """Removes commas, quotes, and leading/trailing whitespace."""
    cleaned = re.sub(r'[,;\'"]', '', text)
    return cleaned.strip()

def main():
    variables = {"boardId": [BOARD_ID]}
    payload = {
        "query": QUERY,
        "variables": variables
    }

    print(f"Fetching groups from board {BOARD_ID}...")
    response = requests.post(API_URL, headers=HEADERS, json=payload)

    if response.status_code != 200:
        print(f"Error: API request failed with status code {response.status_code}")
        print(response.text)
        return

    data = response.json()
    
    if "errors" in data:
        print("Error in GraphQL Query:")
        print(json.dumps(data["errors"], indent=2))
        return

    try:
        groups = data["data"]["boards"][0]["groups"]
    except (KeyError, IndexError):
        print("Could not find any groups for this board. Please check the BOARD_ID.")
        return

    matching_groups = []
    
    for group in groups:
        title = group.get("title", "")
        if title.startswith(TARGET_PREFIX):
            cleaned_title = clean_string(title)
            matching_groups.append(cleaned_title)

    if not matching_groups:
        print(f"No groups found starting with '{TARGET_PREFIX}'.")
        return

    # Generate filename dynamically
    location_name = TARGET_PREFIX.replace(BASE_PHRASE, "").strip()
    filename = f"{location_name}.txt"

    # Write to text file
    with open(filename, "w", encoding="utf-8") as file:
        for group_name in matching_groups:
            file.write(group_name + "\n")

    print(f"Success! Found {len(matching_groups)} matching groups.")
    print(f"Saved cleanly to '{filename}'.")

if __name__ == "__main__":
    main()