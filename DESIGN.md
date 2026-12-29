# Shot Studio: Interface Design

Status: active, version 2.1, updated 29 December 2026.
Version 2 adds a control panel and timelines. It replaces the earlier version, which had no side panel.
Version 2.1 shows GPU minutes instead of prices, because the app uses only free GPUs and renders in batches. All minutes in this file are examples.
Read this with `BUILD_PLAN.md`. The plan decides **what the system does**. This file decides **what the user sees**. If they disagree about the interface, this file wins. If they disagree about data, models, cost or phases, the plan wins.

Clickable design: https://claude.ai/artifact/MfrXunjFWm8Dkp5Ff55cGc
The design is private to its owner, so an agent may not be able to open it. Everything needed to build it is written here. **HUMAN:** export each screen as a PNG into `doc/design/` so the agent can compare.

The kitchen drawings in the design are stand-ins. In the app, those areas show the real Three.js scene, the real still or the real video. Follow the "no mocks" rule in `BUILD_PLAN.md`, section 6.4.

---

## 1. Principles

1. **The picture is the interface.** On Shots and Film, the picture is the largest thing on the screen.
2. **One main button per screen.** It always shows the next sensible step.
3. **Three ways to change anything.** Drag it in the picture, set it in the panel, or type a sentence. All three change the same value.
4. **Show time before using it.** Any button that uses GPU time has its estimated minutes beside it. Never show money.
5. **Hide machinery.** Never show the words model, seed, diffusion, LoRA, depth, ControlNet, queue or backend in normal use.
6. **Show only what is selected.** The panel shows settings for the selected thing. Never show every setting at once.
7. **Good without touching.** Every control has a sensible starting value. A user who opens no tab still gets a good film.
8. **Every visible control works.** If a control has no real effect yet, leave it out. Do not show it disabled or marked "coming soon".

---

## 2. Structure

The app has **three working places** and one library.

```text
Start  ->  Story  ->  Shots  ->  Film
                 Characters (opened from the top right)
```

| Place | Route | The user's question | Main button |
|---|---|---|---|
| Start | `/` | What is my film about? | Write the story |
| Story | `/p/:id/story` | What happens, and how is it said? | Set up the shots |
| Shots | `/p/:id/shots/:shotId` | How does each moment look? | Changes with the shot, see section 5.3 |
| Film | `/p/:id/film` | Does it work as a film? | Export film |
| Characters | `/characters` | Who can I use? | Create, or Save when a character has changes |

How the eight steps in the plan fit:

| Plan step | Where it happens |
|---|---|
| Plan | Start, then Story |
| Cast | Story, with the Character menu in the line panel |
| Voices | Story |
| Stage | Shots, in Sketch |
| Shoot | Shots, in Sketch |
| Look test | Shots, in Still |
| Render | Shots, in Final |
| Finish | Film |

Story, Shots, Film and Characters each have **one control panel on the right**. There is no Board, dashboard, node canvas or settings page in Version 1, and no second or floating panel.

If `BUILD_PLAN.md` still says there is no side panel, this file is newer and wins.

### 2.1 First and Later

Controls in section 5 are marked **First** or **Later**.

- **First:** build it in the phase that builds its screen.
- **Later:** build it only when every First control on that screen works.
- **Needs a check:** test on real renders that the model follows it. If it does not make a clear, repeatable difference, drop it and write that in `doc/decisions.md`.

---

## 3. Visual style

A neutral grey room for looking at pictures. The interface stays grey, black and white so it never competes with the film or changes how its colours look.

### 3.1 Colours

| Token | Value | Use |
|---|---|---|
| `ground` | `#F3F4F4` | Page background, and fields inside the panel |
| `surface` | `#FFFFFF` | Control panel, prompt boxes, selected option |
| `quiet` | `#E3E5E5` | Option group background, quiet buttons |
| `track` | `#D5D8D9` | Timeline blocks |
| `ink` | `#17191A` | Text, main button, play buttons, sliders, spoken lines in Shots, selection outline, playhead |
| `ink-soft` | `#55595B` | Secondary text |
| `hint` | `#6B7072` | Placeholder text, on white only |
| `line` | `#7A7F81` | Dashed outline of an empty slot |
| `attention` | `#9A4A00` | **Out of date** only |
| `problem` | `#A3211A` | **Failed** and errors only |

