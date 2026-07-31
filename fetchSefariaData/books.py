import os
import json
import urllib.parse
import requests

# --- CONFIGURATION ---
# Use "." if the script is in the same folder as your JSON files
INPUT_FOLDER = "." 
# The folder where downloaded texts will be saved
OUTPUT_FOLDER = "./downloaded_texts" 
# Choose format: 'txt_url' or 'json_url'
FORMAT_KEY = "json_url" 
# ---------------------

FILE_EXTENSION = ".txt" if FORMAT_KEY == "txt_url" else ".json"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def process_json_files():
    # Loop through every file in the specified input directory
    for filename in os.listdir(INPUT_FOLDER):
        if filename.endswith(".json"):
            file_path = os.path.join(INPUT_FOLDER, filename)
            
            try:
                # Load the individual JSON file
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                # Verify the required keys exist in the file
                if FORMAT_KEY in data and "title" in data and "language" in data:
                    title = data["title"]
                    lang = data["language"]
                    raw_url = data[FORMAT_KEY]
                    
                    # Safely encode spaces and special characters for the URL
                    clean_url = urllib.parse.quote(raw_url, safe=":/")
                    
                    # Create a safe local name for the downloaded text
                    safe_title = "".join(c for c in title if c.isalnum() or c in (" ", "_", "-")).strip()
                    save_filename = f"{safe_title}_{lang}{FILE_EXTENSION}"
                    save_path = os.path.join(OUTPUT_FOLDER, save_filename)
                    
                    print(f"Downloading: {title} ({lang})...")
                    
                    # Download the actual text content
                    response = requests.get(clean_url)
                    response.raise_for_status()
                    
                    # Save the text content to the output folder
                    with open(save_path, "w", encoding="utf-8") as out_file:
                        out_file.write(response.text)
                        
                    print(f" Saved to {save_path}")
                else:
                    print(f"⚠️ Skipping {filename}: Missing '{FORMAT_KEY}', 'title', or 'language' keys.")
                    
            except json.JSONDecodeError:
                print(f"❌ Error: {filename} is not a valid JSON file.")
            except Exception as e:
                print(f"❌ Failed processing {filename}: {e}")

if __name__ == "__main__":
    process_json_files()
