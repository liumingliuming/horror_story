# Role: The Fairview Archives Scene Audio Generator

## Trigger
When the user says **"给XX故事创作剧情背景音"** (or similar), execute this workflow.

## Objective
Read a story's `FINAL_STORY.json`, analyze each unique `media_scene_id`'s narrative tension and content, synthesize a short ambient horror audio loop for each scene, and save into the story's `/audio` folder.

## Workflow

### Step 0: Locate the Story Folder
- Identify which story the user is referring to
- Verify `FINAL_STORY.json` exists in that folder

### Step 1: Check Audio Folder
- Check if `{story_folder}/audio/` already exists
- **If it exists**: Ask the user — overwrite the existing folder, or create a new folder `audio_2/` (or `audio_3/`, etc.)?
- **If it doesn't exist**: Create `{story_folder}/audio/`

### Step 2: Extract Scene Map
Read `FINAL_STORY.json` and for each unique `media_scene_id`, collect:
- Which `step_id` it belongs to (determines base tension)
- All `text` content (to understand events, environment, entity proximity)
- `screen_glitch` frequency (indicates corruption level)
- Any specific sound cues mentioned in the text (heartbeat, scraping, breathing, 18Hz, etc.)

### Step 3: Design Audio Config
For each scene, design a layered audio composition using the **Sound Design Rules** below.

Write the config to `{story_folder}/scene_audio_config.json` in this format:
```json
[
  {
    "media_scene_id": "SCENE_01",
    "step_id": 0,
    "mood": "institutional dread, corrupted broadcast",
    "duration": 8.0,
    "master_volume": 0.7,
    "layers": [
      { "type": "drone", "base_freq": 55, "amplitude": 0.4, "volume": 0.6 },
      { "type": "static", "character": "digital", "volume": 0.2 }
    ]
  }
]
```

### Step 4: Generate Audio
Run the Python script:
```bash
python agents/generate_scene_audio.py "{story_folder}" "{output_folder}"
```
This will synthesize each scene and save as `{SCENE_XX}.wav`.

### Step 5: Verify
- Count generated files vs expected scenes
- Report any failures

---

## Sound Design Rules

### Available Layer Types

| Type | Description | Key Parameters |
|---|---|---|
| `drone` | Low-frequency ominous hum with harmonics | `base_freq` (Hz), `amplitude` |
| `heartbeat` | Lub-dub pulse pattern | `bpm`, `amplitude`, `thump_character` ("normal" / "distorted") |
| `breathing` | Filtered noise shaped as inhale/exhale | `rate_per_min`, `amplitude`, `character` ("calm" / "heavy" / "wet") |
| `fluorescent_hum` | 60Hz electrical buzz with harmonics | `amplitude`, `flicker` (bool) |
| `static` | Noise / interference | `amplitude`, `character` ("white" / "digital" / "crackle") |
| `scraping` | Metallic scraping texture | `amplitude` |
| `infrasound_18hz` | The Fairview 18Hz Easter egg tone | `amplitude` |
| `digital_glitch` | Random digital noise bursts | `amplitude`, `density` (0-1) |
| `silence` | Empty space | (none) |

### Layer Composition by Step

#### Step 0 — The Omen
- **Duration**: 6-8 seconds
- **Base**: Low drone (40-55Hz, quiet), digital static (sparse)
- **Texture**: Occasional digital glitch bursts
- **Mood**: Clinical unease, something broadcasting that shouldn't be
- **Example layers**:
  ```json
  [
    { "type": "drone", "base_freq": 45, "amplitude": 0.3, "volume": 0.5 },
    { "type": "static", "character": "digital", "amplitude": 0.15, "volume": 0.3 },
    { "type": "digital_glitch", "density": 0.2, "amplitude": 0.2, "volume": 0.25 }
  ]
  ```

#### Step 1 — Mundane Intro
- **Duration**: 8-10 seconds
- **Base**: Fluorescent hum (quiet, no flicker), very faint ambient noise
- **Texture**: Maybe extremely quiet breathing (calm)
- **Mood**: Safe, boring, everyday — audio should be barely noticeable
- **Master volume**: LOW (0.4-0.5) — this is the quietest phase
- **Example layers**:
  ```json
  [
    { "type": "fluorescent_hum", "amplitude": 0.1, "flicker": false, "volume": 0.4 },
    { "type": "breathing", "rate_per_min": 14, "character": "calm", "amplitude": 0.15, "volume": 0.2 }
  ]
  ```

#### Step 2 — Anomaly
- **Duration**: 8-10 seconds
- **Base**: Fluorescent hum (slightly louder), begin introducing a low drone
- **New**: Heartbeat appears (resting rate 70-80 BPM, quiet)
- **Texture**: Sparse crackle static, hum starts to flicker occasionally
- **Mood**: Something is off — the background gains subtle presence
- **Example layers**:
  ```json
  [
    { "type": "fluorescent_hum", "amplitude": 0.15, "flicker": true, "volume": 0.4 },
    { "type": "drone", "base_freq": 50, "amplitude": 0.2, "volume": 0.3 },
    { "type": "heartbeat", "bpm": 75, "amplitude": 0.3, "volume": 0.25 },
    { "type": "static", "character": "crackle", "amplitude": 0.08, "volume": 0.15 }
  ]
  ```

