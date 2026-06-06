import json
import requests

API_URL = "http://localhost:8000/ask"

def evaluate():
    with open("eval/questions.json") as f:
        questions = json.load(f)
    
    passed = 0
    total = len(questions)
    
    for q in questions:
        response = requests.post(API_URL, json={"question": q["question"]})
        result = response.json()
        answer = result["answer"].lower()
        
        keywords_found = [kw for kw in q["expected_keywords"] if kw.lower() in answer]
        success = len(keywords_found) >= 2
        
        print(f"\nQ{q['id']}: {q['question']}")
        print(f"Answer: {answer[:150]}...")
        print(f"Keywords found: {keywords_found}")
        print(f"Result: {'PASS' if success else 'FAIL'}")
        
        if success:
            passed += 1
    
    print(f"\n--- Score: {passed}/{total} questions passed ---")

if __name__ == "__main__":
    evaluate()