# "Toon explainer" Short style (studied from a 29M-view railroad story Short, 2026-11-14)

Private study only: the reference belongs to another channel. Use the style, never its story, script, audio or characters.

## What makes the style
- **Flat 2D characters in a 3D world.** Round white heads, sleepy half-lid eyes, tiny mouths, stick limbs, coloured vests, hats as identity (striped cap = worker, bowler = boss, top hat + monocle = tycoon). They are camera-facing billboards with a black outline and no shading, so they read instantly on a phone.
- **Saturated toon environments.** Layered red/orange canyon strata, deep blue water/abyss, bright blue sky with soft clouds, chunky props (steam loco, trestles, crane, gold pile, banner). Standard colour transform with medium-high contrast and low ambient light; AgX washes it out.
- **One camera that never stops.** About 12 set pieces in 11.7 s, linked by flights, whip pans, rises and dives with motion blur. Hard cuts happen on fast moves, so they read as one continuous take.
- **Narrator-led.** A storyteller VO carries everything. Each visual beat lands on the noun being said ("canyon", "deep", "bottom", "business").
- **One-word captions,** centred at ~70% height: white heavy sans, dark outline + soft shadow. Short function words merge with the next word ("into a", "so deep", "see the"). A 108% -> 100% snap on each word.
- **Expressions sell the beats:** smug, worried, shock, angry (head turns purple with steam puffs), wink for the villain.

## Pipeline (all local, scripted)
1. Script + VO first, with word timings from faster-whisper. Every camera key is planned from those times.
2. `toonchar.py`: draw each character pose/expression as a transparent PNG (or a numbered sequence for loops like sawing).
3. `railkit.py`: build the world in headless Blender (sky, strata walls, track with gaps + gravel, loco, trestles, crane, mesas, station, banners from Pillow PNGs, billboards that always face the camera).
4. Camera: key by **frame number**. Hold the last key of a shot (`hold=True`) and start the next shot 1 frame later. Never let two keys round onto the same frame.
5. Check 10-12 stills against the plan with `compare.py` before rendering everything (EEVEE ~1.5-2 s/frame at 540x960 with motion blur on the RX 6700 XT).
6. Compose with ffmpeg: upscale -> ASS captions -> VO/music/SFX -> loudnorm -14 LUFS.

## Files (study rebuild)
`C:\Users\Jayden . M\Videos\study\railroads\`: `gen_assets_seg1.py`, `seg1.py`, `captions_seg1.py`, `compose_seg1.ps1`, outputs `seg1_study.mp4` and `seg1_side_by_side.mp4`.
