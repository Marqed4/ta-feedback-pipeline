# Feedback Pipeline for Teaching Assistant

A Python pipeline that turns exam scores and grader notes into feedback drafts
for a teaching assistant to review, using a language model running locally.

## Layout of the project

```
src/                 get_exam_data.py, generate_feedback.py
templates/           prompt rules and feedback template
data/                sample_grades.json (made-up)
docs/                schema.md
scripts/             make_sample_data.py
```

## Usage

Works with Python 3.10 and above. No third-party dependencies are required.

```bash
# 1. Create sample data (included, but can be regenerated)
python scripts/make_sample_data.py

# 2. Create a summary report
python src/get_exam_data.py data/sample_grades.json -o out/grades_report.json

# 3. Dry run: creates prompts for each student; no model needed
python src/generate_feedback.py data/sample_grades.json

# 4. (Optional) Generate feedback with a local model
python src/generate_feedback.py data/sample_grades.json \
    --endpoint http://localhost:11434/v1/chat/completions --model <your-local-model>
```

Prompts will be saved in `out/prompts/`, and feedback drafts will be in
`out/feedback/`.

A simple Python pipeline that turns exam results and grader notes into
personalized feedback drafts for each student. It uses a local language model.
I originally made it while working as a TA for Intro Java at Brooklyn College
(Fall 2026). This is a clean rebuild using made-up data.

Names are "Student NN," and all scores and notes are made up. The actual exam,
rubric, and solution are not included.

There is no real student data in this repository.

## Reasons to create it

Each student deserves more than a number after an exam. Writing personalized
feedback for each and every student takes a lot of time, and a generic message
won't help anybody. This pipeline does the repetitive work for you: it extracts
each student's scores and grader notes, generates a prompt, and asks a local
model for a draft. Then a human revises the draft.

## How it works

```
grades.json  ->  get_exam_data.py  ->  report (stats, letter grades, question averages)
     |                                         |
     +------------> generate_feedback.py <-----+
                          |
         templates/feedback_prompt.md   (rules for the model)
         templates/feedback_template.md (template for the note)
                          |
                  local model server (localhost only)
                          |
                 out/feedback/*.md   (DRAFTS, reviewed by a person)
```

### Extracting the scores

`src/get_exam_data.py` reads the grades JSON file and prepares a report:
mean and median, letter grades for each student according to the syllabus,
and average scores for questions.

### Creating prompts

`src/generate_feedback.py` processes each student's scores and grader notes,
along with the class median, prompt rules, and feedback template.

It sends prompts to the model server located on the same computer. The script
refuses any endpoint other than `localhost`, `127.0.0.1`, or `::1` in order to
keep the data local.

### Reviewing the drafts

Each generated feedback draft starts with a "DRAFT" marker. It will not be
shown to the student until a human reviews and revises it.

## Data format

The grades file is a simple JSON structure: course name, exam name, and then a
list. The first entry in the list contains the maximum possible score and the
points available on each question, and the rest are individual students. Every
student entry contains a name and an `Exam` object with scores and `_Comment`
fields.

Check [docs/schema.md](docs/schema.md) for the detailed description.

## Privacy by design

No real data enters this repository. `.gitignore` keeps grade files, YAML
files, archives, exam folders, and answer keys out of version control. Models
run locally, and the script refuses non-local endpoints. Prompts instruct the
model to use only the provided scores and notes: do not compare students or
predict grades. The result is a "draft" for someone to review.

## Limitations

Language models may phrase things awkwardly or miss some nuances, which is why
each draft needs a human reviewer. The quality of the feedback depends on the
quality of the grader's notes. Only the JSON input format is supported.

## License

MIT. See [LICENSE](LICENSE).

## Local models

In the original project, the model worked via Hermes, the program that runs
the model and its tooling, and Qwen 3.5 created the drafts. This code works
with any server implementing the OpenAI-style chat completions API on
localhost. Use whichever local model you wish.

## Co-author

Qwen 3.5B is credited as co-author for the drafting work in the original project.
