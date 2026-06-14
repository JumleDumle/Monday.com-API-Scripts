## **Overview**

This Python script connects to the Monday.com API using GraphQL to fetch all group titles from a specified board. It parses these group titles against a predefined list of locations and camp types, extracting structured data (Camp Type, Location, Days, and Time). Finally, it exports the matched data into a heavily formatted, easy-to-read CSV file.

---

## **Prerequisites & Setup**

### **1. Required Libraries**

Ensure you have the required external Python libraries installed. You can install them via pip:

```bash
pip install requests python-dotenv

```

### **2. Environment Variables (`.env`)**

The script requires a `.env` file in the same directory as the script to authenticate with Monday.com.
Create a file named `.env` and add the following:

```env
MONDAY_API_KEY=your_api_key_here
MONDAY_BOARD_ID=your_board_id_here

```

### **3. Input File (`Names.txt`)**

The script requires a text file named `Names.txt` (or `names.txt`) in the root directory. This file must contain a list of valid target prefixes (e.g., combinations of Camp Types and Locations) with one entry per line. The script uses this to identify and match incoming Monday.com group titles.

---

## **How It Works (Workflow)**

1. **Initialization:** Loads credentials from the `.env` file and reads target prefixes from `Names.txt`.
2. **Data Fetching:** Sends a GraphQL query to the Monday.com API (`v2`, using the `2024-01` version) to fetch all `groups` for the specified `BOARD_ID`.
3. **Normalization:** Scrubs the fetched group titles to remove erratic spacing, rogue punctuation, and weird Unicode characters (like non-breaking spaces).
4. **Parsing:** Slices each title to extract:
* **Camp Type:** Checks against `["Fysio Camp", "Barsels Camp", "Weekend Warrior"]`.
* **Location:** Deduced by subtracting the Camp Type from the matched prefix.
* **Time:** Extracted using Regex to catch formats like `08:00-09:00` or `08.00 - 09.00`.
* **Days:** Whatever is left over after stripping out the prefix and the time.


5. **Export:** Generates `Camp_Groups_Export.csv` using a semicolon (`;`) delimiter, which is optimized for European Excel formats.

---

## **Function Breakdown**

### `normalize_string(text)`

A utility function designed to standardize strings for accurate comparison.

* **Actions:** Removes commas, semicolons, and quotes. Normalizes Unicode characters using `NFKC` (fixing invisible spacing issues), and compresses multiple consecutive spaces into a single space.

### `parse_group_title(title, target_prefixes)`

The core extraction engine for the script.

* **Arguments:** Takes the raw group `title` and the list of `target_prefixes` loaded from the text file.
* **Logic:** * Checks if the normalized title starts with any known prefix (case-insensitive).
* If it matches, it assigns the Camp Type and Location.
* Uses the Regex pattern `\d{2}[:.]\d{2}\s*[-–]\s*\d{2}[:.]\d{2}` to flexibly find timestamps.
* Extracts the "Days" by taking the remaining text and stripping out trailing/leading hyphens and spaces.


* **Returns:** A dictionary containing the parsed fields or `None` if the group doesn't match the `Names.txt` list.

### `main()`

The orchestrator of the script.

* Handles the fallback logic for the `Names.txt` file (checking for lowercase).
* Manages the HTTP POST request to Monday.com and includes error handling for bad status codes or GraphQL errors.
* Loops through the data, separates matched vs. unmatched groups, and uses the `csv.DictWriter` to generate the final CSV.
* Prints a helpful debugging summary to the console, listing how many groups were parsed and offering examples of groups that were skipped.

---

## **Output**

Upon a successful run, the script creates:

* **`Camp_Groups_Export.csv`**: A CSV file with the headers: `Camp Type`, `Location`, `Days`, `Time`, and `Original Title`.
* **Console Logs**: Status updates indicating the number of locations loaded, groups fetched, successful exports, and warnings for unmatched titles.