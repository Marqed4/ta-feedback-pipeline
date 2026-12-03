"""Build feedback prompts from grades data and (optionally) draft feedback
with a locally hosted language model.

By default this is a dry run: it only writes one prompt file per student.
Pass --endpoint to send the prompts to a model server running on THIS machine
(any OpenAI-compatible /v1/chat/completions API, for example a local Ollama or
llama.cpp server). Non-local endpoints are refused on purpose, so student data
cannot leave the computer.

Every output file is marked as a DRAFT. A person reads and edits each one
before anything is sent to a student.

Usage:
    python src/generate_feedback.py data/sample_grades.json
    python src/generate_feedback.py data/sample_grades.json \
        --endpoint http://localhost:11434/v1/chat/completions --model qwen3.5
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from urllib.parse import urlparse

from get_exam_data import GetExamData

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def require_local(endpoint: str) -> None:
    host = urlparse(endpoint).hostname
    if host not in LOCAL_HOSTS:
        sys.exit(f"Refusing to send student data to non-local host: {host}")


def question_lines(exam: dict, question_max: dict[str, float]) -> str:
    lines = []
    for key, value in exam.items():
        if key.endswith("_Comment") or not isinstance(value, (int, float)):
            continue
        comment = exam.get(f"{key}_Comment", "").strip() or "(no comment)"
        out_of = question_max.get(key, "?")
        lines.append(f"- {key}: {value}/{out_of}. Grader comment: {comment}")
    return "\n".join(lines)


def build_prompt(instructions: str, template: str, student: dict, summary: dict,
                 question_max: dict[str, float], class_stats: dict) -> str:
    return (
        f"{instructions.strip()}\n\n"
        f"## Output template\n\n{template.strip()}\n\n"
        f"## This student's results\n\n"
        f"Student label: {student['Name']}\n"
        f"Total: {summary['TotalScore']}/{summary['MaxScore']} "
        f"({summary['Average']}%, {summary['LetterGrade']})\n"
        f"Class median: {class_stats['Median']}%\n\n"
        f"{question_lines(student['Exam'], question_max)}\n"
    )


def call_local_model(endpoint: str, model: str, prompt: str) -> str:
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}
    ).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


def main() -> None:
    p = argparse.ArgumentParser(description="Draft student feedback from exam data.")
    p.add_argument("grades")
    p.add_argument("--instructions", default="templates/feedback_prompt.md")
    p.add_argument("--template", default="templates/feedback_template.md")
    p.add_argument("--outdir", default="out")
    p.add_argument("--endpoint", help="local OpenAI-compatible chat completions URL")
    p.add_argument("--model", default="local-model")
    args = p.parse_args()

    if args.endpoint:
        require_local(args.endpoint)

    instructions = open(args.instructions, encoding="utf-8").read()
    template = open(args.template, encoding="utf-8").read()

    raw = json.load(open(args.grades, encoding="utf-8"))
    report = GetExamData(args.grades).generate_report()

    os.makedirs(os.path.join(args.outdir, "prompts"), exist_ok=True)
    os.makedirs(os.path.join(args.outdir, "feedback"), exist_ok=True)

    for class_name, exams in raw.items():
        for exam_name, entries in exams.items():
            rep = report[class_name][exam_name]
            question_max = {q: s["OutOf"] for q, s in rep["QuestionStats"].items()}
            summaries = {s["Name"]: s for s in rep["Students"]}

            for student in entries[1:]:
                prompt = build_prompt(instructions, template, student,
                                      summaries[student["Name"]], question_max, rep["ExamStats"])
                slug = student["Name"].lower().replace(" ", "_")
                with open(os.path.join(args.outdir, "prompts", f"{slug}.md"), "w", encoding="utf-8") as f:
                    f.write(prompt)

                if args.endpoint:
                    draft = call_local_model(args.endpoint, args.model, prompt)
                    with open(os.path.join(args.outdir, "feedback", f"{slug}.md"), "w", encoding="utf-8") as f:
                        f.write("<!-- DRAFT: review and edit before sending to the student -->\n\n" + draft)

    mode = "prompts and drafts" if args.endpoint else "prompts only (dry run)"
    print(f"[generate_feedback] wrote {mode} to {args.outdir}/")


if __name__ == "__main__":
    main()
