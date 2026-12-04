"""
Nokia-style Snake  -  Python + pygame
Install:  pip install pygame
Run:      python app.py

Controls
  Arrow keys / WASD : move
  P or Space        : pause
  W key on title    : toggle walls (wrap-around vs. solid walls)
  Enter             : start / restart
  Esc               : quit
"""

import asyncio
import json
import os
import random
import sys

import pygame

WEB = sys.platform == "emscripten"   # True when running in the browser via pygbag

# ---------- Config ----------
CELL = 16                    # pixel size of one block
COLS, ROWS = 24, 16          # play-field size in cells
HUD_H = 28                   # top bar height
BORDER = 4                   # border thickness
W = COLS * CELL + BORDER * 2
H = ROWS * CELL + BORDER * 2 + HUD_H

BG = (155, 186, 90)          # classic Nokia LCD green
FG = (43, 51, 25)            # dark "pixel" colour
SHADE = (139, 168, 80)       # faint grid shade

START_SPEED = 8              # moves per second
MAX_SPEED = 20
SPEED_STEP = 0.4             # speed gain per food eaten
BONUS_EVERY = 5              # bonus bug appears after every N foods
BONUS_LIFE = 40              # bonus lasts this many moves

HS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snake_highscore.json")

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
KEYMAP = {
    pygame.K_UP: UP, pygame.K_w: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}


def load_highscore():
    try:
        if WEB:   # browser: keep the high score in localStorage
            import platform
            return int(platform.window.localStorage.getItem("snake_high") or 0)
        with open(HS_FILE) as f:
            return int(json.load(f).get("high", 0))
    except Exception:
        return 0


def save_highscore(score):
    try:
        if WEB:
            import platform
            platform.window.localStorage.setItem("snake_high", str(score))
            return
        with open(HS_FILE, "w") as f:
            json.dump({"high": score}, f)
    except Exception:
        pass


def cell_rect(x, y, inset=1):
    return pygame.Rect(BORDER + x * CELL + inset,
                       HUD_H + BORDER + y * CELL + inset,
                       CELL - inset * 2, CELL - inset * 2)


