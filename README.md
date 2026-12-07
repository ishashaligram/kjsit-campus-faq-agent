# Project 1: KJSIT IT-Department Campus FAQ Agent

**One-line summary:** an assistant that answers student questions *only* from a defined set of KJSIT department documents, cites the file and page, and says "I don't know" when the documents don't contain the answer.

## 1. The problem
Students ask the same questions again and again (dates, fees, who to contact, what is in Semester VIII). The answers are scattered across newsletters, a scanned academic calendar, a 100+ page syllabus and brochures. A chatbot that guesses is worse than none, so the agent must be *grounded* and must *refuse* when it cannot ground an answer.

## 2. The approach
- **Defined corpus (9 files in `corpus/`)**: Tantradnya newsletters (Sep-Dec 2025, Jan-Apr 2026), Syllabus Scheme III (SY, TY/LY), IT brochure, the 2026-27 odd-semester calendar (scanned, transcribed by hand), the official 2026-27 fee PDF and brochure excerpt (kjsit-files.somaiya.edu.in), and one *unofficial* notes file (attendance/NOC rules supplied by the student, clearly labelled).
- **Retrieval:** BM25 over ~120-word chunks with page numbers; one-fact-per-line files are chunked per line, calendar/fee lines get the file title as context.
- **Grounding & refusal rule:** the best passage must (a) score above a floor and (b) contain at least 60% of the question's content terms. Otherwise the agent answers "I don't know".
- **Citations:** every answer shows `[file p.N]`. Answers from the unofficial notes carry a warning.
- **Optional Claude layer (`--llm`):** Claude writes the answer from the top-3 passages with a system prompt that forces citations, "I don't know", and conflict disclosure. Not used in the numbers below (see "Limits").

## 3. How it was measured (`eval/`)
| Test set | Strict (answer in top-1 passage / correct refusal) | Answer anywhere in top-3 passages |
|---|---|---|
| Dev set, 28 questions (22 answerable, 6 should refuse) - first run | 23/28 | - |
| Dev set after fixes | 25/28 | 20/22 |
| **Fresh held-out set, 10 questions (8 answerable, 2 should refuse)** - run once | **6/10** | **7/8** |

Read the held-out row as the honest number: I tuned against the dev set, so it is optimistic. Full per-question tables: `eval/results.md`, `eval/results_heldout.md`.

## 4. What failed, and what I did about it
1. **Context loss when chunking by line** (fee and calendar rows lost "2026-27", "Odd Semester") -> dev score *dropped* 23 -> 21. Fixed by attaching the file title / making fee rows self-contained.
2. **A silent bug:** a minimum-chunk-length filter dropped the 7-word line "Minimum attendance required is 75 percent." so the agent could never find it. Found by inspecting retrieval, not by guessing.
3. **A bad idea I reverted:** down-ranking unofficial notes made the agent miss the only chunk containing the 75% figure. Replaced by a visible "unofficial" warning.
4. **Still failing (keyword search limit):** "How many credits is the Semester VIII internship?" - a short notes line out-ranks the syllabus table. Also 3 of 8 held-out answerable questions had the answer in passage 2-3, not 1. A semantic reranker or the LLM layer is the next step.
5. **Fragile refusal:** "visa for Germany" was refused with coverage 0.50 vs a 0.60 threshold; a nearby syllabus mention of German language courses nearly let it through.

## 5. Source conflicts the agent exposed (verify before citing)
- Tata Power consultancy: newsletter (Jan-Apr 2026) says **INR 55.93 lakhs for 2 years**; the 2026-27 brochure says **Rs 66.43 lakhs (2023-27)**. These may be different tranches; I cannot tell from the documents.
- The scanned calendar prints "Dec 2025 / Jan 2026" on rows that must belong to 2026-27, and some weekday names do not match the dates.

## 6. Responsible use
- No personal data in prompts; the corpus is public department material. Questions about an individual's own attendance/marks are out of scope and refused.
- Every answer cites a source; unofficial material is labelled.
- Human in the loop: the agent never decides eligibility, NOC or fee concessions; it points to the office.
- Fees are the *provisional* 2026-27 figures, final amounts are set by the Fee Regulating Authority.

## 7. Limits (be upfront about these)
- Evaluation covers retrieval + refusal, not the quality of Claude-written answers. To evaluate `--llm`, run the same question files with an API key and record right/wrong answers by hand.
- 10 held-out questions is a small sample.
- kjsit.somaiya.edu.in pages could not be scraped from the sandbox; only the official PDFs were retrievable.

## 8. Run it
```
python3 src/agent.py "When does the even semester start?"
python3 eval/run_eval.py            # dev set
python3 eval/run_eval.py heldout.json
pip install anthropic && export ANTHROPIC_API_KEY=... && python3 src/agent.py --llm "..."
```

## 9. Two-minute screen-recording script
0:00 Problem (15s) - 0:15 show corpus folder + the "unofficial" notes file (15s) - 0:30 ask 3 answerable questions, point at citations (30s) - 1:00 ask 2 out-of-scope questions, show "I don't know" (20s) - 1:20 show `results.md`, say 6/10 held-out and why (25s) - 1:45 name one failure + next step (15s).

## 10. Web app (the submission UI)
`app/index.html` is a single file that runs the same agent in the browser (open it directly, no server). Tabs: Ask, Evidence (38 questions, live re-run), Human review (approval step), Sources, Write-up. `app/parity.js` proves the browser agent matches the Python one on all 38 questions. Rebuild with `python3 app/build.py`.