Text colours were checked at 4.5:1 or better on their backgrounds. Do not add gradients, shadows, coloured buttons or decorative icons. Version 1 has a light theme only.

### 3.2 Type

Font: **Geist** (Google Fonts, weights 400, 500, 600), then `system-ui, sans-serif`. Host the font files with the app.

| Use | Size / line height | Weight |
|---|---|---|
| Start question | 40 / 46, letter spacing -0.02em | 500 |
| Page or scene title | 28 / 34, letter spacing -0.01em | 500 |
| Dialogue, idea text | 20 / 28 | 400 |
| Action lines | 17 / 25 | 400 |
| Everything else | 15 / normal | 400, or 500 for buttons |
| Control panel, small labels | 14 / normal | 400, 500 for tabs, or 600 for names |
| Timeline blocks | 13 / normal | 400 |

Use sentence case everywhere. Times use tabular numbers.

### 3.3 Size and shape

| Item | Value |
|---|---|
| Spacing steps | 4, 8, 12, 14, 16, 20, 24, 28 px |
| Start width | 688 px, including 24 px side padding |
| Story and Characters, largest width | 1240 px, including 28 px side padding |
| Shots and Film, largest width | 1400 px, including 28 px side padding |
| Control panel, smallest width | 420 px in Shots and Film, 400 px in Characters, 360 px in Story |
| Scene list in Story | 176 px |
| Control height | 44 px for main buttons and tabs, 40 px for fields in the panel |
| Slider row | 32 px high: 112 px label, slider, 58 px value |
| Timeline rows | 56 px for shots, 28 to 30 px for the others |
| Corners | 12 px panels and boxes, 10 px pictures and buttons, 8 px fields, 6 px timeline blocks |
| Selected item | 2 px `ink` outline, 2 px gap |

At 1280 x 800, Shots and Film must fit **without scrolling**. On larger windows, the picture may grow, but the panel and timeline must stay visible. If a scene has too many actor rows to fit, only the timeline rows scroll.

### 3.4 Motion

Only three uses: a 120 ms fade when Sketch, Still and Final change, a 150 ms fade for messages, and the moving playhead. Turn the fades off when the system asks for reduced motion.

---

## 4. Shared parts

### 4.1 Top bar

- Left: film title. It links to Start. Double-click to rename.
- Centre: **Story, Shots, Film**. The current place is bold ink. The others are `ink-soft`.
- Right: **Characters**.
- All three places are always open. If something is missing, the place explains it (section 7).

### 4.2 Prompt box

A single text box. It exists on Story, Shots and Characters. In Shots it is at the bottom of the control panel, and it applies to the open tab first.

1. The user types a change and presses Enter.
2. While it is being understood, the box stays readable and shows "Working".
3. **Free changes** apply at once. A message appears: "Sketch updated. Undo".
4. **Changes that affect finished shots** show one line before applying: "2 finished shots will be out of date. Apply / Cancel".
5. If the request is unclear, ask one short question in the same place.
6. If it touches a locked value, say so: "The camera is locked. Unlock it to change it".

It never opens a chat window or keeps a visible chat history.

### 4.3 Messages

Short text appears beside the main button, never as a pop-up. Only two dialogs exist: deleting a film or character, and confirming an update that will use GPU time (section 5.5).

### 4.4 Undo

`Ctrl/Cmd + Z` and `Shift + Ctrl/Cmd + Z` work everywhere. The latest change also shows an Undo link for 8 seconds.

### 4.5 Control panel

- White, on the right, at the same height as the picture. It never covers the picture.
- Tabs at the top, except in Story. The open tab has a 2 px `ink` line.
- Menus and text fields first, in two columns. Sliders below them.
- Every slider shows its name, value and unit. Click the value to type a number. Double-click the slider to return to its starting value.
- Selecting something in the picture or timeline opens the right tab.
- At most **four menus or fields and five sliders** in one tab. If a new control does not fit, replace one.

