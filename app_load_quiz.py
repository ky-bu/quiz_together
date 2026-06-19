import os
import csv


# --- PROCEDURE TO READ THE CSV ---
def load_quiz_from_csv(file_name="quiz_questions.tsv"):
    quiz_data = []
    
    # Safety fallback: If the file doesn't exist yet, load a default question so the app doesn't crash
    if not os.path.exists(file_name):
        print(f"⚠️ Warning: {file_name} not found! Loading emergency default question.")
        return [{
            "question": "Default: Is the quiz CSV file missing?",
            "choices": {"A": "Yes", "B": "No", "C": "Maybe", "D": "Checking"},
            "correct": "A"
        }]

    with open(file_name, mode='r', encoding='utf-8-sig') as file:
        # DictReader automatically maps rows based on the headers in the first line
        csv_reader = csv.DictReader(file, delimiter='\t')
        
        for row in csv_reader:
            # Map the CSV columns to match your exact dictionary schema
            question_item = {
                "question": row["Question"].strip(),
                "choices": {
                    "A": row["Option A"].strip(),
                    "B": row["Option B"].strip(),
                    "C": row["Option C"].strip(),
                    "D": row["Option D"].strip()
                },
                "correct": row["Correct Answer"].strip().upper() # Force uppercase just in case
            }
            quiz_data.append(question_item)
            
    print(f"✅ Successfully loaded {len(quiz_data)} questions from {file_name}!")
    return quiz_data


# --- DYNAMICALLY INITIALIZE QUIZ ---
#QUIZ = load_quiz_from_csv()
