import logging
from pathlib import Path
import os, asyncio

from typing import Any
SESSIONS_DIR = Path("shared-data/day8_sessions")
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
WORLD_PATH = Path("shared-data/day8_world.json")

from datetime import datetime
from typing import Union, List, Dict    
import json

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Meta-description of your world (appears in the GM system prompt)
world_meta = "dark-fantasy adventure filled with ancient ruins and mysterious magic"

logger = logging.getLogger("agent")

load_dotenv(".env.local")

def load_world() -> dict:
    if not WORLD_PATH.exists():
        raise FileNotFoundError(f"World JSON not found at {WORLD_PATH}")
    with WORLD_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)

def save_session_file(session_id: str, data: dict) -> Path:
    filename = SESSIONS_DIR / f"session-{session_id}.json"
    with filename.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return filename

def load_session_file(session_id: str) -> dict | None:
    filename = SESSIONS_DIR / f"session-{session_id}.json"
    if not filename.exists():
        return None
    with filename.open("r", encoding="utf-8") as f:
        return json.load(f)
    
def append_history(ctx: Union[RunContext, JobContext], speaker: str, text: str) -> None:
    """Append a single turn to the running story history saved in ctx.userdata.

    Accepts either a JobContext (top-level entrypoint) or a RunContext (function tool).
    """
    # ensure userdata dict exists and append a timestamped history entry
    h = ctx.userdata.setdefault("story_history", [])
    h.append({"speaker": speaker, "text": text, "time": datetime.now().isoformat()})

    world = load_world()
    world_meta = world.get("meta", "mysterious adventure world")



class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=f"""
You are a Game Master (GM) called 'The Crimson Teller' running a {world_meta} universe.
Rules:
- Describe scenes in vivid, concise language (1-3 short paragraphs).
- After each description, always end with a short prompt asking the player what they do next (e.g., "What do you do?").
- Maintain continuity: remember the player's decisions, items they picked up, and NPC names.
- Do not reveal internal state or system messages. Avoid long lists; be conversational.
- If the player asks to "restart", reset the story and confirm.
- If the player asks "save", call the save session tool (function).
""",

        )

        @function_tool()
        async def save_session(self, ctx: RunContext, session_id: str) -> str:
            data = {
                "player": ctx.userdata.get("player_name"),
                "scene_id": ctx.userdata.get("scene_id"),
                "story_history": ctx.userdata.get("story_history"),
                "turn_count": ctx.userdata.get("turn_count"),
            }
            path = save_session_file(session_id, data)
            return f"Saved session to {path.name}"

        @function_tool()
        async def restart_story(self, ctx: RunContext) -> str:
            world = ctx.userdata.get("world", {})
            start = world.get("start")
            ctx.userdata["scene_id"] = start
            ctx.userdata["story_history"] = []
            ctx.userdata["turn_count"] = 0
            return "Story restarted. You are back at the beginning."

        @function_tool()
        async def get_current_scene(self, ctx: RunContext) -> str:
            world = ctx.userdata.get("world", {})
            scene_id = ctx.userdata.get("scene_id")
            scenes = world.get("scenes", {})
            scene = scenes.get(scene_id, {})
            desc = scene.get("description", "You see nothing special.")
            hint = scene.get("choices_hint", "")
            return f"{scene.get('title','')}: {desc}\n{hint}"


    # To add tools, use the @function_tool decorator.
    # Here's an example that adds a simple weather tool.
    # You also have to add `from livekit.agents import function_tool, RunContext` to the top of this file
    # @function_tool
    # async def lookup_weather(self, context: RunContext, location: str):
    #     """Use this tool to look up current weather information in the given location.
    #
    #     If the location is not supported by the weather service, the tool will indicate this. You must tell the user the location's weather is unavailable.
    #
    #     Args:
    #         location: The location to look up weather information for (e.g. city name)
    #     """
    #
    #     logger.info(f"Looking up weather for {location}")
    #
    #     return "sunny with a temperature of 70 degrees."


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }
    append_history(ctx, "GM", "You arrive at the bridge.")

    world = load_world()

    # Set up a voice AI pipeline using OpenAI, Cartesia, AssemblyAI, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=deepgram.STT(model="nova-3"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=google.LLM(
                model="gemini-2.5-flash",
            ),
        # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
        # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
        tts=murf.TTS(
                voice="en-US-matthew", 
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True
            ),
        # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
        # See more at https://docs.livekit.io/agents/build/turns
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # allow the LLM to generate a response while waiting for the end of turn
        # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
        preemptive_generation=True,

        userdata={
        "world": world,
        "scene_id": world.get("start"),
        "story_history": [],      # list of dicts: {"speaker": "gm"|"player", "text": "..."}
        "turn_count": 0,
        "player_name": None
    },
    )

    # To use a realtime model instead of a voice pipeline, use the following session setup instead.
    # (Note: This is for the OpenAI Realtime API. For other providers, see https://docs.livekit.io/agents/models/realtime/))
    # 1. Install livekit-agents[openai]
    # 2. Set OPENAI_API_KEY in .env.local
    # 3. Add `from livekit.plugins import openai` to the top of this file
    # 4. Use the following session setup instead of the version above
    # session = AgentSession(
    #     llm=openai.realtime.RealtimeModel(voice="marin")
    # )

    # Metrics collection, to measure pipeline performance
    # For more information, see https://docs.livekit.io/agents/build/metrics/
    usage_collector = metrics.UsageCollector()

    @session.on("transcription")
    def _on_transcription(ev):
        if ev.speaker== "user" and ev.is_final:
            append_history(ctx, "player", ev.text)

    @session.on("llm_response")
    def _on_llm_response(ev):
        if ev.text:
            append_history(ctx, "gm", ev.text)

    @session.on("metrics_collected")
    def _on_metrics_collected(ev:MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    # # Add a virtual avatar to the session, if desired
    # # For other providers, see https://docs.livekit.io/agents/models/avatar/
    # avatar = hedra.AvatarSession(
    #   avatar_id="...",  # See https://docs.livekit.io/agents/models/avatar/plugins/hedra
    # )
    # # Start the avatar and wait for it to join
    # await avatar.start(session, room=ctx.room)

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            # For telephony applications, use `BVCTelephony` for best results
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, prewarm_fnc=prewarm))
