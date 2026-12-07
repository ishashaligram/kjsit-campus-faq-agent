"""Campus FAQ agent for KJSIT (IT Department).

Answers ONLY from the documents in ../corpus. If the corpus does not contain
enough evidence, it says "I don't know" instead of guessing.

Run:
    python src/agent.py "When does the even semester start?"
    python src/agent.py            # interactive
    python src/agent.py --llm "..."  # Claude writes the answer from the passages
                                      # (needs: pip install anthropic; ANTHROPIC_API_KEY set)
"""
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

CORPUS = Path(__file__).resolve().parent.parent / "corpus"
CHUNK_WORDS, OVERLAP = 120, 30
TOP_K = 3
MIN_COVERAGE = 0.6   # share of the question's content terms that must appear in the best passage
MIN_SCORE = 3.5      # BM25 floor; paired with the coverage requirement below

STOP = set("""a an the is are was were be been of in on at to for from by with and or as it its this that
these those what when where who whom which how many much do does did can could should would will
i me my we our you your about into than then there their they them tell give please kjsit""".split())


def tok(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if w in STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


# Hand-written, one-fact-per-line files: chunk by line so a month / fee row is never split.
LINE_FILES = {"academic_calendar_2026_27_odd.txt", "fees_2026_27.txt",
              "kjsit_brochure_2026_27_excerpt.txt", "student_notes_unverified.txt"}


# Only these files have lines that depend on a title/section for meaning (month rows, fee rows).
TITLE_CONTEXT_FILES = {"academic_calendar_2026_27_odd.txt", "fees_2026_27.txt"}


def _windows(words, source, pno, out, min_words=8):
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(len(words), 1), step):
        piece = " ".join(words[i:i + CHUNK_WORDS])
        if len(piece.split()) >= min_words:
            out.append({"source": source, "page": pno, "text": piece, "tokens": tok(piece)})
        if i + CHUNK_WORDS >= len(words):
            break


def load_chunks():
    chunks = []
    for f in sorted(CORPUS.glob("*.txt")):
        pages = f.read_text(errors="ignore").split("\f")
        for pno, page in enumerate(pages, 1):
            if f.name in LINE_FILES:
                lines = [l for l in page.splitlines() if l.strip()]
                title = lines[0] if lines else ""
                title = " ".join(title.split()[:14])  # short title gives each line its context
                start = len(chunks)
                for line in lines:
                    _windows(line.split(), f.name, pno, chunks, min_words=4)
                if f.name in TITLE_CONTEXT_FILES:
                    for c in chunks[start:]:
                        c["tokens"] = tok(title + " " + c["text"])
            else:
                _windows(page.split(), f.name, pno, chunks)
    return chunks


class Index:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.N = len(chunks)
        self.avgdl = sum(len(c["tokens"]) for c in chunks) / self.N
        df = Counter()
        for c in chunks:
            df.update(set(c["tokens"]))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(c["tokens"]) for c in chunks]

    def search(self, query, k=TOP_K):
        q = tok(query)
        scored = []
        for i, c in enumerate(self.chunks):
            dl, s = len(c["tokens"]), 0.0
            for t in q:
                f = self.tf[i].get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            # Keep raw BM25 for refusal; use a modest source prior to order
            # passages when the query clearly names a source-specific topic.
            ranked = s * _source_boost(query, c["source"])
            scored.append((ranked, s, i))
        scored.sort(key=lambda row: (row[0], row[1], row[2]), reverse=True)
        hits = []
        for _, s, i in scored[:k]:
            present = {t for t in set(q) if t in self.tf[i]}
            cov = len(present) / max(len(set(q)), 1)
            hits.append({"score": s, "coverage": cov, **self.chunks[i]})
        return q, hits


def answerable(q_tokens, hits):
    """Refusal rule: best passage must score well AND contain most of the question's terms."""
    if not hits or not q_tokens:
        return False
    best = hits[0]
    return best["score"] >= MIN_SCORE and best["coverage"] >= MIN_COVERAGE


def _source_boost(question, source):
    """Prefer the source type that normally owns the requested fact."""
    q = question.lower()
    name = source.lower()
    if any(term in q for term in ("attendance", "noc", "no objection certificate")):
        return 3.0 if name.startswith("student_notes") else 1.0
    if any(term in q for term in ("test-1", "test 1", "test-2", "test 2", "semester start", "semester commence",
                                  "odd semester", "even semester", "diwali", "ganapati", "last instructional",
                                  "theory examination", "renaissance")):
        return 3.0 if "academic_calendar" in name else 1.0
    if any(term in q for term in ("fee", "fees", "category cap", "m.tech")):
        return 3.0 if name.startswith("fees_") else 1.0
    if any(term in q for term in ("semester viii", "internship", "course code", "credits")):
        if name.startswith("student_notes"):
            return 0.35
        if "syllabus_scheme3_ty_ly" in name:
            return 2.5
    if any(term in q for term in ("exhibition", "hackathon", "challenge", "teams registered", "expert talk",
                                  "bootcamp", "mou", "grant", "datahack")):
        return 1.5 if "newsletter" in name else 1.0
    return 1.0


def cite(h):
    return f"[{h['source']} p.{h['page']}]"


def answer(index, question, use_llm=False):
    q, hits = index.search(question)
    if not answerable(q, hits):
        return {"answered": False, "text": "I don't know. I couldn't find this in the department documents I have. "
                "Please check with the IT department office or the KJSIT website.", "hits": hits}
    if use_llm:
        return {"answered": True, "text": _llm(question, hits), "hits": hits}
    top = hits[0]
    evidence = []
    for rank, hit in enumerate(hits, 1):
        source_note = " (UNOFFICIAL STUDENT NOTES — verify with the department)" if hit["source"].startswith("student_notes") else ""
        evidence.append(f"Evidence {rank}:\n{hit['text']}\n{cite(hit)}{source_note}")
    return {"answered": True, "text": "\n\n".join(evidence), "hits": hits}


def _llm(question, hits):
    import anthropic  # optional dependency
    ctx = "\n\n".join(f"{cite(h)}\n{h['text']}" for h in hits)
    system = ("You answer questions about K J Somaiya Institute of Technology using ONLY the passages provided. "
              "Cite sources like [file p.N]. If the passages do not contain the answer, reply exactly: I don't know. "
              "If passages disagree, say so and show both. Passages marked student_notes are unofficial; say so.")
    msg = anthropic.Anthropic().messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5"), max_tokens=500, system=system,
        messages=[{"role": "user", "content": f"Passages:\n{ctx}\n\nQuestion: {question}"}])
    return msg.content[0].text


def main():
    args = sys.argv[1:]
    use_llm = "--llm" in args
    args = [a for a in args if a != "--llm"]
    index = Index(load_chunks())
    if args:
        print(answer(index, " ".join(args), use_llm)["text"])
        return
    print("KJSIT campus FAQ agent. Ctrl-C to quit.")
    while True:
        try:
            q = input("\nQ> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q:
            print(answer(index, q, use_llm)["text"])


if __name__ == "__main__":
    main()