### 4.6 Lock

**Lock these settings** protects one tab for one shot, or for the scene in Light. It is saved as `pins` in the film document.

- Typed changes and AI suggestions must not change locked values.
- The user can still move the controls by hand.
- A value changed by hand is pinned by itself, as the plan says. The lock box is ticked when every value in the tab is pinned.

---

## 5. Screens

### 5.1 Start

Contents, from top to bottom:

1. The question "What is your film about?"
2. One white box with the label "An idea, a script, or a description of each scene", a text area, a Length menu (1 minute, 2 minutes) and **Write the story**
3. "Continue", followed by the names of up to five recent films

Behaviour:

- The app decides whether the text is an idea, a script or scene descriptions. Do not ask the user.
- After the click, go to Story at once and show lines as they arrive.
- Empty text disables the button.

### 5.2 Story

Three columns: scenes, script, line panel.

**Scenes (left).** One button per scene, such as "1. Kitchen, night", then **Add a scene**.

**Script (middle).** It reads like a script page.

- The title is the place and time. Click it to edit it. The length, such as "About 14 seconds", is beside it.
- **Action lines** are grey text. **Dialogue** shows the speaker's name, a delivery note such as "nervous, slow", and the line.
- Click a row to select it. The selected row has a white background and an `ink` outline. The panel shows its settings.
- Below the script: Add line, Add action, Move up, Move down, Remove.
- Then the prompt box.

**Line panel (right).**

| Control | Values | Changes | Build |
|---|---|---|---|
| Play | | Nothing | First |
| Takes | Take 1, 2, 3 and New | Voice, lips, timing | First |
| Line | Text | Voice, lips, timing | First |
| Character | From the library | Voice, and shots that show the speaker | First |
| Emotion | Nervous, Calm, Happy, Sad, Angry | Voice, lips, timing, face and acting | First |
| Pause before | 0 to 3 s | Timing | First |
| Pace | 60 to 140% | Voice, lips, timing | First |
| Volume | 0 to 100% | Film sound only | First |
| Strength | 0 to 100% | Voice, lips, timing, face and acting | Later |
| Pitch | -10 to +10 | Voice | Later |

An action line shows only its text and **Length** (1 to 10 s).

- The main button, **Set up the shots**, is at the bottom of the panel.
- New takes are made only when the user asks. Old takes are kept.
- While a voice is being made, the play button shows a spinner. The text stays editable.
- Playing one line stops any other.

### 5.3 Shots

The most important screen. The picture is on the left, the control panel is on the right, and the scene timeline is below both.

#### Picture

- 16:9, with the spoken line as a caption at the bottom.
- Under it: **Sketch / Still / Final** on the left, and a short note and the main button on the right.

**Sketch, Still, Final** are three versions of the same moment, in the same place:

- **Sketch:** the live grey 3D scene. Space plays it.
- **Still:** the realistic first frame.
- **Final:** the finished video.

A version that does not exist yet is disabled. Changing the camera, acting or light always returns to Sketch.

**The main button and note:**

| Status in the plan | Timeline label | Note beside the button | Main button |
|---|---|---|---|
| `grey` | Sketch | About 3 min of GPU time | Make a still |
| Making a still | Sketch | Making the still | Working (disabled), with a Cancel link |
| `look_ready` | Still | About 12 min of GPU time | Approve and render |
| `look_approved` | Still | About 12 min of GPU time | Render |
| `queued` | Waiting | In the next batch: 3 shots, about 36 min | Cancel |
| `rendering` | Rendering | Rendering since 14:20, about 36 min for the batch | Cancel, before the batch has started |
| `done` | Done | About 12 min of GPU time | Render again |
| `out_of_date` | Out of date | What changed, for example "Camera changed" | Make a still, or Render if the still is still valid |
| `failed` | Failed | The reason in plain words | Try again, with the minutes |

