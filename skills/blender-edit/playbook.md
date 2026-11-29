# Video-editing playbook (code-driven: ffmpeg / MoviePy / Pillow / headless Blender 5.3)

Source tags: [finzar] = finzar "Edit YouTube 2026" + "Editing in Blender"; [Isaac]; [vidIQ]; [Gavin] = Gavin Herman 7 levels;
[InsideTheEdit] = pacing; [Wintermute] = 5 Blender mograph effects; [Ducky3D] = trailer title; [TeamMiracles] = Kurzgesagt 2D.
"(inferred)" = my translation of a source idea into code, not a number stated by the source.
Sources give few hard numbers for hooks/zooms/ducking; where absent, values below are marked as defaults to tune.

## 1. Hook and structure
- Intro must state the what, the how and the why of the video. [finzar]
- Intro is where the flashy work goes: 3D text, animation, sound design. Keep it simple and smooth, then layer extras on top. [finzar]
- Write a "visual hook" for the muted hover-preview: first frames must catch the eye with no audio (scene change, odd angle, lens flare, big motion/timer). Do not need to be flashy; must match the niche. [vidIQ]
- Hook is decided in writing, visual hook in editing; both are needed. [vidIQ]
- An edit cannot save a boring script/idea. Check "would a stranger click this?" before editing. [Isaac]
- Add a secondary story line (deeper "short film" running beside the main video) and build visible progress start to end. [Isaac]
- Recurring visual that builds across the video (e.g. a pyramid assembling as steps progress) gives a sense of achievement. [Gavin]
- Place the "treasure" shot (e.g. sunset) at the end as payoff (speed ramp) rather than mid-video where it breaks immersion. [Gavin]
- Retention reality: ~40% of viewers left within 30 s on a 13-min video that still hit 1M views; attention is re-earned constantly on YouTube. [Gavin]
- Voiceover turns dead gameplay into story; montage-with-music-only is "boring as hell". Narrate what is happening and why it matters. [finzar]
- Chronological cut for challenge/vlog formats; "juiciest parts" cut for plain gaming videos. [finzar]
- Match edit style to content: educational = cleaner/restrained; entertainment = faster, motion, intensity. Mismatch reads as untrustworthy. [Gavin]
- Order of work: script -> voiceover (cut pauses) -> music right after VO -> layer footage/images/screen-recs per script -> animations -> sound design -> color. [Isaac]
- Color-code the script by element type (6 categories) and gather assets per line before opening the editor. [Isaac]
- Do a second pass after the rough cut: add, then cut everything not serving the main goal. Ship "good enough"; one video took 60 days of perfectionism. [Isaac]

## 2. Pacing and cutting
- Measured average shot length: [Isaac] 3.7 s (359 cuts / 22 min), [vidIQ] 3.9 s, [Gavin] 4.0 s, [finzar] 5.2-7.4 s. Reference: modern films ~2.5 s/cut vs ~12 s in the 1930s. [Gavin]
- Static talking head: viewer's brain "dims" within seconds (neural adaptation). Reset with angle change, jump cut, or new visual. [Gavin]
- Too many/wrong interruptions push viewers away; unpredictable-fast editing is exhausting. Keep a learnable rhythm. [Gavin]
- Two basic cuts: cut-in (tighter) and cut-back (return to wide). Use them on every new sentence/point to keep momentum. [vidIQ]
- Pacing must vary (rollercoaster). Per scene decide: emotional destination -> tempo (slow/medium/fast) -> where and why it changes. Random pace changes = amateur. [InsideTheEdit]
- Slow = reflective/emotional impact; fast = tension/urgency. [InsideTheEdit]
- Four drivers of tempo, cumulative: cut speed; action in frame; subject distance (extreme wide feels slower); camera movement (static/pan/crash zoom). [InsideTheEdit]
- Short-form = simple and fast; long-form = complex and varied. [InsideTheEdit]
- Cut when the shot has delivered its value: long enough to be understood, then move. [Gavin]
- "People don't have shorter attention spans, they have higher standards": do not cut all space; make each pause worth waiting for. [Isaac]
- Dialogue/sketch: J-cut (audio leads picture) with overlapping lines for an overwhelming/intense scene. [finzar]
- Dramatic tension: leave a hold (empty space) after a big line before the reaction. Gap length is not given in the source (default ~0.5-1.0 s, tune). [finzar]
- Cut to the beat: place cuts on snare/kick; off-beat cuts "feel wrong". Stopping music abruptly then restarting adds tension. [finzar]
- Pre-cut on music beats optionally; Isaac adds music before picture edit to make beat cuts. [Isaac]
- Alternate A-roll with B-roll so viewers are not stuck on a face; skip B-roll if it does not fit. [vidIQ]
- Plain text on black background as a pacing/reset beat between segments. [Isaac]
- Sources disagree on pace: Isaac/Gavin/vidIQ favor ~4 s average; InsideTheEdit says variation matters more than speed. Use ~3-4 s average for Shorts/entertainment with deliberate slow beats.

