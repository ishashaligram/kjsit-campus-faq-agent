# Department FAQ Agent

🚀 **[Open the live application](https://kjsit-campus-faq-agent.vercel.app)**

**One-line summary:** a document-grounded assistant for questions about department. It retrieves passages from a defined corpus, cites the source file and page, and refuses when the evidence does not meet a simple threshold.

## 1. The problem
Students repeatedly need information about dates, fees, department contacts and the syllabus. The answers are spread across newsletters, an academic calendar, a syllabus and brochures. This project explores whether a small retrieval system can make those sources easier to search while showing evidence and refusing some unsupported questions. It is a department FAQ prototype, not a verified campus-wide information service.

## 2. The approach
- **Defined corpus (9 text files in `corpus/`)**: department newsletters, Syllabus Scheme III excerpts, an IT brochure, a 2026-27 odd-semester calendar transcribed from a scan, fee and brochure excerpts, and one *unofficial* student-provided notes file. The README and app label the notes as unverified; confirm important rules with the department before relying on them.
- **Retrieval:** BM25 over page-aware chunks, with a small source preference for calendar, fee, syllabus and newsletter queries. The retrieval view returns up to three ranked passages and their citations so answer evidence in ranks 2–3 is not hidden.
- **Grounding & refusal rule:** the top passage must score at least 3.5 under BM25 and contain at least 60% of the query's non-stopword terms. This is a heuristic, not a calibrated confidence score or a guarantee against unsupported claims.
- **Citations:** each returned passage shows `[file p.N]`. Unofficial student notes are labelled and should be verified with the department.
- **Optional Claude layer (`--llm`):** Claude writes the answer from the top-3 passages with a system prompt that forces citations, "I don't know", and conflict disclosure. Not used in the numbers below (see "Limits").

## 3. Project link and workflow

**Project walkthrough:** [Open the FAQ agent project video](https://1drv.ms/v/c/23115115f416c398/IQBjz-_B7Wq-TJDGNgXLTqjjATtDaHLPjiML0c6KfDb9Hj4?e=d9muwV)

```mermaid
flowchart TD
    A[Student asks a question] --> B[Search department document chunks]
    C[Defined corpus] --> B
    B --> D{Evidence meets score and coverage thresholds?}
    D -->|No| E[Say I don't know]
    D -->|Yes| F[Show up to 3 ranked evidence passages with citations]
    F --> G{Student submits answer for review?}
    G -->|No| H[Student uses cited information]
    G -->|Yes| I[Local college reviewer queue]
    I --> J{Reviewer decision}
    J -->|Approve| K[Add to local demo FAQ]
    J -->|Reject| L[Do not add to local demo FAQ]
```

The review queue is simulated in the browser demo. It has no authentication, access control, or connection to college publishing systems.

## 4. How it was measured (`eval/`)
| Test set | Visible-evidence score (answer evidence in shown top 3, or correct refusal) | In-scope answer evidence in top 1 | In-scope answer evidence in top 3 |
|---|---:|---:|---:|
| Development set, 28 questions (22 answerable, 6 should refuse) | **28/28** | **20/22** | **22/22** |
| Earlier 10-question regression set (8 answerable, 2 should refuse) | **10/10** | **6/8** | **8/8** |
| Post-change selection check, 24 questions (20 answerable, 4 should refuse) | **23/24** | **17/20** | **19/20** |

These are small, manually authored checks, not a statistically reliable benchmark. On the earlier regression set, the old top-1/correct-refusal score was **6/10**; the updated system finds answer evidence in the top 1 for 6/8 answerable questions and surfaces evidence in the returned top 3 for all 8. “Visible evidence/refusal” means an expected answer string appears in one of the three cited passages available to the user, or an out-of-scope query is refused. It does not prove that a generated natural-language answer is correct. The 24-question check was written after the retrieval change and run once; it was not used for further tuning. Its one miss is an attendance question refused because the query-term coverage fell below the threshold. Full per-question results: `eval/results.md`, `eval/results_heldout.md`, `eval/results_selection.md`.

## 5. What failed, and what I did about it
1. **Context loss when chunking by line** (fee and calendar rows lost "2026-27", "Odd Semester") -> dev score *dropped* 23 -> 21. Fixed by attaching the file title / making fee rows self-contained.
2. **A silent bug:** a minimum-chunk-length filter dropped the 7-word line "Minimum attendance required is 75 percent." so the agent could never find it. Found by inspecting retrieval, not by guessing.
3. **A bad idea I reverted:** down-ranking unofficial notes made the agent miss the only chunk containing the 75% figure. Replaced by a visible "unofficial" warning.
4. **Passage ranking:** the earlier 10-question check surfaced only 6 expected answers in top-1. Source preferences and returning the top three cited passages raised visible evidence to 10/10 on that regression set; only 6/8 remain top-1, so source ranking still needs improvement.
5. **False refusal:** the 24-question check refused one query about the 75% minimum attendance because its wording contained too many terms absent from the short unofficial note. This is intentionally recorded as a failure; do not lower the threshold just to fit this one question.
6. **Policy/source limits:** the attendance and NOC notes are unofficial. The system labels them, but does not verify whether they are current or authoritative.

## 6. Source conflicts the agent exposed (verify before citing)
- Tata Power consultancy: newsletter (Jan-Apr 2026) says **INR 55.93 lakhs for 2 years**; the 2026-27 brochure says **Rs 66.43 lakhs (2023-27)**. These may be different tranches; I cannot tell from the documents.
- The scanned calendar prints "Dec 2025 / Jan 2026" on rows that must belong to 2026-27, and some weekday names do not match the dates.

## 7. Responsible use
- Evaluation prompts contain no personal data. The corpus contains department documents plus one unverified student-provided notes file. Questions about an individual's own attendance/marks are out of scope and refused.
- Retrieved answers show a source citation; answers based on unofficial material are labelled.
- Human in the loop: the agent never decides eligibility, NOC or fee concessions; it points to the office.
- Fees are the *provisional* 2026-27 figures, final amounts are set by the Fee Regulating Authority.

## 8. Limits (be upfront about these)
- Evaluation covers retrieval + refusal, not the quality of Claude-written answers. To evaluate `--llm`, run the same question files with an API key and record right/wrong answers by hand.
- These manually authored sets are small and should not be treated as a statistically reliable estimate.
- Retrieval is lexical BM25 with source preferences and a hand-set threshold; it can miss paraphrases, rank the wrong passage first, or accept a passage that shares query terms without answering the question.
- Several corpus entries are excerpts or manual transcriptions. The calendar itself contains apparent year/weekday inconsistencies, and student notes are unofficial. Check the cited source before using dates, fees or policy details.
- The optional Claude layer is not covered by the reported evaluation. Treat its output as a draft even when it cites retrieved passages.

## 9. Setup and run
Requires Python 3.10 or later. The command-line agent and evaluation scripts use only the Python standard library; no install step is needed.

From the repository root:

```
cd campus_faq_agent/campus_faq_agent
python src/agent.py "When does the even semester start?"
python src/agent.py                   # interactive questions
python eval/run_eval.py               # development set; writes eval/results.md
python eval/run_eval.py heldout.json  # earlier regression set; writes eval/results_heldout.md
python eval/run_eval.py selection.json # post-change selection check
```

If you downloaded and extracted `campus_faq_agent.zip`, enter its project folder with `cd campus_faq_agent` instead, then run the commands above. In either case, run the commands from the folder that contains `src/`, `corpus/`, `eval/` and `app/`.

### Optional Claude answer generation

The `--llm` mode requires Python package `anthropic` and an API key. It sends the question and the top three retrieved passages to the configured Anthropic model. The deterministic retrieval-only mode is the default and is what the reported evaluation measures.

```bash
python -m pip install anthropic
# Set ANTHROPIC_API_KEY in your environment using your OS's usual method.
python src/agent.py --llm "When does the even semester start?"
```

Do not put API keys in source files or commit them. `CLAUDE_MODEL` can optionally select a model available to your account; the code has a default model name.

## 10. Two-minute screen-recording outline
Show the student side asking a supported question and checking its citation; submit it to review, switch to the simulated College reviewer view, and approve or reject it. Then ask an unsupported question to show refusal, and finish on the evaluation view with the 23/24 selection-check result and its one false refusal. State clearly that the two views demonstrate roles but do not enforce real account permissions.

**Two-minute demo:** [Watch the FAQ agent recording](https://1drv.ms/v/c/23115115f416c398/IQAWFcvUBzG7RZuj9p2nr5DZAU3gmWpV1tM9GumGwZJyJRw)

## 11. Browser demo
`app/index.html` is a self-contained browser demo with Student, College reviewer, Evidence and Sources views. A student asks a question and can submit grounded evidence to a local reviewer queue; the reviewer view can approve or reject it. This demonstrates role-separated workflow, but it does not implement sign-in, access control, a server, or college publishing. Do not present the role switch as real security. From the project folder, open it on Windows with `Start-Process .\app\index.html`. Rebuild its embedded data and results from the corpus with `python app/build.py`.

Run `node app/parity.js` from the `app/` directory to compare browser retrieval results against the saved Python evaluation artifacts. This checks ranked source/page, score, coverage and answer/refusal decisions on all 62 recorded questions. It does not establish that generated language-model answers are equivalent or correct.
