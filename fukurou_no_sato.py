#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
梟の里 (Fukurou no Sato)
卵からフクロウを育てる育成ゲーム。

あっためる・なでる・餌をあげる世話をして、
卵 → ヒナ → 若鳥 → 成鳥 と成長していく。

操作:
  卵/フクロウを長押し … あっためる
  卵/フクロウをクリック … なでる
  下のボタン / Fキー … 餌をあげる
  Esc … 終了（自動セーブ）
"""

import argparse
import json
import math
import os
import random
import sys

import pygame

from functools import lru_cache

WIDTH, HEIGHT = 960, 640
FPS = 60
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fukurou-save.json")

# --- 色 ---
SKY_TOP = (24, 28, 64)
SKY_MID = (52, 52, 104)
SKY_LOW = (120, 84, 110)
HORIZON_GLOW = (232, 150, 96)
MOON = (250, 240, 210)
HILL_FAR = (44, 48, 84)
HILL_NEAR = (34, 40, 70)
HOUSE = (30, 32, 58)
HOUSE_ROOF = (22, 24, 46)
WINDOW_LIT = (255, 196, 110)
TREE = (52, 38, 34)
TREE_DARK = (40, 28, 26)
LEAF = (30, 58, 58)
LEAF_LIGHT = (42, 76, 70)
NEST = (110, 78, 48)
NEST_DARK = (84, 58, 36)
NEST_LIGHT = (140, 102, 62)
EGG = (246, 236, 214)
EGG_SHADE = (222, 204, 172)
EGG_SPECKLE = (196, 164, 120)
OWL_BODY = (168, 128, 92)
OWL_DARK = (128, 94, 64)
OWL_BELLY = (238, 222, 192)
OWL_FACE = (244, 230, 202)
CHICK_BODY = (226, 204, 168)
CHICK_FLUFF = (240, 222, 188)
BEAK = (240, 160, 64)
EYE = (36, 28, 24)
HEART = (244, 114, 140)
SPARKLE = (255, 222, 130)
PANEL = (20, 22, 44)
TEXT = (244, 238, 226)
TEXT_DIM = (196, 192, 204)
BUTTON = (64, 58, 96)
BUTTON_HOVER = (84, 76, 122)
BUTTON_PRESS = (110, 88, 120)
BAR_BG = (44, 46, 72)
BAR_WARM = (244, 150, 84)
BAR_FOOD = (140, 204, 120)
BAR_LOVE = (244, 130, 160)
BAR_GROW = (130, 190, 244)

STAGES = ["egg", "chick", "fledgling", "adult"]
STAGE_LABEL = {"egg": "たまご", "chick": "ヒナ", "fledgling": "若鳥", "adult": "成鳥"}


@lru_cache(maxsize=2)
def _owl_atlas(stage):
    path = os.path.join(os.path.dirname(__file__), "assets", "fukurou", stage + ".png")
    try:
        sheet = pygame.image.load(path)
    except (OSError, pygame.error):
        return None
    if sheet.get_size() != (192, 144) or not (sheet.get_flags() & pygame.SRCALPHA):
        return None
    return sheet


@lru_cache(maxsize=24)
def _owl_sprite(stage, step, expression):
    if stage not in ("chick", "adult"):
        return None
    sheet = _owl_atlas(stage)
    if sheet is None:
        return None
    row = ("open", "blink", "happy").index(expression)
    cell = sheet.subsurface((step * 48, row * 48, 48, 48))
    size = 144 if stage == "chick" else 192
    return pygame.transform.scale(cell, (size, size))


def load_font(size, bold=False):
    for name in ("yugothic", "yu gothic", "meiryo", "msgothic",
                 "hiraginosans", "notosanscjkjp", "notosanscjk"):
        try:
            font = pygame.font.SysFont(name, size, bold=bold)
            if font is not None:
                return font
        except Exception:
            continue
    return pygame.font.Font(None, size)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "kind", "size")

    def __init__(self, x, y, vx, vy, life, kind, size):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = life
        self.max_life = life
        self.kind = kind
        self.size = size

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.kind == "heart":
            self.vx += math.sin(self.life * 6.0) * 14.0 * dt
        return self.life > 0


class Game:
    def __init__(self, fresh=False, stage=None):
        self.stage = "egg"
        self.warmth = 55.0
        self.fullness = 60.0
        self.affection = 10.0
        self.growth = 0.0
        self.total_care = 0
        if not fresh:
            self.load()
        if stage in STAGES:
            self.stage = stage
            self.growth = 40.0
            self.warmth = 75.0
            self.fullness = 75.0
            self.affection = 55.0

        self.time = 0.0
        self.particles = []
        self.message = "卵が巣の中で眠っている。あっためてあげよう。"
        self.message_timer = 0.0
        self.blink_timer = random.uniform(2.0, 4.0)
        self.blinking = 0.0
        self.wiggle = 0.0          # 卵が揺れる強さ
        self.bounce = 0.0          # 餌をもらったときの跳ね
        self.head_tilt = 0.0       # なでられたときの首かしげ
        self.feed_cooldown = 0.0
        self.pet_cooldown = 0.0
        self.gift_timer = 45.0
        self.save_timer = 0.0
        self.hatching = 0.0        # 孵化アニメーション残り時間
        self.stars = [(random.uniform(0, WIDTH), random.uniform(0, 340),
                       random.uniform(0.6, 1.8), random.uniform(0, 6.28))
                      for _ in range(130)]
        self.houses = self._make_houses()
        self.smoke = []            # (x, y, r, life)
        self.smoke_timer = 0.0

        # 巣と卵/フクロウの中心
        self.nest_x = WIDTH // 2
        self.nest_y = 452

        # ボタン
        bw, bh, gap = 190, 52, 18
        total = bw * 3 + gap * 2
        x0 = (WIDTH - total) // 2
        y0 = HEIGHT - bh - 22
        self.buttons = [
            {"id": "warm", "label": "あっためる", "sub": "長押し",
             "rect": pygame.Rect(x0, y0, bw, bh)},
            {"id": "pet", "label": "なでる", "sub": "クリック",
             "rect": pygame.Rect(x0 + bw + gap, y0, bw, bh)},
            {"id": "feed", "label": "餌をあげる", "sub": "Fキー",
             "rect": pygame.Rect(x0 + (bw + gap) * 2, y0, bw, bh)},
        ]
        self.pressing = None       # 押している対象: "owl" / ボタンid / None
        self.press_time = 0.0
        self.warming = False

    # ---------- セーブ ----------
    def save(self):
        data = {
            "stage": self.stage,
            "warmth": self.warmth,
            "fullness": self.fullness,
            "affection": self.affection,
            "growth": self.growth,
            "total_care": self.total_care,
        }
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def load(self):
        try:
            with open(SAVE_PATH, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if data.get("stage") in STAGES:
            self.stage = data["stage"]
        self.warmth = clamp(float(data.get("warmth", self.warmth)))
        self.fullness = clamp(float(data.get("fullness", self.fullness)))
        self.affection = clamp(float(data.get("affection", self.affection)))
        self.growth = clamp(float(data.get("growth", self.growth)))
        self.total_care = int(data.get("total_care", 0))

    # ---------- 背景の家並み ----------
    def _make_houses(self):
        rng = random.Random(20261211)
        houses = []
        x = -20
        while x < WIDTH + 40:
            w = rng.randint(56, 96)
            h = rng.randint(44, 84)
            roof = rng.randint(20, 34)
            windows = []
            for _ in range(rng.randint(1, 3)):
                windows.append((rng.uniform(0.15, 0.8), rng.uniform(0.25, 0.75),
                                rng.random() < 0.85))
            houses.append({"x": x, "w": w, "h": h, "roof": roof,
                           "windows": windows, "chimney": rng.random() < 0.5})
            x += w + rng.randint(6, 26)
        return houses

    # ---------- 世話 ----------
    def owl_center(self):
        bob = math.sin(self.time * 1.6) * 2.0
        return self.nest_x, self.nest_y - 46 + bob

    def owl_radius(self):
        return {"egg": 52, "chick": 56, "fledgling": 68, "adult": 80}[self.stage]

    def do_pet(self):
        if self.pet_cooldown > 0:
            return
        self.pet_cooldown = 0.35
        self.affection = clamp(self.affection + 2.0)
        self.total_care += 1
        self.head_tilt = 1.0
        cx, cy = self.owl_center()
        for _ in range(3):
            self.particles.append(Particle(
                cx + random.uniform(-34, 34), cy - random.uniform(10, 44),
                random.uniform(-8, 8), random.uniform(-46, -30),
                random.uniform(0.9, 1.4), "heart", random.uniform(7, 11)))
        if self.stage == "egg":
            self.wiggle = max(self.wiggle, 0.7)
            self.set_message("卵がほんのり揺れた。聞こえているのかも。")
        else:
            self.set_message("うれしそうに目を細めた。")

    def do_feed(self):
        if self.feed_cooldown > 0:
            return
        self.feed_cooldown = 1.0
        self.total_care += 1
        cx, cy = self.owl_center()
        if self.stage == "egg":
            self.fullness = clamp(self.fullness + 18)
            self.growth = clamp(self.growth + 0.8)
            self.wiggle = max(self.wiggle, 0.9)
            self.set_message("栄養をそっと届けた。卵が少し揺れた。")
        else:
            self.fullness = clamp(self.fullness + 24)
            self.bounce = 1.0
            self.set_message("ぱくぱく食べた。おなかいっぱい。")
        for _ in range(6):
            self.particles.append(Particle(
                cx + random.uniform(-40, 40), cy - random.uniform(30, 70),
                random.uniform(-6, 6), random.uniform(10, 26),
                random.uniform(0.7, 1.1), "sparkle", random.uniform(3, 6)))

    def set_message(self, text):
        self.message = text
        self.message_timer = 4.0

    def advance_stage(self):
        idx = STAGES.index(self.stage)
        if idx >= len(STAGES) - 1:
            return
        self.stage = STAGES[idx + 1]
        self.growth = 0.0
        cx, cy = self.owl_center()
        for _ in range(26):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(30, 110)
            self.particles.append(Particle(
                cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 30,
                random.uniform(0.8, 1.5), "sparkle", random.uniform(3, 7)))
        if self.stage == "chick":
            self.hatching = 1.2
            self.set_message("孵った！小さなヒナが生まれたよ。")
        elif self.stage == "fledgling":
            self.set_message("羽が生えそろって、若鳥になった。")
        elif self.stage == "adult":
            self.set_message("立派なフクロウに育った。梟の里の主だね。")

    # ---------- 更新 ----------
    def update(self, dt):
        self.time += dt
        self.feed_cooldown = max(0.0, self.feed_cooldown - dt)
        self.pet_cooldown = max(0.0, self.pet_cooldown - dt)
        self.wiggle = max(0.0, self.wiggle - dt * 1.4)
        self.bounce = max(0.0, self.bounce - dt * 2.2)
        self.head_tilt = max(0.0, self.head_tilt - dt * 1.6)
        self.hatching = max(0.0, self.hatching - dt)
        self.message_timer = max(0.0, self.message_timer - dt)

        # まばたき
        self.blink_timer -= dt
        if self.blink_timer <= 0:
            self.blinking = 0.16
            self.blink_timer = random.uniform(2.2, 4.6)
        self.blinking = max(0.0, self.blinking - dt)

        # メーターの自然変化
        self.warmth = clamp(self.warmth - 0.8 * dt)
        hunger_rate = 0.15 if self.stage == "egg" else 0.30
        self.fullness = clamp(self.fullness - hunger_rate * dt)
        self.affection = clamp(self.affection - 0.015 * dt)

        if self.warming:
            self.warmth = clamp(self.warmth + 16.0 * dt)
            self.affection = clamp(self.affection + 0.4 * dt)
            cx, cy = self.owl_center()
            if random.random() < 0.55:
                self.particles.append(Particle(
                    cx + random.uniform(-46, 46), cy + random.uniform(6, 40),
                    random.uniform(-4, 4), random.uniform(-34, -20),
                    random.uniform(0.8, 1.3), "warmth", random.uniform(5, 9)))
            if self.stage == "egg" and random.random() < 0.02:
                self.wiggle = max(self.wiggle, 0.5)

        # 成長
        if self.stage == "egg":
            if self.warmth >= 40:
                self.growth = clamp(self.growth + 0.75 * (1 + self.affection / 200) * dt)
        elif self.stage == "chick":
            if self.fullness >= 25 and self.warmth >= 30:
                self.growth = clamp(self.growth + 0.55 * dt)
        elif self.stage == "fledgling":
            if self.fullness >= 25:
                self.growth = clamp(self.growth + 0.45 * dt)
        if self.growth >= 100 and self.stage != "adult":
            self.advance_stage()

        # 成鳥のおみやげ
        if self.stage == "adult" and self.affection >= 80:
            self.gift_timer -= dt
            if self.gift_timer <= 0:
                self.gift_timer = random.uniform(40, 70)
                self.set_message("木の実を持ってきてくれた。ありがとう。")
                cx, cy = self.owl_center()
                for _ in range(8):
                    self.particles.append(Particle(
                        cx + random.uniform(-50, 50), cy - random.uniform(40, 90),
                        random.uniform(-6, 6), random.uniform(8, 22),
                        random.uniform(0.9, 1.4), "sparkle", random.uniform(3, 6)))

        # 状態メッセージ（何も起きていないとき）
        if self.message_timer <= 0:
            if self.warmth < 25:
                self.message = "冷えてきている…あっためてあげよう。"
            elif self.fullness < 25 and self.stage != "egg":
                self.message = "おなかが空いているみたい。"
            elif self.stage == "egg" and self.growth > 70:
                self.message = "殻にひびが入ってきた。もうすぐかも。"
            elif self.stage == "adult":
                self.message = "里の夜を見守っている。"
            else:
                self.message = "すやすや、気持ちよさそう。"

        # 煙突の煙
        self.smoke_timer -= dt
        if self.smoke_timer <= 0:
            self.smoke_timer = 0.5
            for h in self.houses:
                if h["chimney"] and random.random() < 0.5:
                    self.smoke.append([h["x"] + h["w"] * 0.72,
                                       474 - h["h"] - h["roof"] - 8,
                                       random.uniform(4, 7), random.uniform(2.5, 4.0)])
        new_smoke = []
        for s in self.smoke:
            s[1] -= 11 * dt
            s[0] += 4 * dt
            s[2] += 3.2 * dt
            s[3] -= dt
            if s[3] > 0:
                new_smoke.append(s)
        self.smoke = new_smoke

        self.particles = [p for p in self.particles if p.update(dt)]

        self.save_timer += dt
        if self.save_timer >= 10.0:
            self.save_timer = 0.0
            self.save()

    # ---------- 入力 ----------
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for b in self.buttons:
                if b["rect"].collidepoint(mx, my):
                    self.pressing = b["id"]
                    self.press_time = self.time
                    if b["id"] == "pet":
                        self.do_pet()
                    elif b["id"] == "feed":
                        self.do_feed()
                    elif b["id"] == "warm":
                        self.warming = True
                    return
            if self._owl_hit((mx, my)):
                self.pressing = "owl"
                self.press_time = self.time
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.pressing == "owl":
                held = self.time - self.press_time
                if held < 0.35:
                    self.do_pet()
            self.pressing = None
            self.warming = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_f:
                self.do_feed()
            elif event.key == pygame.K_SPACE:
                self.do_pet()

    def update_press(self):
        # フクロウ長押し＝あっためる
        if self.pressing == "owl" and self.time - self.press_time >= 0.35:
            self.warming = True
        elif self.pressing != "warm":
            self.warming = False

    # ---------- 描画 ----------
    def draw(self, surf, fonts):
        self.draw_sky(surf)
        self.draw_village(surf)
        self.draw_tree(surf)
        self.draw_nest_back(surf)
        self.draw_owl(surf)
        self.draw_nest_front(surf)
        self.draw_particles(surf)
        self.draw_ui(surf, fonts)

    def draw_sky(self, surf):
        for y in range(0, 480, 4):
            t = y / 480.0
            if t < 0.55:
                color = lerp_color(SKY_TOP, SKY_MID, t / 0.55)
            elif t < 0.85:
                color = lerp_color(SKY_MID, SKY_LOW, (t - 0.55) / 0.30)
            else:
                color = lerp_color(SKY_LOW, HORIZON_GLOW, (t - 0.85) / 0.15)
            pygame.draw.rect(surf, color, (0, y, WIDTH, 4))
        pygame.draw.rect(surf, HILL_NEAR, (0, 480, WIDTH, HEIGHT - 480))
        # 星
        for x, y, r, phase in self.stars:
            tw = 0.55 + 0.45 * math.sin(self.time * 1.8 + phase)
            c = lerp_color(SKY_MID, (255, 250, 230), tw)
            pygame.draw.circle(surf, c, (int(x), int(y)), max(1, int(r)))
        # 月
        mx, my, mr = 618, 92, 38
        for i in range(14, 0, -1):
            glow = pygame.Surface((mr * 2 + i * 10, mr * 2 + i * 10), pygame.SRCALPHA)
            pygame.draw.circle(glow, (250, 240, 200, 6),
                               (glow.get_width() // 2, glow.get_height() // 2),
                               mr + i * 5)
            surf.blit(glow, (mx - glow.get_width() // 2, my - glow.get_height() // 2))
        pygame.draw.circle(surf, MOON, (mx, my), mr)
        pygame.draw.circle(surf, lerp_color(MOON, SKY_MID, 0.18), (mx - 14, my - 8), 8)
        pygame.draw.circle(surf, lerp_color(MOON, SKY_MID, 0.15), (mx + 10, my + 14), 6)
        pygame.draw.circle(surf, lerp_color(MOON, SKY_MID, 0.12), (mx + 16, my - 16), 5)

    def draw_village(self, surf):
        # 遠くの丘
        pygame.draw.ellipse(surf, HILL_FAR, (-260, 392, 760, 190))
        pygame.draw.ellipse(surf, HILL_FAR, (420, 404, 820, 180))
        pygame.draw.ellipse(surf, (28, 34, 60), (-120, 472, WIDTH + 240, 120))
        base_y = 474
        for h in self.houses:
            x, w, hh, roof = h["x"], h["w"], h["h"], h["roof"]
            pygame.draw.rect(surf, HOUSE, (x, base_y - hh, w, hh))
            pygame.draw.polygon(surf, HOUSE_ROOF,
                                [(x - 6, base_y - hh), (x + w + 6, base_y - hh),
                                 (x + w // 2, base_y - hh - roof)])
            if h["chimney"]:
                pygame.draw.rect(surf, HOUSE_ROOF,
                                 (x + int(w * 0.66), base_y - hh - roof - 4, 10, roof))
            for wx, wy, lit in h["windows"]:
                color = WINDOW_LIT if lit else (52, 56, 84)
                pygame.draw.rect(surf, color,
                                 (x + int(w * wx), base_y - hh + int(hh * wy), 9, 12))
        for x, y, r, life in self.smoke:
            alpha = int(70 * min(1.0, life / 2.0))
            s = pygame.Surface((int(r * 2), int(r * 2)), pygame.SRCALPHA)
            pygame.draw.circle(s, (210, 208, 224, alpha), (int(r), int(r)), int(r))
            surf.blit(s, (x - r, y - r))

    def draw_tree(self, surf):
        # 幹（左側）
        pygame.draw.polygon(surf, TREE_DARK,
                            [(-30, HEIGHT), (66, HEIGHT), (96, 330), (70, 150),
                             (30, 60), (-30, 40)])
        pygame.draw.polygon(surf, TREE,
                            [(8, HEIGHT), (66, HEIGHT), (92, 330), (70, 160),
                             (44, 90), (18, 120)])
        # 巣を支える太い枝
        pygame.draw.polygon(surf, TREE_DARK,
                            [(60, 430), (WIDTH - 60, 486), (WIDTH - 40, 512),
                             (70, 478)])
        pygame.draw.polygon(surf, TREE,
                            [(64, 428), (WIDTH - 70, 482), (WIDTH - 60, 496),
                             (72, 462)])
        # 右へ伸びる枝
        pygame.draw.polygon(surf, TREE,
                            [(700, 470), (WIDTH + 10, 380), (WIDTH + 10, 404),
                             (720, 492)])
        # 葉の茂み（四隅）
        rng = random.Random(7)
        clusters = [(40, 40, 150), (170, 10, 110), (WIDTH - 60, 30, 140),
                    (WIDTH - 190, 6, 100), (WIDTH - 30, 330, 90)]
        for cx, cy, r in clusters:
            for _ in range(26):
                ang = rng.uniform(0, math.tau)
                dist = rng.uniform(0, r * 0.72)
                lx, ly = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist * 0.62
                lr = rng.uniform(18, 40)
                color = LEAF if rng.random() < 0.6 else LEAF_LIGHT
                pygame.draw.circle(surf, color, (int(lx), int(ly)), int(lr))
        # 提灯（枝から吊るす）
        lx, ly = 742, 470
        pygame.draw.line(surf, TREE_DARK, (lx, 452), (lx, ly - 26), 3)
        flicker = 0.9 + 0.1 * math.sin(self.time * 7.0) * math.sin(self.time * 3.1)
        glow_r = int(86 * flicker)
        glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        for i in range(14, 0, -1):
            pygame.draw.circle(glow, (255, 190, 110, 7),
                               (glow_r, glow_r), int(glow_r * i / 14))
        surf.blit(glow, (lx - glow_r, ly - glow_r))
        pygame.draw.ellipse(surf, (252, 214, 150), (lx - 21, ly - 27, 42, 54))
        pygame.draw.ellipse(surf, (240, 178, 104), (lx - 21, ly - 27, 42, 54), 2)
        for i in (-14, -7, 0, 7, 14):
            pygame.draw.line(surf, (240, 178, 104), (lx + i, ly - 25), (lx + i, ly + 25), 1)
        pygame.draw.rect(surf, TREE_DARK, (lx - 10, ly - 33, 20, 7))
        pygame.draw.rect(surf, TREE_DARK, (lx - 10, ly + 26, 20, 7))

    def draw_nest_back(self, surf):
        cx, cy = self.nest_x, self.nest_y
        pygame.draw.ellipse(surf, NEST_DARK, (cx - 118, cy - 34, 236, 74))
        rng = random.Random(11)
        for _ in range(34):
            ang = rng.uniform(math.pi * 0.95, math.pi * 2.05)
            rx, ry = 108, 32
            x1 = cx + math.cos(ang) * rx * rng.uniform(0.8, 1.0)
            y1 = cy - 6 + math.sin(ang) * ry
            x2 = x1 + rng.uniform(-30, 30)
            y2 = y1 + rng.uniform(-10, 4)
            color = rng.choice([NEST, NEST_DARK, NEST_LIGHT])
            pygame.draw.line(surf, color, (x1, y1), (x2, y2), 4)

    def draw_nest_front(self, surf):
        cx, cy = self.nest_x, self.nest_y
        pygame.draw.ellipse(surf, NEST, (cx - 122, cy - 16, 244, 66))
        pygame.draw.ellipse(surf, NEST_DARK, (cx - 122, cy - 16, 244, 66), 3)
        rng = random.Random(23)
        for _ in range(46):
            ang = rng.uniform(0.05, math.pi - 0.05)
            rx, ry = 116, 30
            x1 = cx + math.cos(ang) * rx * rng.uniform(0.75, 1.0)
            y1 = cy + 14 + math.sin(ang) * ry
            x2 = x1 + rng.uniform(-34, 34)
            y2 = y1 + rng.uniform(-6, 10)
            color = rng.choice([NEST, NEST_DARK, NEST_LIGHT])
            pygame.draw.line(surf, color, (x1, y1), (x2, y2), 4)
        # 巣の縁のハイライト
        pygame.draw.arc(surf, NEST_LIGHT, (cx - 118, cy - 20, 236, 60),
                        math.pi * 1.08, math.pi * 1.92, 3)

    def _owl_bounce_y(self):
        return -abs(math.sin(self.bounce * math.pi)) * 14 if self.bounce > 0 else 0

    def _owl_art(self, cx, cy):
        expression = "happy" if self.head_tilt > 0.4 else "blink" if self.blinking > 0 else "open"
        art = _owl_sprite(self.stage, int(self.time * 5) % 4, expression)
        if art is None:
            return None
        chick = self.stage == "chick"
        top, scale = (48, 3) if chick else (56, 4)
        tilt = math.sin(self.head_tilt * math.pi) * (7 if chick else 8)
        rect = art.get_rect(topleft=(round(cx + tilt - art.get_width() / 2),
                                    round(cy + top - 44 * scale)))
        return art, rect

    def _owl_hit(self, point):
        cx, cy = self.owl_center()
        if math.hypot(point[0] - cx, point[1] - cy) <= self.owl_radius() + 26:
            return True
        painted = self._owl_art(cx, cy + self._owl_bounce_y())
        if painted is None:
            return False
        sprite, rect = painted
        return rect.collidepoint(point) and sprite.get_at(
            (point[0] - rect.left, point[1] - rect.top)).a > 0

    def draw_owl(self, surf):
        cx, cy = self.owl_center()
        cy += self._owl_bounce_y()
        painted = self._owl_art(cx, cy)
        if painted is not None:
            width, top = (100, 48) if self.stage == "chick" else (116, 56)
            pygame.draw.ellipse(surf, (60, 42, 26), (cx - width / 2, cy + top, width, 20))
            surf.blit(*painted)
        elif self.stage == "egg":
            self.draw_egg(surf, cx, cy)
        elif self.stage == "chick":
            self.draw_chick(surf, cx, cy)
        elif self.stage == "fledgling":
            self.draw_owl_body(surf, cx, cy, scale=0.82, tufts=0.5)
        else:
            self.draw_owl_body(surf, cx, cy, scale=1.0, tufts=1.0)
        if self.warming:
            r = self.owl_radius() + 34 + math.sin(self.time * 5) * 4
            glow = pygame.Surface((int(r * 2), int(r * 2)), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 170, 100, 42), (int(r), int(r)), int(r))
            pygame.draw.circle(glow, (255, 190, 120, 30), (int(r), int(r)), int(r * 0.7))
            surf.blit(glow, (cx - r, cy - r))

    def draw_egg(self, surf, cx, cy):
        wig = math.sin(self.time * 22) * 4.5 * self.wiggle
        shiver = math.sin(self.time * 30) * 1.6 if self.warmth < 25 else 0
        x = cx + wig + shiver
        w, h = 108, 126
        # 影
        pygame.draw.ellipse(surf, (60, 42, 26), (x - 52, cy + 46, 104, 22))
        # 本体（少し上が細い卵形）
        egg = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
        for i in range(h):
            t = i / h
            # 上が少し細く丸い卵形（中心0.55の楕円＋上下で幅を変える）
            a = 0.55 if t < 0.55 else 0.45
            base = math.sqrt(max(0.0, 1.0 - ((t - 0.55) / a) ** 2))
            blend = min(1.0, max(0.0, (t - 0.25) / 0.5))
            blend = blend * blend * (3 - 2 * blend)
            width_t = base * (0.86 + 0.14 * blend)
            row_w = max(2, int(w * width_t))
            color = lerp_color(EGG, EGG_SHADE, t * 0.85)
            pygame.draw.line(egg, color,
                             ((w + 8 - row_w) // 2, i + 4),
                             ((w + 8 + row_w) // 2, i + 4))
        # 斑点
        rng = random.Random(5)
        for _ in range(16):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.15, 0.82)
            sx = (w + 8) / 2 + math.cos(ang) * dist * w * 0.42
            sy = (h + 8) / 2 + math.sin(ang) * dist * h * 0.44
            pygame.draw.circle(egg, EGG_SPECKLE, (int(sx), int(sy)),
                               rng.randint(2, 4))
        # ハイライト
        hl = pygame.Surface((44, 64), pygame.SRCALPHA)
        pygame.draw.ellipse(hl, (255, 255, 250, 90), (0, 0, 44, 64))
        egg.blit(hl, (18, 14))
        surf.blit(egg, (x - (w + 8) / 2, cy - h / 2 - 6))
        # ひび（成長70%以上）
        if self.growth > 70:
            crack = [(x - 26, cy - 30), (x - 12, cy - 18), (x - 22, cy - 4),
                     (x - 6, cy + 6), (x - 14, cy + 20)]
            pygame.draw.lines(surf, (150, 120, 88), False, crack, 2)
            crack2 = [(x + 18, cy - 38), (x + 28, cy - 24), (x + 16, cy - 12),
                      (x + 26, cy + 2)]
            pygame.draw.lines(surf, (150, 120, 88), False, crack2, 2)

    def _eyes(self, surf, cx, cy, gap, r, happy=False):
        for side in (-1, 1):
            ex = cx + side * gap
            if happy or self.blinking > 0:
                pygame.draw.arc(surf, EYE, (ex - r, cy - r * 0.7, r * 2, r * 1.4),
                                math.pi * 1.1, math.pi * 1.9, 3)
            else:
                pygame.draw.circle(surf, (255, 252, 244), (ex, cy), r + 3)
                pygame.draw.circle(surf, EYE, (ex, cy), r)
                pygame.draw.circle(surf, (255, 255, 255),
                                   (ex - r * 0.35, cy - r * 0.35), max(2, r // 3))

    def draw_chick(self, surf, cx, cy):
        tilt = math.sin(self.head_tilt * math.pi) * 7
        x = cx + tilt
        # 影
        pygame.draw.ellipse(surf, (60, 42, 26), (cx - 50, cy + 48, 100, 20))
        # ふわふわの体（重ねた円）
        rng = random.Random(3)
        for _ in range(30):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(18, 44)
            fx = x + math.cos(ang) * dist
            fy = cy + 4 + math.sin(ang) * dist * 0.88
            pygame.draw.circle(surf, CHICK_FLUFF, (int(fx), int(fy)),
                               rng.randint(13, 22))
        pygame.draw.ellipse(surf, CHICK_BODY, (x - 50, cy - 48, 100, 104))
        # おなか
        pygame.draw.ellipse(surf, OWL_BELLY, (x - 30, cy - 2, 60, 54))
        # 小さな羽
        flap = math.sin(self.time * 3.2) * 3 + (10 if self.bounce > 0 else 0)
        pygame.draw.ellipse(surf, OWL_DARK, (x - 62, cy - 14 - flap, 26, 48))
        pygame.draw.ellipse(surf, OWL_DARK, (x + 36, cy - 14 - flap, 26, 48))
        # 顔
        pygame.draw.ellipse(surf, OWL_FACE, (x - 36, cy - 46, 72, 58))
        self._eyes(surf, x, cy - 24, 17, 8, happy=self.head_tilt > 0.4)
        # くちばし
        pygame.draw.polygon(surf, BEAK,
                            [(x - 7, cy - 12), (x + 7, cy - 12), (x, cy - 1)])
        # ほっぺ
        for side in (-1, 1):
            cheek = pygame.Surface((26, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(cheek, (244, 150, 150, 110), (0, 0, 26, 16))
            surf.blit(cheek, (x + side * 30 - 13, cy - 14))
        # 頭の毛
        for dx, lean in ((-8, -6), (0, 0), (8, 6)):
            pygame.draw.line(surf, CHICK_BODY, (x + dx, cy - 48),
                             (x + dx + lean, cy - 64), 4)

    def draw_owl_body(self, surf, cx, cy, scale=1.0, tufts=1.0):
        tilt = math.sin(self.head_tilt * math.pi) * 8
        x = cx + tilt
        s = scale
        # 影
        pygame.draw.ellipse(surf, (60, 42, 26),
                            (cx - 58 * s, cy + 56 * s, 116 * s, 22 * s))
        # 尾羽
        pygame.draw.polygon(surf, OWL_DARK,
                            [(x - 30 * s, cy + 40 * s), (x + 30 * s, cy + 40 * s),
                             (x + 20 * s, cy + 78 * s), (x - 20 * s, cy + 78 * s)])
        # 体
        pygame.draw.ellipse(surf, OWL_BODY, (x - 58 * s, cy - 62 * s, 116 * s, 128 * s))
        # 羽（左右）
        flap = math.sin(self.time * 2.4) * 3 * s
        pygame.draw.ellipse(surf, OWL_DARK, (x - 76 * s, cy - 34 * s - flap, 34 * s, 88 * s))
        pygame.draw.ellipse(surf, OWL_DARK, (x + 42 * s, cy - 34 * s - flap, 34 * s, 88 * s))
        for i in range(3):
            yy = cy + (2 + i * 20) * s
            pygame.draw.arc(surf, OWL_BODY, (x - 72 * s, yy, 26 * s, 20 * s),
                            math.pi * 0.15, math.pi * 0.95, 2)
            pygame.draw.arc(surf, OWL_BODY, (x + 46 * s, yy, 26 * s, 20 * s),
                            math.pi * 0.05, math.pi * 0.85, 2)
        # おなか＋模様
        pygame.draw.ellipse(surf, OWL_BELLY, (x - 36 * s, cy - 16 * s, 72 * s, 80 * s))
        for row in range(3):
            for col in range(3):
                px = x + (col - 1) * 20 * s
                py = cy + (6 + row * 20) * s
                pygame.draw.arc(surf, OWL_DARK, (px - 8 * s, py - 6 * s, 16 * s, 12 * s),
                                math.pi * 0.1, math.pi * 0.9, 2)
        # 耳羽
        if tufts > 0:
            th = 30 * s * tufts
            pygame.draw.polygon(surf, OWL_DARK,
                                [(x - 44 * s, cy - 52 * s), (x - 24 * s, cy - 58 * s),
                                 (x - 46 * s, cy - 52 * s - th)])
            pygame.draw.polygon(surf, OWL_DARK,
                                [(x + 44 * s, cy - 52 * s), (x + 24 * s, cy - 58 * s),
                                 (x + 46 * s, cy - 52 * s - th)])
        # 顔盤（ハート型っぽく2つの円）
        pygame.draw.circle(surf, OWL_FACE, (int(x - 22 * s), int(cy - 38 * s)), int(27 * s))
        pygame.draw.circle(surf, OWL_FACE, (int(x + 22 * s), int(cy - 38 * s)), int(27 * s))
        pygame.draw.polygon(surf, OWL_FACE,
                            [(x - 34 * s, cy - 30 * s), (x + 34 * s, cy - 30 * s),
                             (x, cy + 2 * s)])
        self._eyes(surf, x, cy - 40 * s, 22 * s, max(5, int(10 * s)),
                   happy=self.head_tilt > 0.4)
        # 眉
        pygame.draw.line(surf, OWL_DARK, (x - 40 * s, cy - 55 * s),
                         (x - 8 * s, cy - 51 * s), max(2, int(4 * s)))
        pygame.draw.line(surf, OWL_DARK, (x + 40 * s, cy - 55 * s),
                         (x + 8 * s, cy - 51 * s), max(2, int(4 * s)))
        # くちばし
        pygame.draw.polygon(surf, BEAK,
                            [(x - 8 * s, cy - 26 * s), (x + 8 * s, cy - 26 * s),
                             (x, cy - 12 * s)])
        # ほっぺ
        for side in (-1, 1):
            cheek = pygame.Surface((30, 18), pygame.SRCALPHA)
            pygame.draw.ellipse(cheek, (244, 150, 150, 90), (0, 0, 30, 18))
            surf.blit(cheek, (x + side * 40 * s - 15, cy - 28 * s))

    def draw_particles(self, surf):
        for p in self.particles:
            t = p.life / p.max_life
            if p.kind == "heart":
                self._draw_heart(surf, p.x, p.y, p.size, int(255 * t))
            elif p.kind == "sparkle":
                r = p.size * (0.5 + t)
                color = lerp_color(SKY_MID, SPARKLE, t)
                pygame.draw.line(surf, color, (p.x - r, p.y), (p.x + r, p.y), 2)
                pygame.draw.line(surf, color, (p.x, p.y - r), (p.x, p.y + r), 2)
            elif p.kind == "warmth":
                s = pygame.Surface((int(p.size * 2), int(p.size * 2)), pygame.SRCALPHA)
                pygame.draw.circle(s, (255, 190, 120, int(90 * t)),
                                   (int(p.size), int(p.size)), int(p.size))
                surf.blit(s, (p.x - p.size, p.y - p.size))

    def _draw_heart(self, surf, x, y, size, alpha):
        s = pygame.Surface((int(size * 2.4), int(size * 2.2)), pygame.SRCALPHA)
        c = (*HEART, alpha)
        pygame.draw.circle(s, c, (int(size * 0.65), int(size * 0.7)), int(size * 0.62))
        pygame.draw.circle(s, c, (int(size * 1.75), int(size * 0.7)), int(size * 0.62))
        pygame.draw.polygon(s, c, [(int(size * 0.12), int(size * 0.95)),
                                   (int(size * 2.28), int(size * 0.95)),
                                   (int(size * 1.2), int(size * 2.1))])
        surf.blit(s, (x - size * 1.2, y - size * 1.1))

    def draw_ui(self, surf, fonts):
        title_font, label_font, small_font, msg_font = fonts
        # タイトル
        title = title_font.render("梟の里", True, TEXT)
        shadow = title_font.render("梟の里", True, (16, 18, 40))
        surf.blit(shadow, (27, 19))
        surf.blit(title, (25, 17))
        stage_text = label_font.render(f"いまは {STAGE_LABEL[self.stage]}", True, TEXT_DIM)
        surf.blit(stage_text, (27, 62))

        # メーターパネル
        panel = pygame.Surface((252, 148), pygame.SRCALPHA)
        pygame.draw.rect(panel, (*PANEL, 168), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (120, 118, 160, 120), panel.get_rect(), 1, border_radius=14)
        surf.blit(panel, (WIDTH - 272, 18))
        meters = [
            ("温かさ", self.warmth, BAR_WARM),
            ("おなか", self.fullness, BAR_FOOD),
            ("なつき度", self.affection, BAR_LOVE),
            ("成長", self.growth if self.stage != "adult" else 100, BAR_GROW),
        ]
        for i, (label, value, color) in enumerate(meters):
            y = 36 + i * 33
            text = label_font.render(label, True, TEXT)
            surf.blit(text, (WIDTH - 252, y - 4))
            bar_x, bar_w = WIDTH - 168, 128
            pygame.draw.rect(surf, BAR_BG, (bar_x, y, bar_w, 13), border_radius=6)
            fill = int(bar_w * clamp(value) / 100)
            if fill > 4:
                pygame.draw.rect(surf, color, (bar_x, y, fill, 13), border_radius=6)

        # メッセージ
        msg = msg_font.render(self.message, True, TEXT)
        msg_bg = pygame.Surface((msg.get_width() + 28, 38), pygame.SRCALPHA)
        pygame.draw.rect(msg_bg, (*PANEL, 150), msg_bg.get_rect(), border_radius=19)
        surf.blit(msg_bg, ((WIDTH - msg_bg.get_width()) // 2, HEIGHT - 128))
        surf.blit(msg, ((WIDTH - msg.get_width()) // 2, HEIGHT - 121))

        # ボタン
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            rect = b["rect"]
            pressed = (self.pressing == b["id"]) or (b["id"] == "warm" and self.warming)
            if pressed:
                color = BUTTON_PRESS
            elif rect.collidepoint(mouse):
                color = BUTTON_HOVER
            else:
                color = BUTTON
            pygame.draw.rect(surf, color, rect, border_radius=14)
            pygame.draw.rect(surf, (150, 144, 190), rect, 2, border_radius=14)
            label = label_font.render(b["label"], True, TEXT)
            sub = small_font.render(b["sub"], True, TEXT_DIM)
            surf.blit(label, (rect.centerx - label.get_width() // 2, rect.y + 7))
            surf.blit(sub, (rect.centerx - sub.get_width() // 2, rect.y + 31))


def main():
    parser = argparse.ArgumentParser(description="梟の里")
    parser.add_argument("--smoke-frames", type=int, default=0,
                        help="指定フレーム数だけ動かして終了（動作確認用）")
    parser.add_argument("--screenshot", default="",
                        help="終了前にスクリーンショットを保存するパス")
    parser.add_argument("--stage", default="",
                        help="開始段階を指定（egg/chick/fledgling/adult、確認用）")
    parser.add_argument("--fresh", action="store_true",
                        help="セーブを読み込まず最初から")
    args = parser.parse_args()

    pygame.init()
    pygame.display.set_caption("梟の里")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    fonts = (load_font(34, bold=True), load_font(19), load_font(14), load_font(19))

    game = Game(fresh=args.fresh or bool(args.stage), stage=args.stage or None)
    smoke = args.smoke_frames > 0
    frame = 0
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        if smoke:
            dt = 1.0 / FPS
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            else:
                game.handle_event(event)
        game.update_press()
        game.update(dt)
        game.draw(screen, fonts)
        pygame.display.flip()
        frame += 1
        if smoke and frame >= args.smoke_frames:
            running = False

    if args.screenshot:
        pygame.image.save(screen, args.screenshot)
    if not smoke:
        game.save()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
