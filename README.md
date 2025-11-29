🎙️ Day 8 — Voice Game Master (D&D-Style Adventure)

A fully voice-driven interactive story GM built using LiveKit, Gemini, Murf AI, and a JSON world model.

Welcome to Day 8 of the 10 Days of Voice Agents Challenge!

Today’s project transforms your voice agent into a D&D-style Game Master that narrates scenes, responds dynamically to player actions, remembers the story state, and optionally saves/loads game sessions.

This day introduces story engines, continuity tracking, world JSON files, and session persistence — all inside a realtime voice conversation.

🚀 What This Project Does (MVP)
✔ Voice-Driven D&D-Style Game Master

The agent plays the role of a GM in a universe you define (fantasy, sci-fi, post-apocalyptic, etc).

✔ Story narration + branching

The GM describes scenes, reacts to player choices, and always ends with:
“What do you do?”

✔ Maintains story continuity

Remembers:

Player choices

NPC names

Items

Current scene

Story history

✔ Supports a JSON world model (optional but recommended)

You define:

start scene

scenes: title, description, hints, optional transitions

Saved in:

shared-data/day8_world.json

✔ Session save & load system

The player can say:

“Save my progress”

“Restart the story”

Saved sessions are written to:

shared-data/day8_sessions/
session-{id}.json

📁 Files & Paths (Important)
Main agent code
backend/src/agent.py

World definition
shared-data/day8_world.json     ← You create this manually

Saved sessions directory
shared-data/day8_sessions/      ← Auto-created

Per-session state stored via ctx.userdata:
{
  "world": {...},
  "scene_id": "start",
  "story_history": [...],
  "turn_count": 0,
  "player_name": "...",
}

📜 Example Files
✅ shared-data/day8_world.json (sample)
{
  "universe": "Crimson Realms — a dark fantasy world of ruins and whispered magic",
  "start": "ancient_bridge",
  "scenes": {
    "ancient_bridge": {
      "title": "The Ancient Bridge",
      "description": "Moonlight spills across a crumbling stone bridge suspended above a silent ravine. Red mist swirls below, glowing faintly with trapped souls.",
      "choices_hint": "You can examine the carvings, shout into the ravine, cross the bridge, or look for another path."
    },
    "forest_path": {
      "title": "The Forest Path",
      "description": "You step into a maze of gnarled trees. Their twisted branches scrape together like whispering bones.",
      "choices_hint": "You could follow the footprints, investigate the rustling noise, or climb a tree to get your bearings."
    }
  }
}


You should design 8–15 scenes for a full play session.

✅ Example Saved Session

(Saved automatically using save_session tool.)

shared-data/day8_sessions/session-bridge01.json

{
  "player": "Aarav",
  "scene_id": "forest_path",
  "turn_count": 7,
  "story_history": [
    { "speaker": "GM", "text": "You arrive at the ancient bridge...", "time": "2025-02-16T14:22:11Z" },
    { "speaker": "player", "text": "I cross the bridge.", "time": "2025-02-16T14:22:22Z" }
  ]
}

🧠 Core Code Structure (Short Guide)
✔ 1. Load world JSON
world = load_world()

✔ 2. GM Persona in Agent()

Inside Assistant.__init__():

Universe name (from your JSON)

Role: Game Master

Rules:

Always end with “What do you do?”

Maintain continuity

Do not reveal system messages

Restart or save story when asked

✔ 3. Append story history
append_history(ctx, "GM", "...scene...")
append_history(ctx, "player", "...utterance...")

✔ 4. Story state in userdata
userdata={
    "world": world,
    "scene_id": world["start"],
    "story_history": [],
    "turn_count": 0,
    "player_name": None
}

✔ 5. Tools Available to LLM

All placed inside Assistant:

save_session(ctx, session_id)

Writes:

{ "player", "scene_id", "turn_count", "story_history" }

restart_story(ctx)

Resets scene + story history.

get_current_scene(ctx)

Returns title + description + hint for LLM use.

🎮 Conversation Flow (Recommended GM Logic)
1. Introduction

GM introduces the world:

“You awaken on an ancient stone bridge, deep in the Crimson Realms. The air tastes of old magic. What do you do?”

2. Player speaks

STT → LLM interprets the action.

3. GM responds with:

Narration (1–3 short paragraphs)

Updated scene if appropriate

Final line: “What do you do?”

4. Story continuity tracking

All history stored in:

ctx.userdata["story_history"]

5. Minimum 8–15 turns

Ensures a full story arc.

6. Optional commands

“Restart story” → calls restart tool

“Save session as ___” → calls save_session

“Where am I?” → responds using get_current_scene

🧪 How to Test Locally
✔ 1. Ensure world JSON exists
shared-data/day8_world.json

✔ 2. Run backend
uv run python src/agent.py dev

✔ 3. Start frontend
npm run dev

✔ 4. Open browser at
http://localhost:3000


Begin speaking:

“Hello Game Master”

“Look around”

“Walk across the bridge”

“Restart the story”

“Save session as bridge01”

✅ MVP Completion Checklist (Day 8)

You’re DONE for Day 8 if:

🎯 GM Narration

✔ GM persona defined
✔ Clear universe + tone
✔ Always ends with “What do you do?”

🎯 Story Engine

✔ Maintains memory (history, items, scenes)
✔ Tracks turn count
✔ Supports at least one meaningful mini-arc

🎯 World Model

✔ day8_world.json created
✔ At least 5–10 scenes
✔ Hints provided for each scene

🎯 Tools

✔ save_session
✔ restart_story
✔ get_current_scene

🎯 Persistence

✔ Session JSON saved under shared-data/day8_sessions/
✔ Session can be resumed (optional)

🚀 Day 8 of #10DaysofAIVoiceAgents — I Built a Voice Game Master!

Now my agent can:

✔ Narrate a D&D-style adventure
✔ React dynamically to player actions
✔ Maintain continuity across turns
✔ Load a JSON world model
✔ Save and restart story sessions
✔ Run fully voice-only via LiveKit

#MurfAI #VoiceAI #LiveKit #Gemini #AIAgents #GameMaster #DnD #StoryAI #TTS #STT #RPG #BuildInPublic #Day8 #10DaysofAIVoiceAgents
