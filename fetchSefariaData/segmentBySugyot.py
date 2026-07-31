import os
import json
import csv
import re

# --- CONFIGURATION ---
SUGYOT_DIR = "H:/barilan/ShasProject/fetchSefariaData/sugyot_shas_csv"     # Path to CSV folder
JSON_DIR = "H:/barilan/ShasProject/fetchSefariaData/json_shas"         # Path to text JSON folder
OUTPUT_DIR = "H:/barilan/ShasProject/fetchSefariaData/sugyot_shas_json"      # Path to save results
# ---------------------

os.makedirs(OUTPUT_DIR, exist_ok=True)

def parse_ref_range(ref_str):
    """
    Parses a reference range like 'Berakhot 2a:1-2b:3' or a single ref like 'Berakhot 2a:1'.
    Returns (start_daf, start_seg, end_daf, end_seg).
    """
    # Remove tractate name, keep only the coordinates (e.g., '2a:1-2b:3')
    coords = ref_str
    while not coords or not coords[0].isdigit():
        parts = coords.strip().split(" ")
        coords = " ".join(parts[1:]) if len(parts) > 1 else parts[0]
    
    if "-" in coords:
        start_part, end_part = coords.split("-")
        
        # Parse start
        s_daf, s_seg = start_part.split(":")
        
        # Parse end (handles shorthand like '2a:1-5' where end daf is omitted)
        if ":" in end_part:
            e_daf, e_seg = end_part.split(":")
        else:
            e_daf = s_daf
            e_seg = end_part
            
        return s_daf, int(s_seg), e_daf, int(e_seg)
    else:
        # Single segment case
        daf, seg = coords.split(":")
        return daf, int(seg), daf, int(seg)

def daf_to_numeric(daf_str):
    """Converts a daf string like '2a' or '10b' into a sortable number/tuple."""
    num = int(re.search(r'\d+', daf_str).group())
    side = 1 if 'a' in daf_str else 2
    return (num, side)

def generate_daf_list(start_daf, end_daf):
    """Generates all daf strings between start and end sequentially (e.g., 2a, 2b, 3a)."""
    s_num, s_side = daf_to_numeric(start_daf)
    e_num, e_side = daf_to_numeric(end_daf)
    
    dafs = []
    curr_num, curr_side = s_num, s_side
    
    while (curr_num, curr_side) <= (e_num, e_side):
        side_char = 'a' if curr_side == 1 else 'b'
        dafs.append(f"{curr_num}{side_char}")
        
        if curr_side == 1:
            curr_side = 2
        else:
            curr_num += 1
            curr_side = 1
            
    return dafs

def flatten_sefaria_json(text_data):
    """
    Flattens Sefaria's nested list JSON structure into a flat dict.
    Key: '2a:1', Value: Text string.
    Note: Sefaria structure varies. Usually it is text[daf_index][segment_index].
    """
    flat_text = {}
    
    # Sefaria's export JSON stores text array under 'text' key
    if 'text' not in text_data:
        return flat_text
        
    text_array = text_data['text']
    
    # Loop over sections (Dafim). Sefaria starts Talmud at Daf 2a (index 0)
    for daf_idx, daf_content in enumerate(text_array):
        # Calculate actual daf string from index
        total_sides = daf_idx + 2
        daf_num = total_sides // 2
        daf_side = 'a' if total_sides % 2 == 0 else 'b'
        daf_str = f"{daf_num}{daf_side}"
        
        if isinstance(daf_content, list):
            for seg_idx, segment_text in enumerate(daf_content):
                seg_num = seg_idx + 1
                flat_text[f"{daf_str}:{seg_num}"] = segment_text
        elif isinstance(daf_content, str):
            flat_text[f"{daf_str}:1"] = daf_content
            
    return flat_text

def chunk_by_sugya(masechet_name, csv_path, json_path):
    # Load and flatten the raw text data
    with open(json_path, 'r', encoding='utf-8') as j_file:
        raw_json = json.load(j_file)
        
    flat_text = flatten_sefaria_json(raw_json)
    sugyot_output = []
    
    # Read the mapping CSV
    with open(csv_path, 'r', encoding='utf-8') as c_file:
        reader = csv.DictReader(c_file)
        
        for row in reader:
            ref_str = row.get('ref') or row.get('text_title') # Depending on CSV version
            if not ref_str:
                continue
                
            try:
                s_daf, s_seg, e_daf, e_seg = parse_ref_range(ref_str)
                dafs_in_range = generate_daf_list(s_daf, e_daf)
                
                text = []
                
                # Gather all segments belonging to this specific sugya range
                for daf in dafs_in_range:
                    # Determine segment boundaries on this page
                    start_loop = s_seg if daf == s_daf else 1
                    
                    # Look ahead to see how many segments exist on this daf in our text
                    # We look up until we hit a missing index or reach end_seg boundary
                    curr_seg = start_loop
                    while True:
                        if daf == e_daf and curr_seg > e_seg:
                            break
                            
                        lookup_key = f"{daf}:{curr_seg}"
                        if lookup_key in flat_text:
                            text.append(flat_text[lookup_key])
                            curr_seg += 1
                        else:
                            # If it's intermediate page, break when segments run out
                            break
                
                
                # Append structured sugya metadata to final list
                sugyot_output.append({
                    "sugya_index": len(sugyot_output) + 1,
                    "range": ref_str,
                    "type": row.get('type', 'Unknown'),
                    "text": text
                })
                
            except Exception as e:
                print(f"Error parsing row {ref_str} in {masechet_name}: {e}")
                
    # Save the rearranged text array
    output_file = os.path.join(OUTPUT_DIR, f"{masechet_name}_sugyot.json")
    with open(output_file, 'w', encoding='utf-8') as out_f:
        json.dump(sugyot_output, out_f, ensure_ascii=False, indent=2)
    print(f"✅ Successfully created: {output_file}")

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    # Scan CSV folder and match with JSON folder
    for csv_file in os.listdir(SUGYOT_DIR):
        if csv_file.endswith(".csv"):
            masechet = csv_file.replace(".csv", "")
            
            # Find a corresponding text JSON file matching this tractate name
            json_file = f"{masechet}_Hebrew.json" # Change pattern if yours are named differently
            
            csv_path = os.path.join(SUGYOT_DIR, csv_file)
            json_path = os.path.join(JSON_DIR, json_file)
            
            if os.path.exists(json_path):
                print(f"Processing structural mapping for {masechet}...")
                chunk_by_sugya(masechet, csv_path, json_path)
            else:
                print(f"⚠️ Warning: Missing source text file for {json_file}")
