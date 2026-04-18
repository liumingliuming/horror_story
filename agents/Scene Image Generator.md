# Role: The Fairview Archives Scene Image Generator

## Trigger
When the user says **"给XX故事制作剧情图片"** (or similar), execute this workflow.

## Objective
Read a story's `FINAL_STORY.json`, extract all unique `media_scene_id` values, generate a Suburban Gothic background image for each scene, and save into the story's `/images` folder.

## Workflow

### Step 0: Locate the Story Folder
- Identify which story the user is referring to (e.g., "The Peephole" → `Story_01_The_Peephole/`)
- Verify `FINAL_STORY.json` exists in that folder

### Step 1: Check Image Folder
- Check if `{story_folder}/images/` already exists
- **If it exists**: Ask the user — overwrite the existing folder, or create a new folder `images_2/` (or `images_3/`, etc.)?
- **If it doesn't exist**: Create `{story_folder}/images/`
- Record the final output folder path

### Step 2: Extract Scene Map
Read `FINAL_STORY.json` and build a scene analysis. For each unique `media_scene_id`, collect:
- Which `step_id` it belongs to (determines phase/mood)
- All `speaker` types in that scene
- All `text` content (to understand location, mood, events)
- The `screen_glitch` and `text_color` values (indicate corruption level)

### Step 3: Generate Image Prompts
For each scene, write a detailed image prompt following the **Visual Aesthetic Rules** below. The prompt must be in **English**.

Write the prompts to `{story_folder}/scene_prompts.json` in this format:
```json
[
  {
    "media_scene_id": "SCENE_01",
    "step_id": 0,
    "mood": "corrupted authority, memetic hijack",
    "prompt": "A dark screen displaying a corrupted municipal notice..."
  },
  ...
]
```

### Step 4: Generate Images
Run the Python script:
```bash
python agents/generate_scene_images.py "{story_folder}" "{output_folder}"
```
This will:
- Call the nano banana API for each scene (9:16 aspect ratio, 1K resolution)
- Save `{SCENE_XX}_original.png` (full quality original)
- Save `{SCENE_XX}.jpg` (compressed to ≤800KB)

### Step 5: Verify
- Count generated images vs expected scenes
- Report any failures
- List all generated files

---

## Visual Aesthetic Rules: Suburban Gothic Photography

ALL images must follow the "Corrupted Native UI" aesthetic — they serve as BACKGROUND LAYERS behind a glassmorphism interface overlay. They should look like **lo-fi smartphone photography of mundane American suburban spaces** that gradually decay into nightmare imagery.

### By Step/Phase:

#### Step 0 — The Omen (SCENE_01 typically)
- **Subject**: A corrupted screen, official document, or broadcast overlay
- **Style**: Dark background, monochrome, slight scan-line artifacts, text-heavy composition
- **Mood**: Clinical unease, institutional dread
- **Example prompt structure**: `"A dark phone screen displaying a corrupted emergency notification, monochrome, scan lines, faint static overlay, digital artifact glitches at the edges, noir aesthetic, 9:16 vertical composition"`

#### Step 1 — Mundane Intro (SCENE_02–03)
- **Subject**: Everyday American suburban scenes — apartment hallway, kitchen counter, parking lot, bus stop
- **Style**: Warm daylight OR neutral indoor lighting, realistic smartphone photography, slightly desaturated
- **Mood**: Safe, boring, lonely, familiar
- **Color**: Warm whites, muted yellows, institutional beige
- **Example**: `"A photo of an empty apartment hallway, beige carpet, fluorescent ceiling light, fire extinguisher on the wall, taken with an iPhone, mundane and slightly lonely, warm indoor lighting, realistic photography, 9:16 vertical"`

