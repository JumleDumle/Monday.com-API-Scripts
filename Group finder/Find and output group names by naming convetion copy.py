import os
import requests
import json
import re
import csv
import unicodedata
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# --- Configuration ---
API_KEY = os.getenv("MONDAY_API_KEY")
BOARD_ID = os.getenv("MONDAY_BOARD_ID") 

if not API_KEY or not BOARD_ID:
    print("Error: Missing MONDAY_API_KEY or MONDAY_BOARD_ID in the .env file.")
    exit(1)

# API Setup
API_URL = "https://api.monday.com/v2"
HEADERS = {
    "Authorization": API_KEY,
    "API-Version": "2024-01",
    "Content-Type": "application/json"
}

# Base phrases to identify the type of camp
CAMP_TYPES = ["Fysio Camp", "Barsels Camp", "Weekend Warrior"]

# GraphQL query to get ALL groups for a specific board
QUERY = """
query ($boardId: [ID!]) {
  boards(ids: $boardId) {
    groups {
      title
    }
  }
}
"""

def normalize_string(text):
    """
    Strips quotes, normalizes weird unicode characters, 
    and reduces double spaces to a single space to guarantee matching.
    """
    # Remove literal quotes or commas that might be in the text file or Monday title
    text = re.sub(r'[,;\'"]', '', text)
    # Normalize unicode (fixes non-breaking spaces \xa0, combining chars, etc.)
    text = unicodedata.normalize('NFKC', text)
    # Replace multiple spaces with a single space
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def parse_group_title(title, target_prefixes):
    """
    Slices the original title into Camp Type, Location, Days, and Time.
    Built to be extremely forgiving with spacing, casing, and hidden characters.
    """
    clean_title = normalize_string(title)
    matched_prefix = ""
    camp_type = "Andet"
    location = "Ukendt"

    # 1. Bulletproof Match: Case-insensitive check
    for prefix in target_prefixes:
        if clean_title.lower().startswith(prefix.lower()):
            matched_prefix = prefix
            break

    if not matched_prefix:
        return None # Skip groups that don't match our list

    # 2. Extract Camp Type and Location
    for ct in CAMP_TYPES:
        if matched_prefix.lower().startswith(ct.lower()):
            camp_type = ct
            # Case-insensitive replace to extract location
            location_pattern = re.compile(re.escape(ct), re.IGNORECASE)
            location = location_pattern.sub("", matched_prefix).strip()
            break

    # 3. Extract Time using flexible Regex (handles 08:00 and 08.00, plus different dashes)
    time_pattern = r'\d{2}[:.]\d{2}\s*[-–]\s*\d{2}[:.]\d{2}'
    time_match = re.search(time_pattern, clean_title)
    time_str = time_match.group(0) if time_match else ""

    # 4. Extract Days (Everything left between the prefix and the time)
    # We use the length of the matched prefix against the normalized title
    remaining_text = clean_title[len(matched_prefix):]
    if time_str:
        remaining_text = remaining_text.replace(time_str, "")

    # Clean up the days string (strip hyphens, commas, and excess whitespace)
    days_str = re.sub(r'^[-\s,]+', '', remaining_text) # Remove leading formatting
    days_str = re.sub(r'[-\s,]+$', '', days_str)       # Remove trailing formatting
    days_str = days_str.strip()

    return {
        "Camp Type": camp_type,
        "Location": location,
        "Days": days_str,
        "Time": time_str,
        "Original Title": title.strip() # Keep original for reference in CSV
    }

def main():
    # 1. Read locations/prefixes from Names.txt robustly
    names_file = "Names.txt"
    if not os.path.exists(names_file):
        # Fallback check for lowercase names.txt just in case
        if os.path.exists("names.txt"):
            names_file = "names.txt"
        else:
            print(f"Error: Could not find 'Names.txt' or 'names.txt'. Make sure it is in the same directory.")
            return

    # Use .read().splitlines() to handle ANY type of line breaks (Mac/Win/Linux)
    with open(names_file, "r", encoding="utf-8-sig") as f:
        raw_lines = f.read().splitlines()
        target_prefixes = [normalize_string(line) for line in raw_lines if line.strip()]
        
    print(f"Loaded {len(target_prefixes)} target locations from {names_file}.")
    if len(target_prefixes) == 0:
        print("Warning: Names.txt appears to be empty or unreadable. Please check the file.")
        return

    # 2. Fetch all groups from Monday.com
    variables = {"boardId": [BOARD_ID]}
    payload = {"query": QUERY, "variables": variables}

    print(f"Fetching groups from Monday.com board {BOARD_ID}...")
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
        all_groups = data["data"]["boards"][0]["groups"]
    except (KeyError, IndexError, TypeError):
        print("Could not find any groups for this board. Please check your BOARD_ID.")
        return

    print(f"Fetched {len(all_groups)} groups in total. Parsing data...\n")

    # 3. Process the data
    parsed_data = []
    unmatched_groups = []
    
    for group in all_groups:
        title = group.get("title", "")
        parsed_row = parse_group_title(title, target_prefixes)
        if parsed_row:
            parsed_data.append(parsed_row)
        else:
            unmatched_groups.append(title.strip())

    # 4. Export to CSV
    if parsed_data:
        csv_filename = "Camp_Groups_Export.csv"
        csv_headers = ["Camp Type", "Location", "Days", "Time", "Original Title"]
        
        with open(csv_filename, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=csv_headers, delimiter=';')
            writer.writeheader()
            writer.writerows(parsed_data)
        
        print(f"Success! Exported {len(parsed_data)} matching groups to '{csv_filename}'.")
    else:
        print("Done. Still no matching groups found based on Names.txt.")

    # 5. Output Debugging Info
    if unmatched_groups:
        print(f"\nNote: {len(unmatched_groups)} groups did not match the names in {names_file}.")
        print("Here are a few examples of skipped groups:")
        for u in unmatched_groups[:5]:
            print(f" - '{u}'")

if __name__ == "__main__":
    main()