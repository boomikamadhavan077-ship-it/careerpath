import uuid
from typing import Dict

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.learning import (
    CodingProblem,
    CodingSubmission,
    LearningModule,
    ProgrammingLanguage,
    UserModuleProgress,
)
from app.schemas.learning import CodingSubmissionCreateRequest
from app.services.activity_service import record_activity

JUDGE0_LANGUAGE_IDS: Dict[str, int] = {
    "c": 50,
    "cpp": 54,
    "java": 62,
    "javascript": 63,
    "python": 71,
}


def ensure_programming_seeded(db: Session) -> None:
    if db.query(ProgrammingLanguage).count() == 0:
        langs = [
            ("python", "Python", "Clean syntax for Data Analytics, Backend APIs, and AI/ML.",
             "Lists, Dictionaries & Comprehensions",
             ["Data Analyst", "Software Developer", "Backend Developer"],
             "Python collections enable fast grouping, counting, and clean data transformation.",
             "result = [x * 2 for x in nums if x > 0]",
             "nums = [12, 18, 25, 30]\navg = sum(nums) / len(nums)\nprint(f'Average: {avg:.1f}')",
             ["Line 1: Defines a list of integers.", "Line 2: Computes arithmetic mean using built-in sum() and len().", "Line 3: Formats output to 1 decimal place."],
             "Average: 21.2",
             ["Write a function returning frequency counts of words in a list."],
             ["Mutating a list while iterating over it.", "Using mutable default arguments like def f(x=[])."],
             ["Difference between list and tuple?", "How does Python dict lookup achieve O(1) average time?"]),
            ("sql", "SQL", "Essential querying for Data Analysts, BI Analysts, and Backend Developers.",
             "GROUP BY, HAVING & Window Functions",
             ["Data Analyst", "Business Intelligence Analyst", "Backend Developer"],
             "GROUP BY summarizes rows into aggregates; HAVING filters aggregated groups.",
             "SELECT col, COUNT(*) FROM table GROUP BY col HAVING COUNT(*) > 1;",
             "SELECT department, COUNT(*) AS total_students\nFROM placements\nWHERE placed = true\nGROUP BY department\nHAVING COUNT(*) >= 5;",
             ["Line 1: Projects department and count alias.", "Line 2: Source table.", "Line 3: Filters placed rows BEFORE grouping.", "Line 4-5: Groups by department and keeps groups with >= 5 students."],
             "department | total_students\nAI&DS      | 42",
             ["Write a query to find the 2nd highest salary without LIMIT."],
             ["Confusing WHERE (row filter) with HAVING (group filter).", "Forgetting NULL semantics with = NULL instead of IS NULL."],
             ["Explain INNER JOIN vs LEFT JOIN.", "What is a window function like ROW_NUMBER()?"]),
            ("java", "Java", "Strongly typed OOP language widely used in enterprise backend roles.",
             "Collections & HashMap Frequency Pattern",
             ["Software Developer", "Backend Developer", "Full Stack Developer"],
             "HashMap provides O(1) average lookup for counting and two-sum style problems.",
             "Map<String, Integer> map = new HashMap<>();",
             "import java.util.*;\npublic class Main {\n  public static void main(String[] args) {\n    int[] arr = {2, 7, 11, 15};\n    System.out.println(arr.length);\n  }\n}",
             ["Line 1: Imports java.util collections.", "Line 4: Declares integer array.", "Line 5: Prints length property."],
             "4",
             ["Implement Two Sum using HashMap in O(n)."],
             ["Using == instead of .equals() for String comparison."],
             ["Explain HashMap internal working and collisions."]),
            ("cpp", "C++", "High-performance STL language popular for competitive programming & DSA.",
             "Vectors, Sorting & Two Pointers",
             ["Software Developer"],
             "std::vector and std::sort form the backbone of fast C++ interview solutions.",
             "sort(v.begin(), v.end());",
             "#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n  vector<int> v = {3, 1, 4};\n  cout << v.size() << endl;\n  return 0;\n}",
             ["Line 1-2: Includes IO and vector headers.", "Line 5: Initializes vector.", "Line 6: Outputs element count."],
             "3",
             ["Find pair with target sum in a sorted vector."],
             ["Out-of-bounds vector indexing without size check."],
             ["Difference between vector::size() and capacity()?"]),
            ("c", "C", "Foundational systems language testing pointers, memory, and arrays.",
             "Pointers & Array Traversal",
             ["Software Developer"],
             "Pointers hold memory addresses and allow in-place array and string manipulation.",
             "int *ptr = arr;",
             "#include <stdio.h>\nint main() {\n  int a = 10, *p = &a;\n  printf(\"%d\\n\", *p);\n  return 0;\n}",
             ["Line 3: Stores address of a in pointer p.", "Line 4: Dereferences p to print 10."],
             "10",
             ["Reverse an array in-place using two pointers."],
             ["Dangling pointers or missing null terminator '\\0' in strings."],
             ["Difference between stack and heap memory in C?"]),
            ("javascript", "JavaScript", "Core language for Full Stack & React Native mobile development.",
             "Async/Await & Array Transformations",
             ["Full Stack Developer", "Software Developer"],
             "map, filter, reduce, and async/await handle immutable state and API calls cleanly.",
             "const doubled = items.map(x => x * 2);",
             "const scores = [70, 85, 90];\nconst avg = scores.reduce((a, b) => a + b, 0) / scores.length;\nconsole.log(avg.toFixed(1));",
             ["Line 1: Array of numbers.", "Line 2: Sums with reduce and divides by length.", "Line 3: Prints 81.7."],
             "81.7",
             ["Write an async helper that retries a failed fetch once."],
             ["Forgetting await before a Promise.", "Mutating state arrays directly in React."],
             ["Explain the JavaScript event loop and microtasks."]),
        ]
        for slug, name, desc, mod_title, roles, expl, syntax, code, lines, out, ex, mistakes, iq in langs:
            lang = ProgrammingLanguage(slug=slug, name=name, description=desc)
            db.add(lang)
            db.flush()
            db.add(
                LearningModule(
                    language_id=lang.id,
                    title=mod_title,
                    role_tags=roles,
                    concept_explanation=expl,
                    syntax_summary=syntax,
                    source_code=code,
                    line_by_line_explanation=lines,
                    expected_output=out,
                    exercises=ex,
                    common_mistakes=mistakes,
                    interview_questions=iq,
                    order_index=1,
                )
            )
        db.commit()

    if db.query(CodingProblem).count() == 0:
        problems = [
            (
                "two-sum-indices",
                "Two Sum (Sorted or Unsorted)",
                "Easy",
                ["Software Developer", "Backend Developer", "Full Stack Developer"],
                "Given an array of integers and a target, print the 0-based indices of two numbers that add up to target.",
                "First line: n and target. Second line: n space-separated integers.",
                "Two space-separated 0-based indices.",
                "2 <= n <= 10^4",
                {
                    "python": "n, target = map(int, input().split())\nnums = list(map(int, input().split()))\nseen = {}\nfor i, x in enumerate(nums):\n    if target - x in seen:\n        print(seen[target - x], i)\n        break\n    seen[x] = i\n",
                    "cpp": "#include <iostream>\nusing namespace std;\nint main() { /* Read n, target and print indices */ return 0; }\n",
                },
                [{"stdin": "4 9\n2 7 11 15\n", "expected_stdout": "0 1"}],
                "Use a hash map storing value -> index as you iterate once in O(n) time and O(n) space.",
            ),
            (
                "valid-palindrome-check",
                "Valid Alphanumeric Palindrome",
                "Easy",
                ["Software Developer", "Data Analyst"],
                "Given a string s, print YES if it reads the same forward and backward ignoring case and non-alphanumeric characters, else NO.",
                "Single line string s.",
                "YES or NO.",
                "1 <= len(s) <= 10^5",
                {
                    "python": "s = ''.join(ch.lower() for ch in input() if ch.isalnum())\nprint('YES' if s == s[::-1] else 'NO')\n",
                },
                [{"stdin": "A man, a plan, a canal: Panama\n", "expected_stdout": "YES"}],
                "Filter alphanumeric characters, normalize case, and compare with two pointers in O(n).",
            ),
        ]
        for slug, title, diff, roles, stmt, inp, out, cons, starter, tests, expl in problems:
            db.add(
                CodingProblem(
                    slug=slug,
                    title=title,
                    difficulty=diff,
                    role_tags=roles,
                    problem_statement=stmt,
                    input_format=inp,
                    output_format=out,
                    constraints=cons,
                    starter_code=starter,
                    example_test_cases=tests,
                    explanation=expl,
                )
            )
        db.commit()


