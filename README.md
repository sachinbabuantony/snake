# Snake

Nokia-style Snake written in Python with pygame, playable in the browser via [pygbag](https://github.com/pygame-web/pygbag).

**Play:** https://sachinbabuantony.github.io/snake/

## Controls

| Key | Action |
| --- | --- |
| Arrow keys / WASD | Move |
| P or Space | Pause |
| W (title screen) | Toggle walls (solid vs. wrap-around) |
| Enter | Start / restart |
| Esc | Quit (desktop only) |

## Run locally

```
pip install pygame
python app.py
```

Test the web version with `pip install pygbag` then `python -m pygbag .` and open http://localhost:8000.

Every push to `main` rebuilds and redeploys the site via GitHub Actions.