- Minutes come from the server's estimate, and change with **Quality** in the Look tab. Never write a fixed number in the code. If nothing has been measured yet, say "Time not known yet".
- "Making a still" is not a status in the plan. The server sends the running still job with the shot, and the client shows this row while that job is active.
- **Batches.** Stills and videos are made in batches that a person starts. Waiting shots show one line above the timeline: "3 shots are ready to render, about 36 min. 21 hours left this week", with **Get the batch** and **Add results**. After "Add results", each shot changes to Still or Done.
- The app cannot see progress inside a batch, so never show a percentage or a countdown for it.
- "Approve and render" does both actions in one click, because the minutes are visible. In Still, a second quiet link says "Try another still".
- "Render again" is a quiet button (`quiet` background, `ink` text), since the shot is already finished. The clickable design shows it black. Follow this document instead.
- If a check in the plan finds a possible problem, the note says it simply: "The cup may have moved". The user can still continue.
- An out-of-date thumbnail **keeps the last good picture**. The label tells the user it is old. The clickable design switches it to the sketch. Follow this document instead.
- With two or more versions of a still or video, show "Version 2 of 3" with previous and next arrows under the picture.
- If more than one shot is out of date, show a line above the timeline: "2 shots are out of date. Update both, about 24 min". If their stills are out of date too, the button makes the new stills first, and the line then says "Approve 2 stills to continue". It never renders from a still the user has not seen.

#### Control panel

Tabs: **Camera**, one tab for each actor in the scene (by name), **Light**, **Look**. With more than three actors, use one **Actors** tab with a menu of names.

Each tab has its settings, then the lock and one extra action, then the prompt box at the bottom.

**Camera.** Extra action: Save as preset (Later).

| Control | Values | Build |
|---|---|---|
| Shot | Wide, Two people, Medium, Close-up, Over shoulder, Reaction, Detail | First |
| Focus on | Both, or one actor | First |
| Movement | Still camera, Push in, Pull out, Pan, Orbit, Follow | First |
| Lens | 24 to 100 mm | First |
| Height | -40 to +40 cm | First |
| Left or right | -40 to +40 cm | First |
| Move amount | 0 to 50% | First |
| Speed curve | Smooth, Even, Slow start, Slow end | Later |
| Movement: Handheld | Adds a small shake | Later |
| Soft background | 0 to 10 | Later, needs a check |

- Choosing a **Shot** sets a good starting lens: Wide 28, Two people 35, Medium 50, Close-up 65, Over shoulder 50, Reaction 65, Detail 85. The user can then change it.
- Height and Left or right are offsets from the position the shot type gives.

**Actor.** Extra action: Another take.

| Control | Values | Build |
|---|---|---|
| Line | Text, the same line as in Story | First |
| Emotion | Same list as Story | First |
| Action | Only actions the plan lists for this body type, for example Sit still, Small gestures, Put down cup, Look away, Nod, Stand up | First |
| Speaking pace | 60 to 140% | First |
| Pause before | 0 to 3 s | First |
| Position | Drag in the picture, or the slider | First |
| Strength | 0 to 100% | Later |

Hide Line, Speaking pace and Pause before when the actor does not speak in this shot.

**Light.** Extra action: Use in all shots.

| Control | Values | Build |
|---|---|---|
| Time | Night, Evening, Morning, Midday | First |
| Main light | Ceiling lamp, Window, Side light, Back light | First |
| Brightness | 0 to 100% | First |
| Fill the shadows | 0 to 100% | Later |
| Cool to warm | -100 to +100 | Later |

Light belongs to the **scene**, so a change affects every shot in it.

**Look.** Extra action: Variation, which makes a different still.

| Control | Values | Build |
|---|---|---|
| Style | Short text, such as "Warm, realistic drama" | First |
| Quality | Draft, Standard, Full HD. Changes the minutes and keeps the still. Show only the sizes that passed a real test | First |
| Match the look of | Another shot, or Nothing | Later, needs a check |
| Follow sketch | 40 to 100% | Later, needs a check |
| Skin detail | 0 to 100% | Later, needs a check |