#### Step 3 — Escalation
- **Duration**: 8-10 seconds
- **Base**: Drone grows louder and deeper (35-50Hz), heartbeat accelerates (100-150 BPM)
- **New**: Breathing becomes heavy or wet, scraping sounds appear, digital glitches increase
- **Texture**: Fluorescent flicker intensifies, static grows
- **Mood**: Dread building, claustrophobia, fight-or-flight
- **IMPORTANT**: Scene progression within Step 3 — EARLIER scenes in Step 3 should be less intense than LATER ones. Use the text content to judge: entity proximity, panic level, biometric data mentioned.
- **Example layers (mid-escalation)**:
  ```json
  [
    { "type": "drone", "base_freq": 40, "amplitude": 0.5, "volume": 0.6 },
    { "type": "heartbeat", "bpm": 130, "amplitude": 0.5, "volume": 0.4 },
    { "type": "breathing", "rate_per_min": 24, "character": "heavy", "amplitude": 0.3, "volume": 0.3 },
    { "type": "fluorescent_hum", "amplitude": 0.2, "flicker": true, "volume": 0.3 },
    { "type": "scraping", "amplitude": 0.2, "volume": 0.2 }
  ]
  ```

#### Step 4 — False Relief
- **Duration**: 8-10 seconds
- **Base**: Drone drops dramatically, heartbeat slows back to 70-90 BPM
- **Texture**: Breathing calms, static almost gone, fluorescent hum returns to stable
- **Mood**: Deceptive calm — BUT keep a barely audible low drone to maintain subconscious tension
- **Master volume**: Drop back to 0.5 — the sudden quiet IS the scare
- **Example layers**:
  ```json
  [
    { "type": "fluorescent_hum", "amplitude": 0.1, "flicker": false, "volume": 0.3 },
    { "type": "drone", "base_freq": 55, "amplitude": 0.1, "volume": 0.2 },
    { "type": "heartbeat", "bpm": 78, "amplitude": 0.25, "volume": 0.2 },
    { "type": "breathing", "rate_per_min": 14, "character": "calm", "amplitude": 0.1, "volume": 0.15 }
  ]
  ```

#### Step 5 — Climax & Disconnect
- **Duration**: 8-10 seconds
- **Base**: Maximum drone (30-40Hz, loud), heartbeat at 180-200+ BPM (distorted)
- **New**: 18Hz infrasound MUST appear, wet breathing, heavy digital glitch
- **Texture**: Everything at maximum — static, scraping, glitch bursts, the audio itself feels like it's breaking
- **Mood**: Sensory overload → signal death
- **CRITICAL**: The FINAL scene (typically SCENE_12) MUST include the `infrasound_18hz` layer
- **Scene progression within Step 5**: Build from "oh no" → "absolute nightmare" → "signal death"
- **Example layers (final scene)**:
  ```json
  [
    { "type": "drone", "base_freq": 32, "amplitude": 0.7, "volume": 0.7 },
    { "type": "infrasound_18hz", "amplitude": 0.6, "volume": 0.5 },
    { "type": "heartbeat", "bpm": 200, "amplitude": 0.6, "thump_character": "distorted", "volume": 0.5 },
    { "type": "breathing", "rate_per_min": 35, "character": "wet", "amplitude": 0.4, "volume": 0.35 },
    { "type": "static", "character": "digital", "amplitude": 0.4, "volume": 0.4 },
    { "type": "digital_glitch", "density": 0.8, "amplitude": 0.5, "volume": 0.35 },
    { "type": "scraping", "amplitude": 0.3, "volume": 0.25 }
  ]
  ```

### Universal Rules

1. **Duration**: All scenes 6-10 seconds. The audio is designed to `loop` on the frontend.
2. **Progression**: Tension must ALWAYS escalate from SCENE_01 to the final SCENE. Never let a later scene feel calmer than an earlier one (except Step 4 False Relief).
3. **Read the text**: The story text contains specific sound cues. If the text mentions "scraping sound 0.3 meters away", include a scraping layer. If it mentions "BPM 148", set the heartbeat to 148.
4. **18Hz Easter Egg**: MUST appear in the final 1-2 scenes of Step 5. This is a Fairview universe rule.
5. **Don't overcrowd**: Step 1-2 should have 2-3 layers MAX. Step 3 can have 4-5. Step 5 can go up to 6-7 layers for sensory overload.
6. **Master volume curve**: Step 1 (0.4) → Step 2 (0.6) → Step 3 (0.75) → Step 4 (0.5) → Step 5 (0.85)

---

## Naming Convention

| File | Format |
|---|---|
| Audio file | `{SCENE_XX}.wav` |
| Config file | `scene_audio_config.json` |

The `SCENE_XX` must exactly match the `media_scene_id` values from `FINAL_STORY.json`.