## 3. Zooms and camera moves
- Zoom = Scale + Position keyframes (Transform). Start keyframe, move forward, set end; then smooth the bezier so it eases (linear = not smooth). [Isaac]
- Scale and position keyframes must share identical velocity curves or the zoom "crosses over" and wobbles. In code: drive scale and offset from the same eased t. [finzar]
- Keep the focal point at the same screen spot across cuts and zooms (center, eye-line, or rule-of-thirds guides). [Isaac]
- Guide the eye: every cut answers "where do I look now?"; zoom into the thing being talked about. [Gavin]
- Camera moves in post: push-in, pull-out, pan, zoom, and fake handheld shake on a static shot. [vidIQ]
- Ease out on entrance (speed front-loaded, settles) and mirror the curve on exit. [finzar]
- Letterbox: crop top and bottom ~15 (Premiere crop %); keyframe 0->15 with ease-out on the first keyframes and ease-in on the last to build tension. [finzar]
- Defaults to tune (not stated): zoom 100%->110-120% over 0.3-0.8 s ease-out on punch-ins (inferred).

## 4. Captions and text
- Three text uses: (1) captions only where something important is said, not constant; (2) center text for emphasis with own color/glow; (3) text embedded in the scene (on a screen/wall). [Isaac]
- Pop animation preset: Scale 70% at frame 0 -> 110% at +7 frames -> 100% at +5 more frames; smoothed keyframes; add glow or glitch. [Isaac]
- Save text+animation as a preset and reuse for consistency. [Isaac] ("Pop subtitles" also used by finzar.)
- Subtitle/title card is plain text with transform keyframes (position, rotation, scale). [finzar]
- Highlight the exact words being read when quoting an article so eye and ear stay synced. [Gavin]
- Brand text settings (font/colors) to channel identity. [Isaac]
- Blurred boxes then zoom-in reveal for step-by-step flowchart animation (boxes connected by arrows). [Isaac]
- Animation primitives: typewriter on text, trim-paths on shapes, glow on top. [Isaac]
- 3D title: see section 7 (Ducky3D recipe).

## 5. Sound design and music
- Sound design is "half of viewer immersion"; wrong sound design can be worse than none. [Gavin]
- Three core SFX: whoosh, riser, impact; add keyboard, clicks, gears, clock, memes as needed. [Isaac]
- Whoosh on every moving PNG/image: entrance, sway, point, exit ("everything moves through thick air"). [finzar]
- Risers/slow builds + one-note creeping ambient music for tension; riser signals "something big next". [finzar]
- Sound-design with all other tracks muted, then lower SFX volume so they don't annoy. [Isaac]
- Volume steps: adjust in 6 dB increments for noticeable changes; never clip into red. [finzar]
- Effort scale: a 5-min vs 30-min SFX pass is clearly audible (finzar demo) - budget time for audio. [finzar]
- Diegetic (footsteps, rain, voices) for realism + non-diegetic (music, narration). Sources: Epidemic Sound named by [Isaac], [Gavin]. [Gavin]
- Music is foundational: sets pace and emotion; music volume set relative to the VO. Ducking dB value not given in any source (default: music about -18 to -22 dB under VO; tune by ear). [Isaac]
- Music-matching genre: e.g. 80s synth song + analog film filter. [finzar]
- ffmpeg code hint (inferred): sidechaincompress=threshold=0.05:ratio=8:attack=20:release=400 for ducking; amix of SFX stems with per-stem volume.
- Blender VSE audio has only volume/EQ/fade, no reverb; do audio in ffmpeg instead. [finzar]