Changing Look returns to Still, not Sketch, because the grey scene has not changed. The old still and video become out of date. Changing only **Quality** keeps the still.

#### Changing the picture directly

In Sketch only:

| Action | Result |
|---|---|
| Hover an actor or prop | Thin outline and name |
| Click an actor | Selected. The panel opens that actor's tab |
| Click a prop | Selected. The panel shows its name, Position, Turn and Remove |
| Drag it | It moves on the floor and snaps to marks |
| Arrow keys | Move the selected item a small step |
| Drag the empty background | Orbits the camera. The Camera sliders follow |
| Scroll | Changes the lens |
| `Esc` | Clears the selection |

No arrows or rings are drawn over the picture. An item moved by hand is locked automatically. Its lock is ticked in the panel.

#### Scene timeline

- A play button, the time, the scene name, then Add shot, Split, Duplicate, Remove.
- One row for **Shots**, with a thumbnail, number, name and status. One row for each actor. One row for **Camera**.
- Spoken lines are `ink` blocks. Actions and camera moves are `track` blocks.
- Click any block to jump there and open its settings in the panel.
- Drag the edge of a shot to change its length. The limit is about 5 seconds. Past it, suggest Split.
- The rows show the plan's beats. Moving a beat moves everything after it.
- With several scenes, show one scene at a time. The scene name is a menu.

### 5.4 Film

The picture is on the left, the control panel on the right, and the film timeline below.

**Under the picture:** play button, time, a note such as "Shot 3 is still a sketch", and **Export film**.

**Control panel:**

| Tab | Control | Build |
|---|---|---|
| Shot | Trim start, Trim end | First |
| Shot | Starts with, Ends with: Cut, Fade, Fade from or to black. Fade length 0 to 2 s | First |
| Shot | Open in Shots | First |
| Sound | Music: choose a file or None | First |
| Sound | Levels for Voices and Music, 0 to 150% | First |
| Sound | Room sound and its level, Lower for voices | Later |
| Colour | Look: Natural, Warm film, Cool night, Black and white | First |
| Colour | Brightness, Contrast, Colour, Cool to warm, Film grain | Later |
| Colour | Apply to: Whole film, This scene, This shot | Later. Whole film first |
| Export | Size: 1080p, 720p | First |
| Export | Show captions in the video | First |
| Export | Shape: Wide 16:9, Cinema 2.39:1, Square, Tall 9:16 | Later. Wide first |
| Export | Also save each shot as its own file | Later |

Each tab has **Reset**. It resets only that tab.

**Film timeline:** rows for Shots, Voices, Music and Sounds. Above them: Split, Duplicate, Remove, Add sound, Add title and a Zoom slider. Sounds, Add sound and Add title are Later.

- Shot widths follow their length. A shot without a finished video plays its sketch.
- Click a shot to jump there and open its settings. Double-click opens it in Shots.
- Drag a shot to move it. Drag its edges to trim. A trim cannot cut into a spoken line without a warning.
- Voices follow their shots and cannot be moved separately in Version 1.
- The empty music row says "Add music".
- Nothing on this screen makes a shot out of date or uses GPU time.
- **Export film** always works. If needed, it says first: "1 shot is still a sketch, and 1 is out of date. Export anyway / Go to shots".
- During export, the button shows progress. Then it becomes **Download**.
- 1080p from a Standard shot is enlarged, not rendered again. Say so beside the menu.

### 5.5 Characters

**Library (left).** A prompt box, "Describe someone new", with **Create**. Below it, a grid of portraits with a name and "In 1 film" or "Not used yet". The selected portrait has the `ink` outline.

**Character panel (right).**

| Tab | Control | Build |
|---|---|---|
| Appearance | Name, Version | First |
| Appearance | Face and hair, Clothes (short text) | First |
| Appearance | Age | First |
| Body | Type: Person, Robot, Upright animal, Object | First. Only types the plan supports |
| Body | Height | First |
| Body | Build, Way of moving | Later |
| Voice | Voice, with a play button | First |
| Voice | Pace | First |
| Voice | Usual mood, Pitch, Roughness | Later |

