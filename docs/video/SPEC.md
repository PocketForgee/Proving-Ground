# SPEC: Proving Ground, over-the-shoulder screen recording

GOAL:    a judge understands how one task is invented, proved and graded, and remembers "it only ships tasks it can prove".
OUTPUT:  HyperFrames, 1920x1080, 30 fps. One continuous take: one desktop, no scene cuts.
TIME:    ~215 s (sum of scene lengths = voice + lead/tail), 6450 frames. Voice is the clock.
LOOK:    a real desktop. Wallpaper #EFE8DA with 1.3 px dots every 26 px (the project's own paper, from the deck).
         Taskbar 52 px, #F7F2E8, 1 px top rule #D8CFBF.
         Windows: 12 px radius, 1 px border rgba(43,40,56,.18), shadow 0 24px 60px rgba(43,40,56,.22), title bar 44 px.
         Terminal: ground #1E2440, text #E7F2DF, prompt #EDCB8A, pass #BBD2AE, fail-count #EBC0C9, JetBrains Mono 23 px / 1.5.
         Editor: ground #FFFDF8, sidebar #EFE8DA 300 px, gutter #A39C8E, JetBrains Mono 21 px / 1.55, Nunito UI 17 px.
         Browser: Chrome-like frame, real screenshots of docs/deck and evidence/report.
         Accent: amber marker band #EDCB8A at 55% height behind the line being discussed; one marked line at a time.
         Hand notes: Caveat 700 40 px #6F5DA8, at most one on screen, only on the moments that need a pointer.
OBJECTS: mouse cursor (white arrow, 1.5 px ink outline); terminal; code editor with file tree; browser with address bar.
MOTION:  camera zoom like a screen recorder: scale 1.0 to 1.35-1.8 toward the cursor, 0.9 s power3.inOut; hold while read.
         Cursor moves 0.55-0.9 s power2.inOut; click = 0.12 s scale dip to 0.82.
         Typing: one character per 0.045 s (set per character). Output lines arrive one per 0.06-0.12 s.
         Window open: scale 0.97 to 1 and opacity 0 to 1, 0.22 s power2.out (OS behaviour).
SHOTS:   hook (tree of a task) / gap (CHANGES.md, Choice line) / reveal (deck cover) / run (terminal) / novelty (run_summary.json)
         / instruction / tests / patch / docker (pytest counts) / harbor (job.log, reward.txt) / prover (proof json)
         / five (report scroll) / numbers (report stats zoom) / rerun (README disclosure) / end (deck close, wordmark).
SOUND:   Kokoro af_heart voice at 1.0; key ticks under typing; click on cursor clicks; one whoosh on the end pull-back.
         Music bed slot at 0.12 (needs the HeyGen CLI for the free catalog).
BANNED:  dark void with floating cards; glow; gradients; three cards in a row; everything fading up; text moving while read;
         invented console output (every line on screen is a real file, real log or a real command);
         corner labels; logo docked in a corner.
QA:      frames at each scene's midpoint: the marked line is readable at 1080p; nothing overflows its window.
