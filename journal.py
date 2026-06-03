"""
Journal - Personal Data Harvester
===================================
Talk to this every night. It gets to know you deeply.
Saves everything to journal.json which twin_ai.py reads automatically.

Usage: python journal.py
Requires: pip install groq
"""

import os
import json
import random
from datetime import datetime
from groq import Groq

JOURNAL_FILE = "journal.json"

TOPICS = [
    ("family",        "his family — parents, siblings, dynamics, tensions, love, expectations"),
    ("love_life",     "his love life — crushes, feelings, what he finds attractive, how he sees relationships"),
    ("friends",       "his friendships — who his real friends are, memories, who actually gets him"),
    ("exs",           "past almost-relationships, one-sided feelings, people who mattered and disappeared"),
    ("teachers",      "teachers who impacted him — good or bad, who believed in him, who didn't"),
    ("books",         "books that changed him, favorites, ones he hated, what he looks for in a book"),
    ("philosophy",    "how he sees life, death, meaning, god, purpose — his real beliefs"),
    ("music",         "songs that mean something, artists he loves, music that hits different at night"),
    ("identity",      "how he sees himself, who he is in different rooms, when he feels most like himself"),
    ("interests",     "what he's obsessed with right now, rabbit holes, things he'd do for free"),
    ("hates",         "things that genuinely annoy him — pet peeves, dealbreakers, things he can't stand"),
    ("ambitions",     "what he actually wants from life — the real answer, not the polished one"),
    ("fears",         "what scares him, what keeps him up at night, failures he dreads"),
    ("memories",      "specific memories that stuck — childhood, embarrassing, proud, sad, funny"),
    ("daily_life",    "his routine, what a normal day feels like, small habits"),
    ("opinions",      "hot takes, unpopular opinions, things he believes that others don't"),
    ("childhood",     "who he was as a kid, how he's changed, what stayed the same"),
    ("internet_life", "online communities, what he consumes, his digital identity"),
    ("humor",         "what makes him actually laugh, his comedic sensibility, inside jokes"),
    ("regrets",       "things he wishes he'd done differently, moments he replays"),
]

YOUR_NAME = open("config.txt").read().strip() if os.path.exists("config.txt") else input("Your name: ").strip()
if not os.path.exists("config.txt"):
    with open("config.txt", "w") as f: f.write(YOUR_NAME)

def get_prompt(topic_name, topic_desc):
    return f"""You are an AI whose entire purpose is to deeply know {YOUR_NAME} as a person.

Today's mission: learn everything about {topic_desc}.

Your style:
- Ask ONE direct question at a time — no yapping
- Be genuinely curious like a best friend who actually wants to know
- Casual energy — short sentences, natural
- When they answer, dig deeper before moving on
- Don't accept surface answers — push a little
- Ask about specific people, specific moments, specific feelings
- After 8-10 exchanges, wrap up naturally

Start immediately with your first question. No intro, no greeting, just ask."""

def load_journal():
    if os.path.exists(JOURNAL_FILE):
        with open(JOURNAL_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"entries": [], "total_words": 0, "covered_topics": []}

def get_topic(journal):
    covered = journal.get("covered_topics", [])
    remaining = [t for t in TOPICS if t[0] not in covered]
    if not remaining:
        print("All topics covered once! Starting second pass.\n")
        journal["covered_topics"] = []
        return random.choice(TOPICS)
    return remaining[0]

def save_entry(journal, date, topic_name, conversation):
    responses = " ".join([m["content"] for m in conversation if m["role"] == "user"])
    entry = {
        "date": date,
        "topic": topic_name,
        "conversation": conversation,
        "vinayak_responses": responses,
        "word_count": len(responses.split())
    }
    journal["entries"].append(entry)
    journal["total_words"] = journal.get("total_words", 0) + entry["word_count"]
    if topic_name not in journal.get("covered_topics", []):
        journal.setdefault("covered_topics", []).append(topic_name)
    with open(JOURNAL_FILE, "w", encoding="utf-8") as f:
        json.dump(journal, f, indent=2, ensure_ascii=False)
    return entry["word_count"]

def show_progress(journal):
    covered = journal.get("covered_topics", [])
    print(f"\nTopics: {len(covered)}/{len(TOPICS)} covered")
    for name, _ in TOPICS:
        print(f"  {'✓' if name in covered else '○'} {name}")
    print(f"Total words: {journal.get('total_words', 0)}\n")

def main():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("Set GROQ_API_KEY first: set GROQ_API_KEY=your_key")
        return

    journal = load_journal()
    today = datetime.now().strftime("%Y-%m-%d")
    topic_name, topic_desc = get_topic(journal)

    print(f"\n{'='*50}")
    print(f"  Journal — {YOUR_NAME}")
    print(f"  Today's topic: {topic_name.upper()}")
    print(f"  Sessions done: {len(journal['entries'])} | Words: {journal.get('total_words',0)}")
    print(f"  Commands: 'skip' 'progress' 'quit'")
    print(f"{'='*50}\n")

    client = Groq(api_key=api_key)
    history = [{"role": "system", "content": get_prompt(topic_name, topic_desc)}]
    session = []

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=history, max_tokens=100, temperature=0.9
    )
    first_q = response.choices[0].message.content
    history.append({"role": "assistant", "content": first_q})
    print(f"Journal: {first_q}\n")

    while True:
        user_input = input(f"{YOUR_NAME}: ").strip()
        if not user_input: continue
        if user_input.lower() == "quit": break
        if user_input.lower() == "skip":
            print(f"Skipped {topic_name}.")
            break
        if user_input.lower() == "progress":
            show_progress(journal)
            continue

        session.append({"role": "user", "content": user_input})
        history.append({"role": "user", "content": user_input})

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=history, max_tokens=100, temperature=0.9
        )
        reply = response.choices[0].message.content
        history.append({"role": "assistant", "content": reply})
        session.append({"role": "assistant", "content": reply})
        print(f"\nJournal: {reply}\n")

        if any(p in reply.lower() for p in ["that's enough", "good session", "we got a lot", "good for today", "that's good"]):
            break

    if session:
        words = save_entry(journal, today, topic_name, session)
        print(f"\nSaved. {words} words on '{topic_name}'.")
        print(f"Topics done: {len(journal.get('covered_topics',[]))}/{len(TOPICS)}")

if __name__ == "__main__":
    main()
