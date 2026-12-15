#!/usr/bin/env python3
"""Extract the prompts a person typed into Claude Code, plus attention stats.

Reads ~/.claude/projects/*/*.jsonl (Claude Code transcripts) locally. Writes:
  OUT/stats.json      deterministic counts (no model needed)
  OUT/chunk<N>.txt    the typed prompts, grouped by session, ~CHARS each
Nothing is sent anywhere.

Usage: python3 extract_prompts.py OUT [--days 28] [--chars 130000]
                                      [--project SUBSTR] [--exclude SUBSTR]...
"""
import argparse, collections, glob, json, os, re, statistics, time

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--days", type=int, default=28)
ap.add_argument("--chars", type=int, default=130000)
ap.add_argument("--project", action="append", default=[], help="only project dirs containing this")
ap.add_argument("--exclude", action="append", default=[], help="skip project dirs containing this")
ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
cutoff = time.time() - a.days * 86400

APPROVAL = re.compile(r"^\s*(y|yes|yep|ok|okay|lgtm|sgtm|approved?|go ahead|go|continue|agreed|do it|sure|[a-d1-9])\W*$", re.I)
STATUS_Q = re.compile(r"\b(is (this|it|that|everything|the \w+) (now )?(merged|pushed|done|finished|complete)\b|"
                      r"(what|which) (was|is) (that|this|the) session|which sessions? (has|have|need)|"
                      r"did (you|we) (close|merge|push|finish)\b|anything (left|else) (to do|to clean)|what'?s left\b|"
                      r"in which session)", re.I)
RITUAL = re.compile(r"\b(clean ?up (this|the) session|save (the |all )?lessons|merge (to|into) main|push and monitor|remove (the )?worktrees?)\b", re.I)
SKIP_PREFIX = ("<", "Caveat:", "[Request interrupted")


def iso(ts):
    try:
        return time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
    except ValueError:
        return 0

def prompt_text(e):
    if e.get("type") != "user" or e.get("isMeta") or e.get("isSidechain"):
        return None
    c = (e.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return None
        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    if not isinstance(c, str):
        return None
    return re.sub(r"<system-reminder>.*?</system-reminder>", "", c, flags=re.S).strip()

sessions = []
matched = collections.Counter()
for d in sorted(os.listdir(a.root)):
    if a.project and not any(p in d for p in a.project):
        continue
    hit = [x for x in a.exclude if x in d]
    if hit:
        matched.update(hit)
        continue
    for f in glob.glob(os.path.join(a.root, d, "*.jsonl")):
        if os.path.getmtime(f) < cutoff:
            continue
        s = dict(project=d, prompts=[], interrupts=0, compactions=0, models=collections.Counter(),
                 subagents=0, commands=collections.Counter(), first=None, last=None)
        for line in open(f, encoding="utf-8", errors="ignore"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = e.get("timestamp")
            if ts:
                s["first"] = s["first"] or ts
                s["last"] = ts
            if e.get("type") == "assistant" and not e.get("isSidechain"):
                m = e.get("message") or {}
                if m.get("model") and m["model"] != "<synthetic>":
                    s["models"][m["model"]] += 1
                for x in m.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name") in ("Agent", "Task"):
                        s["subagents"] += 1
                continue
            t = prompt_text(e)
            if not t:
                continue
            if "[Request interrupted" in t:
                s["interrupts"] += 1
                continue
            if t.startswith("This session is being continued"):
                s["compactions"] += 1
                continue
            cm = re.search(r"<command-name>(/[\w:.-]+)", t)
            if cm:
                s["commands"][cm.group(1)] += 1
                continue
            if t.startswith(SKIP_PREFIX):
                continue
            if ts and iso(ts) < cutoff:
                continue  # a long-lived session's older prompts fall outside the window
            s["prompts"].append((ts or "", t))
        if s["prompts"]:
            sessions.append(s)

sessions.sort(key=lambda s: s["prompts"][0][0])
allp = [(s, ts, t) for s in sessions for ts, t in s["prompts"]]
models = collections.Counter()
cmds = collections.Counter()
for s in sessions:
    models.update(s["models"])
    cmds.update(s["commands"])

def ex(pred, n=8):
    hits = [t for _, _, t in allp if pred(t)]
    return {"count": len(hits), "examples": [h[:160] for h in hits[:n]]}  # check these before citing the count

# a prompt sent again within the same session (typo fix or impatience)
dups = 0
for s in sessions:
    seen = {}
    for ts, t in s["prompts"]:
        k = re.sub(r"\W+", " ", t.lower())[:80]
        if len(k) > 20 and k in seen:
            dups += 1
        seen[k] = ts

lens = [len(t) for _, _, t in allp] or [0]
plen = sorted(len(s["prompts"]) for s in sessions) or [0]
total_turns = sum(models.values()) or 1
stats = {
    "window_days": a.days,
    "sessions": len(sessions),
    "prompts": len(allp),
    "projects": collections.Counter(s["project"] for s in sessions).most_common(10),
    "prompt_chars_median": int(statistics.median(lens)),
    "prompts_per_session": {"median": plen[len(plen) // 2], "max": plen[-1],
                            "sessions_over_30_prompts": sum(1 for n in plen if n > 30)},
    "sessions_spanning_2plus_days": sum(1 for s in sessions if s["prompts"][0][0][:10] != s["prompts"][-1][0][:10]),
    "auto_compactions": sum(s["compactions"] for s in sessions),
    "interrupts": sum(s["interrupts"] for s in sessions),
    "subagents_launched": sum(s["subagents"] for s in sessions),
    "model_share_of_main_turns": {m: round(n / total_turns, 3) for m, n in models.most_common()},
    "slash_commands": cmds.most_common(15),
    "one_word_approvals": ex(lambda t: bool(APPROVAL.match(t))),
    "status_questions": ex(lambda t: bool(STATUS_Q.search(t))),
    "ritual_prompts": ex(lambda t: bool(RITUAL.search(t))),
    "resent_prompts": dups,
    "excluded_folders": {x: matched[x] for x in a.exclude},
}
json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), indent=1)

chunks, cur, size = [], [], 0
for s in sessions:
    p0, p1 = s["prompts"][0][0], s["prompts"][-1][0]  # in-window prompts only
    head = (f"\n=== SESSION {s['project']} {p0[:16]} -> {p1[:16]} "
            f"prompts={len(s['prompts'])} compactions={s['compactions']} interrupts={s['interrupts']} "
            f"subagents={s['subagents']} models={dict(s['models'])}")
    body = "\n".join(f"[{ts[5:16]}] {t[:1500]}" for ts, t in s["prompts"])
    block = head + "\n" + body
    if size > a.chars and cur:
        chunks.append(cur); cur, size = [], 0
    cur.append(block); size += len(block)
if cur:
    chunks.append(cur)
for i, c in enumerate(chunks):
    open(os.path.join(a.out, f"chunk{i}.txt"), "w").write("\n".join(c))
print(f"{len(sessions)} sessions, {len(allp)} prompts, {len(chunks)} chunks -> {a.out}")
for x in a.exclude:
    print(f"  --exclude {x!r} matched {matched[x]} folder(s)")