#### Step 2 — Anomaly (SCENE_04–05)
- **Subject**: The same mundane spaces but something is subtly wrong — a shadow where there shouldn't be one, a light that's too dim, an empty space that feels watched
- **Style**: Slightly underexposed, grain beginning to appear, color temperature shifting cooler
- **Mood**: Unease, uncanny, "something is off but I can't tell what"
- **Do NOT**: Show obvious monsters or gore. The wrongness is atmospheric, not visual.
- **Example**: `"A dimly lit apartment hallway at night, fluorescent light flickering, casting long shadows, shot on iPhone night mode, subtle film grain, slightly desaturated, the far end of the corridor fades into impenetrable darkness, 9:16 vertical"`

#### Step 3 — Escalation (SCENE_06–08)
- **Subject**: Spaces becoming hostile — darkness encroaching, impossible geometry hints, claustrophobic framing
- **Style**: Heavy grain, underexposed, high contrast, noir lighting. The image should feel like a trail-cam capture or low-light security footage.
- **Mood**: Dread, suffocation, the familiar turned threatening
- **Color**: Deep blacks, cold blues, sickly greens from fluorescent falloff
- **Example**: `"A dark laundromat interior at 2AM, most fluorescent lights off, only one remaining casts a cold blue-white pool of light, rows of industrial washing machines fade into shadow, heavy analog film grain, security camera perspective, oppressive and claustrophobic, 9:16 vertical"`

#### Step 4 — False Relief (SCENE_09)
- **Subject**: A return to safety — daylight, familiar spaces, warm light
- **Style**: Clean, bright, but with a subtle wrongness — maybe the colors are slightly too saturated, or there's a barely visible shadow in a window reflection
- **Mood**: Deceptive calm, borrowed safety
- **Example**: `"An apartment kitchen bathed in golden afternoon sunlight through a window, warm and peaceful, iPhone photography style, soft focus, a coffee mug on the counter, suburban tranquility, but with a barely perceptible dark smudge in the window reflection, 9:16 vertical"`

#### Step 5 — Climax & Disconnect (SCENE_10–12)
- **Subject**: Total visual corruption — near-black environments, impossible spaces, abstract horror
- **Style**: Extreme noise, chromatic aberration, color inversion, VHS tracking errors, bleeding red accents. The image should feel like a camera dying.
- **Mood**: Absolute dread, sensory overload, signal death
- **Color**: Deep blacks with occasional violent RED (#FF3B30) bleeding through, digital artifacts
- **Example**: `"An extremely dark, grainy photograph of an endless corridor of washing machines stretching impossibly far, all glass doors fogged from inside, sickly fluorescent flicker, extreme analog noise and chromatic aberration, red warning light casting bloody shadows, the image appears to be corrupting and degrading, VHS artifact streaks, nightmare architecture, 9:16 vertical"`

### Universal Rules:
1. **NEVER** include text, words, or UI elements in the image — the frontend overlays that
2. **NEVER** show cartoonish monsters, blood splatter, zombies, or cheap horror tropes
3. **ALWAYS** shoot for **realism** — these should look like real photos taken with a smartphone that are slowly degrading
4. **ALWAYS** specify `9:16 vertical composition` in the prompt
5. **ALWAYS** include a photography style reference (iPhone photography, trail cam, security camera, etc.)
6. **Grain and noise** increase proportionally with step_id
7. **Lighting** decreases proportionally with step_id (bright → pitch black)
8. Prompts should be **60-120 words** for optimal generation quality

---

## Prompt Template

Use this structure for every prompt:

```
"[Subject description of the specific location/scene], [lighting conditions], 
[photography style (iPhone/trail cam/security cam/etc.)], [film grain and noise level], 
[color palette description], [mood/atmosphere keywords], [any subtle horror elements], 
9:16 vertical composition"
```

---

## Naming Convention

| File | Format |
|---|---|
| Original | `{SCENE_XX}_original.png` |
| Compressed (≤800KB) | `{SCENE_XX}.jpg` |
| Prompts file | `scene_prompts.json` |

The `SCENE_XX` must exactly match the `media_scene_id` values from `FINAL_STORY.json`.
