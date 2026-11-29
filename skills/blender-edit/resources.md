# Tools and libraries for Shorts / YouTube editing (checked 2026-11-14)

Stars and last push from the GitHub API. "Installed" = ready on Jay's PC.

## Building blocks (use these)
| Repo | Stars | License | What for | Status |
|---|---|---|---|---|
| yt-dlp/yt-dlp | 207k | Unlicense | download sources, captions, heatmap | installed (winget) |
| ffmpeg (Gyan build) | - | GPL | everything: cuts, overlays, xfade transitions, loudnorm | installed |
| Zulko/moviepy | 15k | MIT | Python timeline editing | installed |
| Breakthrough/PySceneDetect | 5.4k | BSD-3 | find cuts/scenes in source videos | installed |
| WyattBlue/auto-editor | 5.9k | Unlicense | auto-remove silence/dead air | installed |
| SYSTRAN/faster-whisper | 26.7k | MIT | word-timed captions | installed |
| m-bain/whisperX | 25k | BSD-2 | tighter word alignment + speaker labels | used by the /watch plugin |
| Blender 5.3 | - | GPL | 3D titles, mograph, compositing (headless bpy) | installed |
| remotion-dev/remotion | 73k | custom (free for individuals) | React motion graphics, pop captions | needs Node.js |
| motion-canvas/motion-canvas | 19.8k | MIT | code-driven 2D animation | needs Node.js |
| gl-transitions/gl-transitions | 2.3k | MIT-ish | GLSL transition library | ffmpeg `xfade` covers ~50 built in |
| airbnb/lottie-web | 32k | MIT | After Effects animations (stickers, icons) | web/Remotion |
| mifi/editly | 5.6k | MIT | declarative JSON -> video edits | needs Node.js |
| mifi/lossless-cut | 46k | GPL-2 | instant lossless trims (GUI) | optional |

## Complete Shorts generators (study, don't blindly run)
| Repo | Stars | Note |
|---|---|---|
| harry0703/MoneyPrinterTurbo | 143k | topic -> script, stock footage, TTS, captions, music. Faceless style |
| Anil-matcha/AI-Youtube-Shorts-Generator | 6k | long video -> highlight Shorts (OpusClip alternative) |
| zhouxiaoka/autoclip | 10.4k | link -> auto clips (Chinese UI) |
| digitalsamba/claude-code-video-toolkit | 2.6k | Claude Code skills for script, voiceover, music, render |
| gyoridavid/short-video-maker | 1.5k | MCP server that builds Shorts with Remotion |
| darkzOGx/youtube-automation-agent | 5.2k | end-to-end channel agent (research -> upload) |
| jub0t/Concat | 17k | scriptable (JS) local video editor, beta, AGPL |

## Free assets (check each licence before use)
- Fonts: Google Fonts (OFL), plus Windows fonts already on the PC.
- Music: YouTube Audio Library (Studio -> Audio library), Pixabay Music.
- SFX: Pixabay Sound Effects, Freesound (CC0 filter), Mixkit.
- Footage/overlays: Pexels, Pixabay, Mixkit (free licences).
- Animations: LottieFiles free animations (check each author's licence).
