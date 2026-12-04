#!/usr/bin/env python3
"""LASTxOS Learning Engine — the agent's brain for continuous improvement.

Features:
- Semantic search with TF-IDF ranking
- Pattern mining from audit logs (detects repeated workflows)
- Behavioral profiling (learns user habits over time)
- Automatic skill discovery (turns repeated actions into reusable skills)
- Context-aware memory with importance weighting
- Correction learning (remembers when user corrects behavior)
- Workflow sequence mining
- Smart knowledge extraction
- Forgetting curve (old irrelevant memories fade)
- Cross-session learning persistence
"""

import json
import math
import os
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/etc/lastxos/agent.db")
AUDIT_LOG = Path("/var/log/lastxos-agent/audit.log")

C = {"r": "\033[31m", "g": "\033[32m", "y": "\033[33m", "b": "\033[34m",
     "c": "\033[36m", "d": "\033[0m", "bold": "\033[1m"}


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


# ═══════════════════════════════════════════════════════════════════
# 1. SEMANTIC SEARCH (TF-IDF)
# ═══════════════════════════════════════════════════════════════════

def tokenize(text):
    """Split text into meaningful tokens."""
    text = text.lower()
    tokens = re.findall(r'[a-z0-9_]+', text)
    # Remove common stop words
    stop = {'the','a','an','is','are','was','were','be','been','being',
            'have','has','had','do','does','did','will','would','could',
            'should','may','might','can','this','that','these','those',
            'i','me','my','we','our','you','your','it','its','for','of',
            'to','in','on','at','by','with','from','as','into','about',
            'not','no','or','and','but','if','then','than','so','very',
            'just','now','here','there','what','how','when','where','who'}
    return [t for t in tokens if t not in stop and len(t) > 1]


class TFIDFSearch:
    """TF-IDF based semantic search over the knowledge base."""

    def __init__(self):
        self.doc_freq = Counter()   # term -> num docs containing it
        self.doc_count = 0
        self.tfidf_cache = {}

    def build_index(self):
        """Build TF-IDF index from knowledge, skills, and memory tables."""
        conn = get_db()
        self.doc_freq.clear()
        self.doc_count = 0
        self.tfidf_cache.clear()

        # Index knowledge entries
        for row in conn.execute("SELECT id, topic, content, tags FROM knowledge"):
            text = f"{row['topic']} {row['content']} {row['tags']}"
            tokens = set(tokenize(text))
            self.doc_count += 1
            for t in tokens:
                self.doc_freq[t] += 1
            self.tfidf_cache[f"knowledge:{row['id']}"] = tokens

        # Index skills
        for row in conn.execute("SELECT id, name, description, tags FROM skills"):
            text = f"{row['name']} {row['description']} {row['tags']}"
            tokens = set(tokenize(text))
            self.doc_count += 1
            for t in tokens:
                self.doc_freq[t] += 1
            self.tfidf_cache[f"skill:{row['id']}"] = tokens

        conn.close()

    def search(self, query, top_k=5):
        """Search for relevant documents using TF-IDF scoring."""
        query_tokens = set(tokenize(query))
        if not query_tokens:
            return []

        scores = []
        for doc_id, doc_tokens in self.tfidf_cache.items():
            score = 0
            for t in query_tokens & doc_tokens:
                tf = 1  # binary term frequency
                idf = math.log((self.doc_count + 1) / (self.doc_freq.get(t, 1) + 1)) + 1
                score += tf * idf
            if score > 0:
                scores.append((doc_id, score))

        scores.sort(key=lambda x: -x[1])
        return scores[:top_k]


# ═══════════════════════════════════════════════════════════════════
# 2. PATTERN MINING (from audit logs)
# ═══════════════════════════════════════════════════════════════════

def mine_audit_patterns(min_support=3):
    """Find repeated action sequences in the audit log."""
    if not AUDIT_LOG.exists():
        return []

    actions = []
    try:
        for line in AUDIT_LOG.read_text().splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            actions.append(entry.get("action", ""))
    except Exception:
        return []

    # Find frequent single actions
    action_counts = Counter(actions)

    # Find frequent 2-step sequences (bigrams)
    bigrams = Counter()
    for i in range(len(actions) - 1):
        bigrams[(actions[i], actions[i + 1])] += 1

    # Find frequent 3-step sequences (trigrams)
    trigrams = Counter()
    for i in range(len(actions) - 2):
        trigrams[(actions[i], actions[i + 1], actions[i + 2])] += 1

    patterns = []
    for action, count in action_counts.most_common(20):
        if count >= min_support:
            patterns.append({
                "type": "frequent_action",
                "pattern": action,
                "count": count,
                "confidence": min(1.0, count / max(len(actions), 1)),
            })

    for (a, b), count in bigrams.most_common(15):
        if count >= min_support:
            patterns.append({
                "type": "sequence_2",
                "pattern": f"{a} -> {b}",
                "count": count,
                "confidence": min(1.0, count / max(len(actions) - 1, 1)),
            })

    for (a, b, c), count in trigrams.most_common(10):
        if count >= min_support:
            patterns.append({
                "type": "sequence_3",
                "pattern": f"{a} -> {b} -> {c}",
                "count": count,
                "confidence": min(1.0, count / max(len(actions) - 2, 1)),
            })

    return patterns


