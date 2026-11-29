# Overview video

The one-minute video at the top of the README (`docs/media/overview.mp4`, and `overview.gif` for inline playback). Everything in it is real: the terminal part is `make install` on a fresh clone, the app part is screenshots of the running stack.

## How it is made

1. **Terminal:** [VHS](https://github.com/charmbracelet/vhs) (`brew install vhs`) runs [`install.tape`](install.tape) on a fresh clone, as a separate Compose project so a running stack is untouched:
   ```bash
   git clone <repo> ~/nt-demo && cd ~/nt-demo                   # Colima: under $HOME
   cp docs/video/install.tape . && COMPOSE_PROJECT_NAME=nt-demo vhs install.tape
   COMPOSE_PROJECT_NAME=nt-demo docker compose down -v           # remove the demo project afterwards
   ```
   The tape presses Enter at every question: no NewsData key (demo dataset), no LLM, every 15 min, no Grafana. Nothing is spent.
   The installer's default ports must be free (stop the main stack with `make down` while recording; data is kept).
2. **App:** with the stack running and real data, [`shots.mjs`](shots.mjs) (Node 22, Google Chrome) takes 1440 px screenshots at 2x:
   ```bash
   H=1800 node docs/video/shots.mjs /tmp/shots http://localhost:3000/ http://localhost:3000/company/AMZN \
     "http://localhost:3000/ask?q=What%20has%20the%20news%20said%20about%20NVDA%3F" http://localhost:3000/board http://localhost:3000/status
   ```
3. **Edit:** [Remotion](https://www.remotion.dev) project in [`overview/`](overview). Put the recording in `overview/public/terminal.mp4` and the screenshots as `app-home.jpg`, `app-company.jpg`, `app-ask.jpg`, `app-board.jpg`, `app-status.jpg` (`public/` is gitignored), then:
   ```bash
   cd docs/video/overview && npm install
   npx remotion studio                                   # preview
   npx remotion render Overview out/overview.mp4 --crf=20
   ffmpeg -i out/overview.mp4 -c:v libx264 -crf 26 -preset slow -movflags +faststart -an ../../media/overview.mp4
   ffmpeg -i out/overview.mp4 -vf "fps=8,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" ../../media/overview.gif
   ```
   The speed of each part of the install is set in `overview/src/Terminal.tsx` (`CUTS`: source seconds, playback rate, caption). Parts that only wait run at 4x and say so on screen.