def mark_module_completed(db: Session, user_id: uuid.UUID, module_id: uuid.UUID) -> None:
    module = db.query(LearningModule).filter(LearningModule.id == module_id).first()
    if not module:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning module not found.")
    existing = (
        db.query(UserModuleProgress)
        .filter(UserModuleProgress.user_id == user_id, UserModuleProgress.module_id == module_id)
        .first()
    )
    if not existing:
        db.add(UserModuleProgress(user_id=user_id, module_id=module_id, is_completed=True))
        db.commit()
        record_activity(
            db,
            user_id=user_id,
            module="programming",
            action=f"Completed lesson: {module.title}",
            reference_id=module.id,
            score=100,
            duration_seconds=600,
        )


def submit_code_to_judge0(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    payload: CodingSubmissionCreateRequest,
) -> CodingSubmission:
    """
    Execute user code strictly in an external isolated Judge0 sandbox.
    Never runs user code inside the FastAPI process.
    """
    ensure_programming_seeded(db)
    problem = db.query(CodingProblem).filter(CodingProblem.id == payload.problem_id).first()
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding problem not found.")

    if not settings.judge0_api_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Isolated code execution sandbox (JUDGE0_API_URL) is not configured on this server.",
        )

    lang_id = JUDGE0_LANGUAGE_IDS.get(payload.language)
    if not lang_id:
        raise HTTPException(status_code=400, detail="Unsupported sandbox language.")

    test_cases = problem.example_test_cases or [{"stdin": "", "expected_stdout": ""}]
    passed = 0
    stdout_acc = []
    stderr_acc = []
    last_status = "Accepted"
    exec_ms = 0

    headers = {"Content-Type": "application/json"}
    if settings.judge0_api_key:
        headers["X-RapidAPI-Key"] = settings.judge0_api_key

    submit_url = f"{settings.judge0_api_url.rstrip('/')}/submissions?base64_encoded=false&wait=true"

    with httpx.Client(timeout=20.0) as client:
        for tc in test_cases:
            res = client.post(
                submit_url,
                headers=headers,
                json={
                    "source_code": payload.source_code,
                    "language_id": lang_id,
                    "stdin": tc.get("stdin", ""),
                    "expected_output": tc.get("expected_stdout", ""),
                },
            )
            if res.status_code not in (200, 201):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Sandbox execution service returned an error.",
                )
            data = res.json()
            status_desc = (data.get("status") or {}).get("description", "Completed")
            out = (data.get("stdout") or "").strip()
            err = (data.get("stderr") or data.get("compile_output") or "").strip()
            if data.get("time"):
                exec_ms = max(exec_ms, int(float(data["time"]) * 1000))
            if out:
                stdout_acc.append(out)
            if err:
                stderr_acc.append(err)
            if status_desc == "Accepted" and out == tc.get("expected_stdout", "").strip():
                passed += 1
            else:
                last_status = status_desc

    sub = CodingSubmission(
        user_id=user_id,
        problem_id=problem.id,
        language=payload.language,
        source_code=payload.source_code,
        execution_status="Accepted" if passed == len(test_cases) else last_status,
        passed_count=passed,
        total_count=len(test_cases),
        stdout="\n".join(stdout_acc),
        stderr="\n".join(stderr_acc),
        execution_time_ms=exec_ms or None,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    score = int(round((passed / max(len(test_cases), 1)) * 100))
    record_activity(
        db,
        user_id=user_id,
        module="coding",
        action=f"Submitted {problem.title} ({passed}/{len(test_cases)} passed)",
        reference_id=sub.id,
        score=score,
        duration_seconds=300,
    )
    return sub
