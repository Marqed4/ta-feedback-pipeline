# Data schema

## Input: grades file

```json
{
  "COURSE_NAME": {
    "exam1": [
      { "MaxScore": 100, "QuestionMax": { "Question1": 15, "Question2": 15 } },
      {
        "Name": "Student 01",
        "Exam": {
          "Question1": 14.5,
          "Question1_Comment": "Right idea, but a step is missing.",
          "Question2": 15,
          "Question2_Comment": "Correct and clearly written."
        }
      }
    ]
  }
}
```

| Level | Field | Type | Meaning |
|-------|-------|------|---------|
| top | course name | object key | One entry per course |
| course | exam name | object key | One list per exam |
| exam list | first item | object | Exam settings: `MaxScore` and `QuestionMax` (points available on each question) |
| exam list | later items | object | One per student |
| student | `Name` | string | A label. In this repo it is always a made-up "Student NN" |
| student | `Exam` | object | Scores and comments, keyed by question |
| `Exam` | `QuestionN` | number | Points earned on that question |
| `Exam` | `QuestionN_Comment` | string | The grader's comment for that question |

Any key ending in `_Comment` is treated as text. Every other numeric key is treated as a score.

## Output: report file

```json
{
  "COURSE_NAME": {
    "exam1": {
      "MaxScore": 100,
      "ExamStats": { "Mean": 80.1, "Median": 81.0, "OutOf": 100 },
      "Students": [
        { "Name": "Student 01", "TotalScore": 88.5, "MaxScore": 100,
          "Average": 88.5, "LetterGrade": "B+", "GPA": 3.3 }
      ],
      "QuestionStats": {
        "Question1": { "AverageScore": 12.4, "OutOf": 15 }
      }
    }
  }
}
```

`QuestionStats.OutOf` is the question's maximum from `QuestionMax`. It is used
when building prompts. The report fails with an error if a scored question has no
maximum.
