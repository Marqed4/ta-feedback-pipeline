"""Turn raw per-student exam scores into a summary report.

Input : a grades JSON file (see docs/schema.md)
Output: a report JSON with exam statistics, per-student results and
        per-question averages.

Usage:
    python src/get_exam_data.py data/sample_grades.json -o out/grades_report.json
"""

from __future__ import annotations

import argparse
import json
import os
from enum import Enum
from statistics import mean, median
from typing import Any

# Letter grade scale from the course syllabus: (minimum percent, letter, GPA points).
LETTER_GRADE_SCALE: list[tuple[float, str, float]] = [
    (93, "A", 4.0),
    (90, "A-", 3.7),
    (87, "B+", 3.3),
    (83, "B", 3.0),
    (80, "B-", 2.7),
    (77, "C+", 2.3),
    (73, "C", 2.0),
    (70, "C-", 1.7),
    (67, "D+", 1.3),
    (63, "D", 1.0),
    (60, "D-", 0.7),
    (0, "F", 0.0),
]


class FileType(Enum):
    """File formats the loader is meant to support. Only JSON is implemented."""

    JSON = "json"
    TEXT = "txt"
    YAML = "yml"
    CSV = "csv"


class GetExamData:
    def __init__(self, filepath: str, max_score: float = 100):
        self.filepath = filepath
        self.max_score = max_score
        self.data: dict[str, Any] | None = None

    def _load_json(self) -> dict[str, Any]:
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(self.filepath)
        with open(self.filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def letter_and_gpa(percent: float) -> tuple[str, float]:
        for threshold, letter, gpa in LETTER_GRADE_SCALE:
            if percent >= threshold:
                return letter, gpa
        return "F", 0.0

    def _score_report(self, exam_entries: list[dict[str, Any]]) -> dict[str, Any]:
        # The first entry holds exam-level settings. Every later entry is a student.
        max_score = exam_entries[0].get("MaxScore", self.max_score)
        declared_max = exam_entries[0].get("QuestionMax", {})
        student_entries = exam_entries[1:]

        question_scores: dict[str, list[float]] = {}
        students_report: list[dict[str, Any]] = []

        for student in student_entries:
            label = student.get("Name", "Unknown")
            exam = student.get("Exam", {})

            # Keep numeric scores and skip the *_Comment text fields.
            scores = {
                key: value
                for key, value in exam.items()
                if not key.endswith("_Comment") and isinstance(value, (int, float))
            }
            for question, score in scores.items():
                question_scores.setdefault(question, []).append(score)

            total = sum(scores.values())
            percent = (total / max_score) * 100 if max_score else 0
            letter, gpa = self.letter_and_gpa(percent)

            students_report.append(
                {
                    "Name": label,
                    "TotalScore": total,
                    "MaxScore": max_score,
                    "Average": round(percent, 2),
                    "LetterGrade": letter,
                    "GPA": gpa,
                }
            )

        missing = [q for q in question_scores if q not in declared_max]
        if missing:
            raise ValueError(f"QuestionMax is missing a value for: {', '.join(missing)}")

        question_stats = {
            question: {"AverageScore": round(mean(values), 2), "OutOf": declared_max[question]}
            for question, values in question_scores.items()
        }

        percents = [s["Average"] for s in students_report]
        exam_stats = {
            "Mean": round(mean(percents), 2) if percents else 0,
            "Median": round(median(percents), 2) if percents else 0,
            "OutOf": 100,
        }

        return {
            "MaxScore": max_score,
            "ExamStats": exam_stats,
            "Students": students_report,
            "QuestionStats": question_stats,
        }

    def generate_report(self) -> dict[str, Any]:
        self.data = self._load_json()
        return {
            class_name: {
                exam_name: self._score_report(entries)
                for exam_name, entries in exams.items()
            }
            for class_name, exams in self.data.items()
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an exam summary report.")
    parser.add_argument("grades", help="path to the grades JSON file")
    parser.add_argument("-o", "--output", default="out/grades_report.json")
    parser.add_argument("--max-score", type=float, default=100)
    args = parser.parse_args()

    report = GetExamData(args.grades, max_score=args.max_score).generate_report()

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    print(f"[get_exam_data] report written to {args.output}")


if __name__ == "__main__":
    main()