## 6. Visual polish (color, transitions, overlays, B-roll)
- Per-clip color correction: exposure, contrast, saturation (Lumetri in the source). In ffmpeg: eq=contrast/saturation/brightness or curves. [Isaac]
- Overlays = black-background videos in "Screen" blend (light leaks, electric, dust). Use as highlights, transitions, texture. In ffmpeg: blend=all_mode=screen. [Isaac]
- Light leaks as transitions; preset packs for slide/shake/zoom/rotate transitions. [Isaac]
- Effect shortlist: glow, 3D, transform, blur, mosaic. Don't use an effect just because it exists; complement what is said. [Isaac]
- Transitions on an adjustment layer so they cover text/PNG layers too (Mirror effects on cut-up adjustment strips). [finzar]
- PNG used as a transition; PNG character animated to point at things (slide in, point, slide out). [finzar]
- AI-generated head/logo composited on a stock image as a recurring "character". [Isaac]
- Render a higher-res animation when you plan to zoom into it in the edit, else it blurs. [Isaac]
- Project settings used: 1920x1080 at 60 fps. [Isaac]
- Speed ramp for payoff shots. [Gavin]
- Educational maps: animate movement instead of static maps. [Gavin]
- Lens flare / backyard scene change used in visual hook intros. [vidIQ]
- Blender VSE is a poor editor (no clip preview, lag, hard keying); use ffmpeg/MoviePy for the cut and Blender for 3D/mograph only. [finzar]

## 7. Blender motion graphics recipes (only what the videos show)
General render defaults seen:
- Mograph scenes: Eevee, darkened world, top view (numpad 7), camera set orthographic. [Wintermute]
- Emission shader on everything; flat single color or analogous colors for panels. [Wintermute]
- Bloom/glow optional (Wintermute said little difference); keep Boolean add-on (BoolTool) enabled. [Wintermute]

Square spirals [Wintermute]:
- Plane -> inset in edit mode -> delete center = square ring.
- Single vertex at center, extrude, Screw modifier; keyframe Screw angle 0 at frame 0 -> 360 at frame 60.
- Solidify modifier (increase thickness) to make a "pipe"; Boolean Intersect (BoolTool Ctrl+Shift+B-style) with the ring to cut it.
- Duplicate objects; offset keyframes slightly in dope sheet for staggered spirals.

Motion trails [Wintermute]:
- Bezier curve path (top view, extrude with E, tweak handles). Circle (fill) at origin, Curve modifier targeting path.
- Animate location along X only (start/end keyframes); animate X scale for stretch along the path.
- Smooth: Subdivision modifier (set both viewport and render levels); raise curve resolution (preview + render).
- Color: Geometry input Position -> separate/map X -> Color Ramp (author calls this "abuse"; results vary).

Starbursts [Wintermute]:
- Cube + Array modifier (offset spaced) bent along a circle via Curve modifier; apply both; assign top 2 verts to vertex group "outer".
- Add empty circle curve; Hook modifier on the outer vertex group to that circle; animate Hook strength 0 -> 1 (at edge) -> 0 for burst.
- Scale-keyframe particles in; stagger copies by duplicating the circle and shifting keyframes.
- Fade: Mix Shader of Emission + Transparent BSDF, factor 0->1 keyframed; material Blend Mode must be Alpha Blend in Eevee (works in Cycles regardless). Give copies separate materials (press the number next to the material name) so fades are independent.

Bar scene transition [Wintermute]:
- ~5 planes, origin at bottom, pressed together; one empty controlling them; vertex group "hook" (top 2 verts) with Hook modifier at varying strengths per bar so a single empty keyframe staggers them. Keyframe empty location start (hidden) -> end (shown). Flat emission color.