class Game:
    def __init__(self, walls=True):
        self.walls = walls
        self.reset()

    def reset(self):
        cx, cy = COLS // 2, ROWS // 2
        self.snake = [(cx - i, cy) for i in range(4)]   # head first
        self.dir = RIGHT
        self.queue = []          # buffered turns so quick taps aren't lost
        self.score = 0
        self.eaten = 0
        self.speed = START_SPEED
        self.food = self.free_cell()
        self.bonus = None
        self.bonus_ttl = 0
        self.dead = False
        self.paused = False

    def free_cell(self):
        occupied = set(self.snake)
        if getattr(self, "food", None):
            occupied.add(self.food)
        if getattr(self, "bonus", None):
            occupied.add(self.bonus)
        free = [(x, y) for x in range(COLS) for y in range(ROWS) if (x, y) not in occupied]
        return random.choice(free) if free else None

    def turn(self, d):
        last = self.queue[-1] if self.queue else self.dir
        if (d[0] + last[0], d[1] + last[1]) != (0, 0) and d != last and len(self.queue) < 3:
            self.queue.append(d)

    def step(self):
        if self.dead or self.paused:
            return
        if self.queue:
            self.dir = self.queue.pop(0)

        hx, hy = self.snake[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]

        if self.walls:
            if not (0 <= nx < COLS and 0 <= ny < ROWS):
                self.dead = True
                return
        else:
            nx %= COLS
            ny %= ROWS

        grow = (nx, ny) == self.food
        body = self.snake if grow else self.snake[:-1]   # tail moves away unless growing
        if (nx, ny) in body:
            self.dead = True
            return

        self.snake.insert(0, (nx, ny))

        if grow:
            self.score += 1 * (2 if self.walls else 1) * max(1, int(self.speed) // 4)
            self.eaten += 1
            self.speed = min(MAX_SPEED, self.speed + SPEED_STEP)
            self.food = self.free_cell()
            if self.eaten % BONUS_EVERY == 0 and self.bonus is None:
                self.bonus = self.free_cell()
                self.bonus_ttl = BONUS_LIFE
        else:
            self.snake.pop()

        if self.bonus:
            if (nx, ny) == self.bonus:
                self.score += 5 + self.bonus_ttl   # faster grab = more points
                self.bonus = None
            else:
                self.bonus_ttl -= 1
                if self.bonus_ttl <= 0:
                    self.bonus = None

        if self.food is None:      # filled the whole board
            self.dead = True


def draw_text(surf, font, text, pos, center=False):
    img = font.render(text, False, FG)
    r = img.get_rect()
    if center:
        r.center = pos
    else:
        r.topleft = pos
    surf.blit(img, r)


def draw_bonus(surf, x, y, tick):
    # little blinking "bug" shape
    if tick % 2 == 0:
        r = cell_rect(x, y, inset=2)
        pygame.draw.rect(surf, FG, r)
        pygame.draw.rect(surf, BG, r.inflate(-6, -6))


def draw(surf, game, fonts, state, high, tick):
    big, small = fonts
    surf.fill(BG)

    # HUD
    draw_text(surf, small, f"{game.score:04d}", (BORDER + 2, 6))
    draw_text(surf, small, f"HI {high:04d}", (W - 110, 6))
    if game.bonus:
        draw_text(surf, small, f"{game.bonus_ttl:02d}", (W // 2 - 10, 6))
    pygame.draw.line(surf, FG, (0, HUD_H - 2), (W, HUD_H - 2), 2)

    # border (solid if walls on, dashed if wrap-around)
    field = pygame.Rect(0, HUD_H, W, H - HUD_H)
    if game.walls:
        pygame.draw.rect(surf, FG, field, BORDER)
    else:
        for i in range(0, W, 12):
            pygame.draw.rect(surf, FG, (i, HUD_H, 6, BORDER))
            pygame.draw.rect(surf, FG, (i, H - BORDER, 6, BORDER))
        for j in range(HUD_H, H, 12):
            pygame.draw.rect(surf, FG, (0, j, BORDER, 6))
            pygame.draw.rect(surf, FG, (W - BORDER, j, BORDER, 6))

    # faint LCD grid
    for x in range(COLS):
        for y in range(ROWS):
            pygame.draw.rect(surf, SHADE, cell_rect(x, y, inset=3))

    if state == "title":
        draw_text(surf, big, "SNAKE", (W // 2, H // 2 - 30), center=True)
        draw_text(surf, small, "ENTER to start", (W // 2, H // 2 + 10), center=True)
        draw_text(surf, small, f"W: walls {'ON' if game.walls else 'OFF'}", (W // 2, H // 2 + 34), center=True)
        return

    # food (diamond like the original)
    if game.food:
        fx, fy = game.food
        r = cell_rect(fx, fy, inset=3)
        pygame.draw.polygon(surf, FG, [r.midtop, r.midright, r.midbottom, r.midleft])

    if game.bonus:
        draw_bonus(surf, *game.bonus, tick)

    # snake
    for i, (x, y) in enumerate(game.snake):
        pygame.draw.rect(surf, FG, cell_rect(x, y, inset=1))
        if i == 0:   # eye
            ex = cell_rect(x, y).centerx + game.dir[0] * 3 - game.dir[1] * 3
            ey = cell_rect(x, y).centery + game.dir[1] * 3 + game.dir[0] * -3
            pygame.draw.rect(surf, BG, (ex - 1, ey - 1, 3, 3))

    if game.paused:
        draw_text(surf, big, "PAUSED", (W // 2, H // 2), center=True)
    if state == "over":
        box = pygame.Rect(0, 0, 220, 90)
        box.center = (W // 2, H // 2 + HUD_H // 2)
        pygame.draw.rect(surf, BG, box)
        pygame.draw.rect(surf, FG, box, 2)
        draw_text(surf, big, "GAME OVER", (box.centerx, box.top + 22), center=True)
        draw_text(surf, small, f"Score {game.score}", (box.centerx, box.top + 50), center=True)
        draw_text(surf, small, "ENTER: again", (box.centerx, box.top + 72), center=True)


async def main():
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((W * 2, H * 2))   # rendered at 2x for chunky pixels
    canvas = pygame.Surface((W, H))
    clock = pygame.time.Clock()
    fonts = (pygame.font.SysFont("couriernew,monospace", 22, bold=True),
             pygame.font.SysFont("couriernew,monospace", 14, bold=True))

    high = load_highscore()
    game = Game(walls=True)
    state = "title"
    acc = 0.0
    tick = 0

    while True:
        dt = clock.tick(60) / 1000.0

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_ESCAPE and not WEB:   # no "quit" in a browser tab
                pygame.quit(); sys.exit()

            if state == "title":
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    game.reset(); state = "play"
                elif e.key == pygame.K_w:
                    game.walls = not game.walls
            elif state == "play":
                if e.key in KEYMAP:
                    game.turn(KEYMAP[e.key])
                elif e.key in (pygame.K_p, pygame.K_SPACE):
                    game.paused = not game.paused
            elif state == "over":
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    state = "title"

        if state == "play":
            acc += dt
            interval = 1.0 / game.speed
            while acc >= interval:
                acc -= interval
                game.step()
                tick += 1
                if game.dead:
                    state = "over"
                    if game.score > high:
                        high = game.score
                        save_highscore(high)
                    break

        draw(canvas, game, fonts, state, high, tick)
        pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()
        await asyncio.sleep(0)   # hand control back to the browser each frame


if __name__ == "__main__":
    asyncio.run(main())