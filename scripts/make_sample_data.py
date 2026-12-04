"""Generate made-up sample data in the same shape as a real grades file.

Everything here is fictional: labels are "Student 01", "Student 02", and so on,
and the comments are generic. No real student, exam or rubric is used.

Usage:
    python scripts/make_sample_data.py
"""

import json
import os
import random

random.seed(26)

STUDENT_COUNT = 69

QUESTIONS = {  # question -> points available (sums to 100)
    "Question1": 15,
    "Question2": 15,
    "Question3": 20,
    "Question4": 20,
    "Question5": 15,
    "Question6": 15,
}

COMMENTS = {
    "full": ["Correct and clearly written.", "Full marks. Clean solution.", "Complete answer."],
    "partial": [
        "Right idea, but a step is missing.",
        "Logic is mostly correct with a small mistake.",
        "Good start. Check the loop bounds.",
    ],
    "low": [
        "Review this topic and try a smaller example first.",
        "Key concept missing. See the course notes.",
        "Attempted, but the approach does not solve the problem.",
    ],
}


def make_student(index: int) -> dict:
    ability = random.uniform(0.45, 1.0)
    exam: dict = {}
    for question, points in QUESTIONS.items():
        ratio = min(1.0, max(0.0, random.gauss(ability, 0.2)))
        score = round(points * ratio * 2) / 2  # nearest half point
        exam[question] = score
        tier = "full" if score >= points * 0.9 else "partial" if score >= points * 0.5 else "low"
        exam[f"{question}_Comment"] = random.choice(COMMENTS[tier])
    return {"Name": f"Student {index:02d}", "Exam": exam}


def main() -> None:
    entries = [{"MaxScore": 100, "QuestionMax": QUESTIONS}] + [make_student(i) for i in range(1, STUDENT_COUNT + 1)]
    data = {"SAMPLE_COURSE": {"exam1": entries}}
    os.makedirs("data", exist_ok=True)
    with open("data/sample_grades.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    print("wrote data/sample_grades.json")


if __name__ == "__main__":
    main()