Panel split transition [Wintermute]:
- Plane scaled to cover camera frame plus margin; Knife (K), cut through middle with V to separate halves. Keyframe location frame 0 to frame 20, moving halves out of camera bounds with origin on frame corners. Parent to an empty (important for duplication). Duplicate, shift keyframes in the timeline for a stagger; keep end keyframes at about the same time; analogous colors.
- Summary tools: Hook modifier (move part of mesh), Boolean (show/hide parts), Curve modifier (path), Emission+Transparent with Alpha Blend (opacity). [Wintermute]

Cinematic title (Ducky3D) [Ducky3D]:
- Text object, font (free "Avalors"), Tab to type, R X 90, extrude thick, convert to mesh.
- Remesh modifier (Sharp), remove disconnected pieces on, apply, to fix topology.
- Enable Cell Fracture add-on (F3 search). Draw annotations in Front view where cracks should be (more annotations = more pieces). Source: annotation pencil, 1000 particles (250-500 on a laptop), noise, recursion 2, size random. ~683 pieces resulted. Move shards into a collection "cell".
- Geometry Nodes on a plane: Collection Info (cell collection, Separate Children ON) -> Set Position with offset from Combine XYZ driven by Random Value on Y; Rotate Instances with Random Value (vector).
- Animate: 300 frame timeline, animate 250. Key the random-value/offset inputs at frame 1 and frame 250 to 0 so shards fly in and settle; camera flies backward/forward on Y with keyframe at 250; rotate text to rest at frame 250 (value 0).
- Particles: plane -> Geometry Nodes: Cube -> Mesh to Volume -> Distribute Points in Volume -> Instance on Points (icosphere, scale ~0.05); raise density.
- Materials: "glass" (transmissive) and "particle" (emissive blue, strength 10) via Set Material nodes. Glass shading: Color Ramp -> Emission, Layer Weight (Facing) as the factor, copy emission color from particle; lower roughness; world background black.
- Camera depth of field with focus on object (Empty), f-stop 3 (tried 2.3, 2.8, settled ~3).
- Cycles, 300 samples; Light Paths: all low except Volume 0, turn off reflective/refractive caustics; no denoise (author preference).
- Compositor (use nodes): Glare node, type Fog Glow, mix lowered a few points.
- Output 1920x1080; render as PNG sequence then encode (or FFmpeg video MP4 at medium to perceptually lossless).

Kurzgesagt-style 2D vector scene [TeamMiracles]:
- Top-down orthographic camera, Eevee. Shapes = Bezier circles (curves) with a color material, grouped into collections (reference images as planes in a locked "reference" collection). Layer depth by moving shapes on Z.
- Bendy legs: circle, bevel middle verts, extrude legs, then ~20-30 edge loops; IK rig with 2 bendy bones, Automatic Weights, remove other vertex groups to avoid stray deformation.
- Parent shape bones: eyes/hair/beak -> neck -> body; wings/tail -> body; Ctrl+P > Bone in pose mode.
- Animate grass/clouds/water ripples with scale/rotate/move from top view only.
- Lighting: one Sun lamp straight down, Specular 0, shadows off. Color Management view transform Filmic -> Standard (gamma optional). Camera orthographic; zoom via Orthographic Scale (Z move has no effect). Eevee, motion blur optional. Output: FFmpeg video, MPEG-4.
- Blender 5.3 note (inferred): "Filmic" and "Specular" settings may be renamed in newer versions; verify in bpy before scripting.

## 8. Retention checklist (run before export)
- First 1-3 s: strong visual hook that works muted. [vidIQ]
- What/how/why stated early. [finzar]
- Average shot ~3-4 s with a few deliberate holds; every pace change has a reason. [Isaac][InsideTheEdit]
- Every cut and zoom keeps focal point steady. [Isaac][Gavin]
- Zoom curves eased; scale and position share one curve. [finzar]
- Text only on key lines; pop preset 70->110->100%. [Isaac]
- Whoosh on every moving graphic; riser before big beats; impacts on hits; SFX quieter than VO. [finzar][Isaac]
- Cuts land on music beats where music plays. [finzar]
- Music present and level set under VO. [Isaac]
- B-roll/overlay variety every few seconds; no unmotivated favorite shots. [vidIQ][Gavin]
- Edit style matches the content type/audience. [Gavin]
- Color pass done per clip. [Isaac]
- Ending payoff shot / closure; publish when good enough. [Gavin][Isaac]