# ═══════════════════════════════════════════════════════════════════
# 3. BEHAVIORAL PROFILING
# ═══════════════════════════════════════════════════════════════════

def build_behavior_profile():
    """Analyze audit logs to build a user behavior profile."""
    if not AUDIT_LOG.exists():
        return {}

    entries = []
    try:
        for line in AUDIT_LOG.read_text().splitlines():
            if line.strip():
                entries.append(json.loads(line))
    except Exception:
        return {}

    if not entries:
        return {}

    # Time-of-day patterns
    hour_counts = Counter()
    for e in entries:
        ts = e.get("ts", "")
        if len(ts) >= 13:
            try:
                hour = int(ts[11:13])
                hour_counts[hour] += 1
            except ValueError:
                pass

    # Action type preferences
    action_counts = Counter(e.get("action", "") for e in entries)

    # Risk appetite (how often dangerous actions are executed)
    risk_counts = Counter(e.get("risk", "low") for e in entries)

    # Success rate
    results = Counter(e.get("result", "") for e in entries)
    total = len(entries)
    success = sum(1 for e in entries if "rc=0" in str(e.get("result", "")) or e.get("result") == "OK")

    # Tool/command preferences
    detail_counts = Counter()
    for e in entries:
        detail = e.get("detail", "")[:50]
        if detail:
            detail_counts[detail] += 1

    return {
        "total_actions": total,
        "most_active_hours": hour_counts.most_common(5),
        "top_actions": action_counts.most_common(10),
        "risk_distribution": dict(risk_counts),
        "success_rate": round(success / max(total, 1), 2),
        "top_commands": detail_counts.most_common(10),
        "first_action": entries[0].get("ts", "") if entries else "",
        "last_action": entries[-1].get("ts", "") if entries else "",
    }


# ═══════════════════════════════════════════════════════════════════
# 4. AUTOMATIC SKILL DISCOVERY
# ═══════════════════════════════════════════════════════════════════

def discover_skills(min_occurrences=3):
    """Automatically discover reusable skills from repeated action patterns."""
    patterns = mine_audit_patterns(min_occurrences)
    discovered = []

    for p in patterns:
        if p["type"] == "sequence_2" and p["count"] >= min_occurrences:
            steps = [s.strip() for s in p["pattern"].split("->")]
            if len(steps) == 2 and all(s in ("exec", "open", "type", "click", "read") for s in steps):
                discovered.append({
                    "name": f"auto_{steps[0]}_{steps[1]}",
                    "description": f"Automated workflow: {p['pattern']}",
                    "steps": steps,
                    "confidence": p["confidence"],
                    "occurrences": p["count"],
                    "source": "audit_mining",
                })

    return discovered


