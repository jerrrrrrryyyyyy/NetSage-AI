import os
import time
import pandas as pd
from ai_engine import run_diagnosis

# 1. Ensure the data folder exists
os.makedirs("data", exist_ok=True)

# 2. Load the Dataset
print("Loading dataset...")
df = pd.read_csv("data/cases_final.csv", engine="python", on_bad_lines="skip")

# 3. Setup a list to store our results
results = []

print(f"Starting AI diagnosis for {len(df)} cases...\n")

# 4. Loop through each row in the CSV
for index, row in df.iterrows():
    case_id = row['case_id']
    print(f"Diagnosing Case {case_id}...", end=" ")
    
    # Call our centralized AI Engine (handles prompt loading, API, and category extraction)
    ai_diagnosis = run_diagnosis(
        symptom=str(row['symptom']),
        topology_note=str(row['topology_note']),
        show_command_outputs=str(row['show_command_output'])
    )
    
    # Check if the engine returned an error
    if "error" in ai_diagnosis:
        print(f"Failed! Error: {ai_diagnosis['error']}")
        # Use a fallback dictionary so the CSV columns stay consistent
        ai_diagnosis = {
            "root_cause": "API Error",
            "confidence": "Low",
            "evidence_quoted": str(ai_diagnosis['error']),
            "next_command": "N/A",
            "fix_steps": "Rerun script."
        }
    else:
        print("Success!")
    
    # Add the AI's answer to our results list
    results.append(ai_diagnosis)
    
    # Pause for half a second to prevent hitting Groq rate limits
    time.sleep(0.5)

# 5. Merge the AI results back into the original DataFrame
print("\nMerging results...")
results_df = pd.DataFrame(results)
final_df = pd.concat([df, results_df], axis=1)

# 6. Save the combined data to a new CSV file
final_df.to_csv("data/ai_results.csv", index=False, encoding='utf-8')

print("\n✅ Pipeline Complete! Results saved to: data/ai_results.csv")