At the bottom: **When I save, update**, then **Save as version 3**.

- The menu says: Nothing, keep finished shots / This scene / The whole film. Nothing is the default. The last two show the number of shots and the minutes: "The whole film: 4 shots, about 48 min".
- Hide this menu if no film uses the character. Show This scene only when Characters was opened from a scene.
- Saving never replaces an old version. Choosing an old version in the menu shows it.
- A name change does not make a new version.
- Appearance changes make a new portrait first. The user sees it before saving.
- **Main button:** Save when a character has changes. Otherwise Create. The other one is quiet. The clickable design shows both black. Follow this document instead.

Creating someone:

1. Show the first portrait. The buttons are **Use this one** and "Try another".
2. Choose a voice from three short samples.
3. The character appears in the grid, selected, with its panel open.

### 5.6 What each control changes

The interface tells the user the result of a change at once, beside the main button: "Sketch updated", or "2 shots are now out of date".

| Change | Goes out of date | Still valid |
|---|---|---|
| Camera tab | This shot | Other shots |
| Position, Action, Emotion | Shots that show the change | Other shots |
| Line, Pace, Pause before | Voice, and shots whose timing or lips change | Shots whose sketch is unchanged |
| Light tab | Every shot in the scene | Other scenes |
| Look tab | This shot's still and video | Its sketch |
| Quality only | This shot's video | Its sketch and still |
| Volume, and anything in Film | The exported film | Every shot |
| Character saved with "Nothing" | Nothing | Everything |

- The server decides, using the hashes in `BUILD_PLAN.md`, section 9. The client may only guess for a quick message.
- While a slider is being dragged, update the picture only. Save **one** change when it is released, so Undo returns the whole drag.
- A change never starts GPU work by itself.

---

## 6. Words

Use the same word for the same thing everywhere.

| Say | Never say |
|---|---|
| Sketch | Grey clip, clay, blockout, previs |
| Still | Look frame, keyframe, reference |
| Final | Output, generation, inference |
| Render | Generate, run, submit job |
| Out of date | Stale, dirty, invalid |
| Try again | Retry job, regenerate with new seed |
| Locked | Pinned |
| Movement | Camera animation |
| Strength | Intensity, weight |
| Follow sketch | Control strength, conditioning |
| Soft background | Depth of field, aperture |
| Variation | Seed |

Buttons start with a verb. Messages say what happened and what to do next. No exclamation marks, no "Oops", no jokes in errors.

---

## 7. Empty, waiting and error states

| Situation | What the user sees |
|---|---|
| No films yet | Start without the "Continue" line |
| Story is being written | Lines appear one by one. "Writing" beside the main button |
| Shots opened before a story exists | "Write the story first", with a link to Story |
| 3D scene is loading | `quiet` background and a thin progress line. No fake picture |
| Film with no finished shots | The sketch film plays normally |
| Still or video failed | The last good version, the reason, and Try again |
| Weekly GPU hours are used up | "No GPU time left this week. It resets on Saturday. You can keep editing." The day comes from the server |
| Connection lost | "Offline. Trying to reconnect." in the top bar. Editing pauses |
| Edited in another tab | "This film changed in another tab. Reload" |
| Unsupported browser | "Shot Studio needs WebGL 2. Try a recent version of Chrome, Edge or Safari." |

Never lose typed text because of an error.

---

## 8. Keyboard, accessibility and small screens

| Key | Action |
|---|---|
| `Space` | Play or pause, when no text box is focused |
| `Left`, `Right` | Previous or next shot. With an actor or prop selected, moves it. On a slider, changes it |
| `1`, `2`, `3` | Sketch, Still, Final |
| `/` | Go to the prompt box |
| `Ctrl/Cmd + Z` | Undo |