def save_discovered_skill(skill):
    """Save an auto-discovered skill to the database."""
    conn = get_db()
    try:
        conn.execute(
            """INSERT OR IGNORE INTO skills (name, description, category, steps, requires_caps, risk_level, tags)
               VALUES (?, ?, 'auto-discovered', ?, '[]', 'low', 'auto,discovered')""",
            (skill["name"], skill["description"], json.dumps(skill["steps"])),
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════
# 5. CONTEXT-AWARE MEMORY with importance + forgetting
# ═══════════════════════════════════════════════════════════════════

def smart_remember(key, value, memory_type="fact", importance=0.5, tags=""):
    """Store a memory with importance weighting and decay."""
    conn = get_db()
    conn.execute(
        """INSERT OR REPLACE INTO memory (key, value, memory_type, importance, tags, updated_at)
           VALUES (?, ?, ?, ?, ?, datetime('now'))""",
        (key, value[:1000], memory_type, importance, tags),
    )
    conn.commit()
    conn.close()


def smart_recall(query=None, memory_type=None, min_importance=0.0, top_k=10):
    """Search memories with relevance ranking."""
    conn = get_db()
    rows = []

    if query:
        # Full-text search with importance boost
        query_tokens = set(tokenize(query))
        for row in conn.execute("SELECT * FROM memory"):
            text = f"{row['key']} {row['value']} {row.get('tags', '')}"
            text_tokens = set(tokenize(text))
            relevance = len(query_tokens & text_tokens)
            if relevance > 0:
                score = relevance * (1 + row.get('importance', 0.5))
                rows.append((row, score))
        rows.sort(key=lambda x: -x[1])
        return [r[0] for r in rows[:top_k]]
    elif memory_type:
        rows = conn.execute(
            "SELECT * FROM memory WHERE memory_type=? AND importance>=? ORDER BY importance DESC, updated_at DESC",
            (memory_type, min_importance),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM memory WHERE importance>=? ORDER BY importance DESC, updated_at DESC",
            (min_importance,),
        ).fetchall()
    conn.close()
    return rows


def apply_forgetting_curve(decay_rate=0.01):
    """Decay importance of old memories. Important memories decay slower."""
    conn = get_db()
    rows = conn.execute("SELECT id, importance, updated_at FROM memory").fetchall()
    for row in rows:
        try:
            age_days = (datetime.now(timezone.utc) - datetime.fromisoformat(row["updated_at"])).days
        except Exception:
            age_days = 30
        # Memories decay slower if important
        decay = decay_rate * age_days * (1 - row["importance"] * 0.5)
        new_importance = max(0.1, row["importance"] - decay)
        conn.execute("UPDATE memory SET importance=? WHERE id=?", (new_importance, row["id"]))
    conn.commit()
    conn.close()


# ═══════════════════════════════════════════════════════════════════
# 6. CORRECTION LEARNING
# ═══════════════════════════════════════════════════════════════════

def learn_correction(original_action, corrected_action, context=""):
    """Learn from user corrections — remember the right way to do things."""
    smart_remember(
        key=f"correction:{original_action}",
        value=f"Instead of: {original_action}\nDo this: {corrected_action}\nContext: {context}",
        memory_type="correction",
        importance=0.9,  # Corrections are high importance
        tags="correction,learned",
    )


def get_correction(action_pattern):
    """Check if there's a known correction for this action."""
    conn = get_db()
    rows = conn.execute(
        "SELECT value FROM memory WHERE memory_type='correction' AND key LIKE ?",
        (f"%{action_pattern}%",),
    ).fetchall()
    conn.close()
    return rows[0]["value"] if rows else None


# ═══════════════════════════════════════════════════════════════════
# 7. WORKFLOW MINING
# ═══════════════════════════════════════════════════════════════════

def mine_workflows():
    """Find complete workflows (3-5 step sequences that repeat)."""
    if not AUDIT_LOG.exists():
        return []

    entries = []
    try:
        for line in AUDIT_LOG.read_text().splitlines():
            if line.strip():
                entries.append(json.loads(line))
    except Exception:
        return []

    # Extract action sequences
    sequences = []
    current_seq = []
    for e in entries:
        action = e.get("action", "")
        if action in ("start", "stop", "quit"):
            if len(current_seq) >= 3:
                sequences.append(current_seq)
            current_seq = []
        else:
            current_seq.append(action)

    # Find repeated subsequences
    workflows = Counter()
    for seq in sequences:
        for length in range(3, min(6, len(seq) + 1)):
            for i in range(len(seq) - length + 1):
                subseq = tuple(seq[i:i + length])
                workflows[subseq] += 1

    return [
        {"steps": list(k), "count": v, "name": "_".join(k[:3])}
        for k, v in workflows.most_common(10)
        if v >= 2
    ]


# ═══════════════════════════════════════════════════════════════════
# 8. SMART KNOWLEDGE EXTRACTION
# ═══════════════════════════════════════════════════════════════════

def extract_knowledge_from_text(text, source="conversation"):
    """Extract facts and commands from free text."""
    knowledge = []

    # Extract command patterns
    for m in re.finditer(r'(?:run|execute|type|use)\s+[`"]([^`"]+)[`"]', text):
        knowledge.append({"category": "command", "topic": m.group(1)[:50], "content": f"Command: {m.group(1)}", "source": source})

    # Extract "X is Y" facts
    for m in re.finditer(r'(\w[\w\s]+)\s+(?:is|are)\s+([^.!?\n]+)', text):
        knowledge.append({"category": "fact", "topic": m.group(1).strip()[:50], "content": m.group(2).strip()[:200], "source": source})

    # Extract "how to" patterns
    for m in re.finditer(r'how to\s+([^.!?\n]+)', text, re.IGNORECASE):
        knowledge.append({"category": "howto", "topic": m.group(1).strip()[:50], "content": f"How to: {m.group(1).strip()}", "source": source})

    return knowledge


def save_extracted_knowledge(knowledge_list):
    """Save extracted knowledge to the database."""
    conn = get_db()
    for item in knowledge_list:
        try:
            conn.execute(
                "INSERT OR IGNORE INTO knowledge (category, topic, content, tags, confidence, source) VALUES (?,?,?,?,?,?)",
                (item["category"], item["topic"], item["content"], "extracted", 0.7, item["source"]),
            )
        except Exception:
            pass
    conn.commit()
    conn.close()


# ═══════════════════════════════════════════════════════════════════
# 9. RECOMMENDATION ENGINE
# ═══════════════════════════════════════════════════════════════════

def recommend_next_action(current_context=""):
    """Recommend what the user might want to do next."""
    conn = get_db()

    # Based on recent actions
    recent = conn.execute(
        "SELECT action, detail FROM memory WHERE memory_type='workflow' ORDER BY updated_at DESC LIMIT 5"
    ).fetchall()

    # Based on time of day
    hour = datetime.now().hour
    time_patterns = {
        range(6, 10): ["update system", "check email", "review tasks"],
        range(10, 14): ["run security audit", "check network", "build project"],
        range(14, 18): ["code", "test", "deploy"],
        range(18, 22): ["gaming mode", "stream media", "backup"],
        range(22, 6): ["security check", "update", "clean system"],
    }
    recommendations = []
    for hours, actions in time_patterns.items():
        if hour in hours:
            recommendations.extend(actions)

    # Based on frequent patterns
    patterns = mine_audit_patterns(2)
    for p in patterns[:3]:
        if p["type"] == "frequent_action":
            recommendations.append(p["pattern"])

    conn.close()
    return list(set(recommendations))[:5]


# ═══════════════════════════════════════════════════════════════════
# CLI Interface
# ═══════════════════════════════════════════════════════════════════

def main():
    import argparse
    ap = argparse.ArgumentParser(description="LASTxOS Learning Engine")
    ap.add_argument("command", nargs="?", default="status")
    ap.add_argument("--query", help="Search query")
    ap.add_argument("--type", help="Memory type")
    ap.add_argument("--key", help="Memory key")
    ap.add_argument("--value", help="Memory value")
    ap.add_argument("--importance", type=float, default=0.5, help="Importance (0-1)")
    args = ap.parse_args()

    if args.command == "status":
        conn = get_db()
        stats = {}
        for table in ("knowledge", "skills", "memory", "feedback"):
            try:
                stats[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except Exception:
                stats[table] = 0
        conn.close()

        print(f"\n{C['bold']}Learning Engine Status{C['d']}")
        for k, v in stats.items():
            print(f"  {k:12s} {v} entries")
        print()

    elif args.command == "search" and args.query:
        engine = TFIDFSearch()
        engine.build_index()
        results = engine.search(args.query)
        print(f"\n{C['bold']}Search results for: {args.query}{C['d']}")
        for doc_id, score in results:
            print(f"  {doc_id}: score={score:.2f}")
        print()

    elif args.command == "patterns":
        patterns = mine_audit_patterns()
        print(f"\n{C['bold']}Discovered Patterns{C['d']}")
        for p in patterns[:10]:
            print(f"  [{p['type']}] {p['pattern']} (count={p['count']}, conf={p['confidence']:.2f})")
        print()

    elif args.command == "profile":
        profile = build_behavior_profile()
        print(f"\n{C['bold']}Behavior Profile{C['d']}")
        print(json.dumps(profile, indent=2))
        print()

    elif args.command == "workflows":
        workflows = mine_workflows()
        print(f"\n{C['bold']}Discovered Workflows{C['d']}")
        for w in workflows[:5]:
            print(f"  {w['name']}: {' → '.join(w['steps'])} (count={w['count']})")
        print()

    elif args.command == "discover":
        skills = discover_skills()
        print(f"\n{C['bold']}Auto-Discovered Skills{C['d']}")
        for s in skills:
            print(f"  {s['name']}: {s['description']}")
            save_discovered_skill(s)
        if not skills:
            print("  No new patterns found yet. Use the agent more!")
        print()

    elif args.command == "recommend":
        recs = recommend_next_action()
        print(f"\n{C['bold']}Recommendations{C['d']}")
        for r in recs:
            print(f"  → {r}")
        print()

    elif args.command == "remember" and args.key and args.value:
        smart_remember(args.key, args.value, args.type or "fact", args.importance)
        print(f"Remembered: {args.key}")

    elif args.command == "recall":
        results = smart_recall(args.query, args.type)
        print(f"\n{C['bold']}Memory Results{C['d']}")
        for r in results[:10]:
            print(f"  [{r['memory_type']}] {r['key']}: {r['value'][:80]}")
        print()

    elif args.command == "correct" and args.key and args.value:
        learn_correction(args.key, args.value)
        print(f"Correction learned: {args.key} → {args.value}")

    elif args.command == "forget":
        apply_forgetting_curve()
        print("Forgetting curve applied to all memories.")

    else:
        print("Usage: lastxos-learning {status|search|patterns|profile|workflows|discover|recommend|remember|recall|correct|forget}")


if __name__ == "__main__":
    main()