- Use real buttons, links, labels and menus. Every control has a visible focus outline: 2 px `ink`, 2 px gap.
- Status is always written as text, never shown by colour alone.
- Announce status changes with a polite live region.
- Dragging always has another way: a slider, a menu or arrow keys.
- Tabs in the panel and blocks in the timeline can be reached and opened by keyboard.
- Slider values are read aloud with their unit, for example "65 millimetres".
- Captions are on by default.
- On narrow windows, the panel moves below the picture and the timeline scrolls sideways. Phone layouts are out of scope for Version 1.

---

## 9. Building it

- React with Tailwind. Put the tokens from section 3 in the Tailwind theme. Do not write raw hex values in components.
- shadcn/ui may be used for menus and dialogs, restyled with these tokens.
- Suggested shared components: `TopBar`, `PromptBox`, `MainAction`, `VersionSwitch`, `ControlPanel`, `SliderRow`, `SelectField`, `LockBox`, `ShotThumb`, `StatusText`, `Picture`, `Timeline`, `CharacterCard`, `InlineEdit`.
- Use one `Timeline` component for Shots and Film. Only the rows differ.
- Describe panel controls as data: label, type, range, unit, starting value and document path. Dragging, sliders and the prompt box all send the same typed operation for that path.
- `MainAction` gets its label, note and minutes from one function, `nextStep(shot)`. Test it against every row of the table in section 5.3.
- Only one full Three.js scene is live at a time. Thumbnails use saved images.
- Playing the film swaps between ready video elements and the live sketch without a black frame.

| Plan phase | Screens to build |
|---|---|
| 3 | Top bar, a simple Start, Shots in Sketch, direct dragging, scene timeline. Camera, Actor and Light tabs, First controls |
| 4 | Still, Final, main button logic, minutes, batches, errors. Look tab, First controls |
| 5 | Film: First controls and timeline |
| 6 | Out-of-date labels, "Update both", versions |
| 7 | Characters: First controls and versions |
| 8 | Full Start and Story writing, prompt box everywhere |

Story needs a basic version in Phase 3 with editable lines, the First controls in the line panel, and play buttons. AI writing is added in Phase 8.

### 9.1 Fields for the First controls

These are now in the film document in `BUILD_PLAN.md`, section 8.2, and in the hashes in section 9:

| Control | Field |
|---|---|
| Lens, Height, Left or right | `camera.overrides.lens_mm`, `height_m`, `side_m` |
| Time, Main light, Brightness | `scenes[].lighting` |
| Actor position | `start_state.<actor>.offset`, metres from the mark |
| Volume of a line | `delivery.volume`, used only in the film mix |
| Chosen voice take | `voice_artifact_id` on the line |
| Quality | `shots[].quality`, mapped to the frame sizes in section 6.2 of the plan |
| Fades, music, sound levels, colour look | `timeline` and `style.grade` |
| Export choices | Sent with the export request, not stored in the film |

---

## 10. Acceptance checklist

- [ ] Each screen has exactly one main button
- [ ] Shots and Film fit in 1280 x 800 without scrolling, with every tab open in turn
- [ ] Every visible control changes the sketch, the voice, the render or the export
- [ ] Dragging, sliders and typed changes give the same result for the same value
- [ ] A locked tab is not changed by a typed request
- [ ] One slider drag is one Undo step
- [ ] A film can be made without opening any tab except the first
- [ ] No action that uses GPU time is possible without visible minutes
- [ ] Every status in the plan has a label, note and button
- [ ] No technical words from section 6 appear in the interface
- [ ] All controls work by keyboard, with a visible focus outline
- [ ] Text contrast is at least 4.5:1
- [ ] Every state in section 7 was seen working, not only designed
- [ ] Five people who have never used 3D software can finish this task without help: *write a two-line scene, change one camera, and approve a still*

---

## 11. Not decided yet

- [ ] Which "needs a check" controls the video model really follows (section 2.1)
- [ ] A drawn design for the prop panel and for scenes with more than three actors
- [ ] Sign-in screen. Until then: email, password and one button, in the Start style
- [ ] How a second location is added when the user does not write it in the story
- [ ] Whether the film title needs a menu for rename, copy and delete
