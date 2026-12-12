#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
梟の里 (Fukurou no Sato)
卵からフクロウを育てる、実時間の育成ゲーム。

あっためる・なでる・餌をあげる世話をして、
卵 → ヒナ → 若鳥 → 成鳥 と成長していく。
成長は実時間で進み、ゲームを閉じている間も進む
（孵化まで数日ほど）。世話をするとコインがもらえ、
コインで孵化機や自動餌やり機などの設備を買える。
里の人からのお願いをかなえたり、成鳥がおみやげを
持ってきたりすると、ボーナスコインがもらえる。

操作:
  卵/フクロウを長押し … あっためる
  卵/フクロウをクリック … なでる
  下のボタン / Fキー … 餌をあげる
  お店ボタン / Sキー … 設備のお店
  Esc … 終了（自動セーブ）
"""

import argparse
import datetime
import json
import math
import os
import random
import sys
import time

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

# --- 実時間の進行（1秒あたり） ---
DAY = 86400.0
# 成長 0→100 にかかる日数（条件を満たしているとき）
GROW_DAYS = {"egg": 4.0, "chick": 3.0, "fledgling": 4.0}
WARMTH_DECAY = 100.0 / (12 * 3600)     # 温かさが0になるまで約12時間
FULLNESS_DECAY = {"egg": 100.0 / (24 * 3600),
                  "chick": 100.0 / (10 * 3600),
                  "fledgling": 100.0 / (10 * 3600),
                  "adult": 100.0 / (14 * 3600)}
AFFECTION_DECAY = 100.0 / (7 * DAY)
OFFLINE_CAP = 14 * DAY                 # 留守中進行の上限

# --- お店の設備 ---
SHOP_ITEMS = [
    {"id": "blanket", "name": "ふかふか毛布", "price": 50,
     "desc": "温かさが冷めにくくなる"},
    {"id": "bell", "name": "おもちゃの鈴", "price": 60,
     "desc": "なでると、なつき度とコインが増える"},
    {"id": "incubator", "name": "孵化機", "price": 80,
     "desc": "自動であっためる。孵化が速くなる"},
    {"id": "feeder", "name": "自動餌やり機", "price": 120,
     "desc": "自動で餌をあげてくれる"},
]

# --- 里のお願い（1日1件） ---
REQUEST_TYPES = [
    {"type": "pet", "label": "なでてあげて", "targets": [8, 12, 16]},
    {"type": "warm", "label": "あっためてあげて", "targets": [30, 45, 60]},
    {"type": "feed", "label": "餌をあげて", "targets": [3, 4, 5]},
]
REQUEST_GIVERS = ["里のばあちゃん", "郵便屋さん", "木こりのおじさん",
                  "パン屋のおねえさん", "物知りのカラス"]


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
        self.coins = 30
        self.equipment = []            # 購入済み設備id
        self.start_time = time.time()  # 卵を預かった時刻
        self.last_time = time.time()
        self.request = None            # 里のお願い
        self.away_message = ""
        self.gift_timer = 3 * 3600.0   # 成鳥のおみやげ間隔（実時間）
        self.particles = []
        self.nest_x = WIDTH // 2
        self.nest_y = 452
        self.time = 0.0
        if not fresh:
            self.load()
        if stage in STAGES:
            self.stage = stage
            self.growth = 40.0
            self.warmth = 75.0
            self.fullness = 75.0
            self.affection = 55.0
        self.ensure_request()

        self.message = self.away_message or "卵が巣の中で眠っている。あっためてあげよう。"
        self.message_timer = 8.0 if self.away_message else 0.0
        self.blink_timer = random.uniform(2.0, 4.0)
        self.blinking = 0.0
        self.wiggle = 0.0          # 卵が揺れる強さ
        self.bounce = 0.0          # 餌をもらったときの跳ね
        self.head_tilt = 0.0       # なでられたときの首かしげ
        self.feed_cooldown = 0.0
        self.pet_cooldown = 0.0
        self.coin_cooldown = 0.0       # 世話コインの間隔
        self.warm_coin_timer = 0.0     # あっため続けコイン用
        self.save_timer = 0.0
        self.shop_open = False
        self.shop_rects = []           # お店の項目クリック範囲
        self.hatching = 0.0        # 孵化アニメーション残り時間
        self.stars = [(random.uniform(0, WIDTH), random.uniform(0, 340),
                       random.uniform(0.6, 1.8), random.uniform(0, 6.28))
                      for _ in range(130)]
        self.houses = self._make_houses()
        self.smoke = []            # (x, y, r, life)
        self.smoke_timer = 0.0

        # ボタン
        bw, bh, gap = 178, 52, 16
        shop_w = 132
        total = bw * 3 + gap * 3 + shop_w
        x0 = (WIDTH - total) // 2
        y0 = HEIGHT - bh - 22
        self.buttons = [
            {"id": "warm", "label": "あっためる", "sub": "長押し",
             "rect": pygame.Rect(x0, y0, bw, bh)},
            {"id": "pet", "label": "なでる", "sub": "クリック",
             "rect": pygame.Rect(x0 + bw + gap, y0, bw, bh)},
            {"id": "feed", "label": "餌をあげる", "sub": "Fキー",
             "rect": pygame.Rect(x0 + (bw + gap) * 2, y0, bw, bh)},
            {"id": "shop", "label": "お店", "sub": "Sキー",
             "rect": pygame.Rect(x0 + (bw + gap) * 3, y0, shop_w, bh)},
        ]
        self.pressing = None       # 押している対象: "owl" / ボタンid / None
        self.press_time = 0.0
        self.warming = False

    # ---------- セーブ ----------
    def save(self):
        data = {
            "version": 2,
            "stage": self.stage,
            "warmth": self.warmth,
            "fullness": self.fullness,
            "affection": self.affection,
            "growth": self.growth,
            "total_care": self.total_care,
            "coins": self.coins,
            "equipment": self.equipment,
            "start_time": self.start_time,
            "last_time": time.time(),
            "request": self.request,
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
        self.coins = int(data.get("coins", self.coins))
        self.equipment = [e for e in data.get("equipment", [])
                          if any(i["id"] == e for i in SHOP_ITEMS)]
        self.start_time = float(data.get("start_time", self.start_time))
        self.last_time = float(data.get("last_time", time.time()))
        req = data.get("request")
        if isinstance(req, dict) and req.get("type"):
            self.request = req
        self.apply_offline()

    def has(self, item_id):
        return item_id in self.equipment

    def day_count(self):
        return int((time.time() - self.start_time) // DAY) + 1

    # ---------- 実時間の進行 ----------
    def growth_rate(self):
        """条件を満たしているときの成長速度（/秒）。満たさなければ0。"""
        if self.stage == "adult":
            return 0.0
        if self.stage == "egg":
            if self.warmth < 40 and not self.has("incubator"):
                return 0.0
            rate = 100.0 / (GROW_DAYS["egg"] * DAY)
            if self.has("incubator"):
                rate *= 1.8
            return rate * (1 + self.affection / 300)
        if self.stage == "chick":
            if self.fullness < 25 or (self.warmth < 30
                                      and not self.has("incubator")):
                return 0.0
            return 100.0 / (GROW_DAYS["chick"] * DAY)
        # fledgling
        if self.fullness < 25:
            return 0.0
        return 100.0 / (GROW_DAYS["fledgling"] * DAY)

    def advance_time(self, seconds):
        """実時間の経過を反映する。戻り値は起きた出来事の文リスト。"""
        events = []
        remaining = min(seconds, OFFLINE_CAP)
        # 段階をまたぐ可能性があるので小刻みに進める
        while remaining > 0:
            step = min(remaining, 3600.0)
            remaining -= step
            # メーター
            if self.has("incubator"):
                self.warmth = clamp(self.warmth + (80 - self.warmth)
                                    * min(1.0, step / 600))
            else:
                decay = WARMTH_DECAY * (0.5 if self.has("blanket") else 1.0)
                self.warmth = clamp(self.warmth - decay * step)
            if self.has("feeder") and self.stage != "egg":
                self.fullness = clamp(self.fullness + (80 - self.fullness)
                                      * min(1.0, step / 600))
            else:
                self.fullness = clamp(
                    self.fullness - FULLNESS_DECAY[self.stage] * step)
            self.affection = clamp(self.affection - AFFECTION_DECAY * step)
            # 成長
            rate = self.growth_rate()
            if rate > 0:
                self.growth += rate * step
                while self.growth >= 100 and self.stage != "adult":
                    overflow = self.growth - 100
                    self.advance_stage(quiet=True)
                    self.growth = overflow
                    events.append(
                        {"chick": "留守の間に孵っていた！ヒナが生まれたよ。",
                         "fledgling": "留守の間に羽が生えそろって若鳥になった。",
                         "adult": "留守の間に立派な成鳥になった。"}[self.stage])
            # 成鳥のおみやげ
            if self.stage == "adult" and self.affection >= 60:
                self.gift_timer -= step
                while self.gift_timer <= 0:
                    self.gift_timer += random.uniform(2.5, 4.5) * 3600
                    coins = random.randint(20, 50)
                    self.coins += coins
                    events.append(f"おみやげを持ってきてくれた。{coins}コイン！")
        return events

    def apply_offline(self):
        elapsed = time.time() - self.last_time
        if elapsed < 60:
            return
        events = self.advance_time(elapsed)
        if events:
            self.away_message = events[-1]
        elif elapsed >= 3600:
            hours = int(elapsed // 3600)
            self.away_message = f"{hours}時間ぶり。里の夜は静かだったよ。"

    # ---------- 里のお願い ----------
    def ensure_request(self):
        today = datetime.date.today().isoformat()
        if self.request and self.request.get("date") == today:
            return
        rng = random.Random(today)
        spec = rng.choice(REQUEST_TYPES)
        target = rng.choice(spec["targets"])
        self.request = {
            "date": today,
            "type": spec["type"],
            "label": spec["label"],
            "target": target,
            "progress": 0,
            "reward": 15 + target,
            "giver": rng.choice(REQUEST_GIVERS),
            "done": False,
        }

    def request_progress(self, kind, amount=1):
        req = self.request
        if not req or req["done"] or req["type"] != kind:
            return
        req["progress"] = min(req["target"], req["progress"] + amount)
        if req["progress"] >= req["target"]:
            req["done"] = True
            self.coins += req["reward"]
            self.set_message(
                f"{req['giver']}のお願いをかなえた！{req['reward']}コインもらった。")
            cx, cy = self.owl_center()
            for _ in range(14):
                self.particles.append(Particle(
                    cx + random.uniform(-60, 60), cy - random.uniform(40, 100),
                    random.uniform(-8, 8), random.uniform(6, 20),
                    random.uniform(0.9, 1.4), "sparkle", random.uniform(3, 6)))

    def earn_coin(self, amount):
        if self.coin_cooldown > 0:
            return
        self.coin_cooldown = 15.0
        self.coins += amount
        cx, cy = self.owl_center()
        self.particles.append(Particle(
            cx + random.uniform(-30, 30), cy - 60,
            random.uniform(-4, 4), -38, 1.1, "sparkle", 6))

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
        self.affection = clamp(self.affection + (4.0 if self.has("bell") else 2.0))
        self.total_care += 1
        self.head_tilt = 1.0
        self.earn_coin(2 if self.has("bell") else 1)
        self.request_progress("pet")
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
        self.feed_cooldown = 3.0
        self.total_care += 1
        self.earn_coin(2)
        self.request_progress("feed")
        cx, cy = self.owl_center()
        if self.stage == "egg":
            self.fullness = clamp(self.fullness + 18)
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

    def advance_stage(self, quiet=False):
        idx = STAGES.index(self.stage)
        if idx >= len(STAGES) - 1:
            return
        self.stage = STAGES[idx + 1]
        self.growth = 0.0
        if quiet:
            return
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
        self.coin_cooldown = max(0.0, self.coin_cooldown - dt)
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

        # 実時間の進行（メーター・成長・おみやげ）
        prev_stage = self.stage
        events = self.advance_time(dt)
        if self.stage != prev_stage:
            if self.stage == "chick":
                self.hatching = 1.2
            cx, cy = self.owl_center()
            for _ in range(26):
                ang = random.uniform(0, math.tau)
                spd = random.uniform(30, 110)
                self.particles.append(Particle(
                    cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 30,
                    random.uniform(0.8, 1.5), "sparkle", random.uniform(3, 7)))
        if events:
            self.set_message(events[-1].replace("留守の間に", ""))

        if self.warming:
            self.warmth = clamp(self.warmth + 16.0 * dt)
            self.affection = clamp(self.affection + 0.4 * dt)
            self.request_progress("warm", dt)
            self.warm_coin_timer += dt
            if self.warm_coin_timer >= 10.0:
                self.warm_coin_timer = 0.0
                self.earn_coin(1)
            cx, cy = self.owl_center()
            if random.random() < 0.55:
                self.particles.append(Particle(
                    cx + random.uniform(-46, 46), cy + random.uniform(6, 40),
                    random.uniform(-4, 4), random.uniform(-34, -20),
                    random.uniform(0.8, 1.3), "warmth", random.uniform(5, 9)))
            if self.stage == "egg" and random.random() < 0.02:
                self.wiggle = max(self.wiggle, 0.5)
        else:
            self.warm_coin_timer = 0.0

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
    def buy_item(self, item):
        if item["id"] in self.equipment:
            self.set_message(f"{item['name']}はもう置いてあるよ。")
            return
        if self.coins < item["price"]:
            self.set_message(
                f"コインが足りない…{item['name']}は{item['price']}コインだよ。")
            return
        self.coins -= item["price"]
        self.equipment.append(item["id"])
        self.set_message(f"{item['name']}を置いた！{item['desc']}。")
        self.save()

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.shop_open:
                for rect, item in self.shop_rects:
                    if rect.collidepoint(mx, my):
                        if item is None:
                            self.shop_open = False
                        else:
                            self.buy_item(item)
                        return
                return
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
                    elif b["id"] == "shop":
                        self.shop_open = True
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
            if event.key == pygame.K_f and not self.shop_open:
                self.do_feed()
            elif event.key == pygame.K_SPACE and not self.shop_open:
                self.do_pet()
            elif event.key == pygame.K_s:
                self.shop_open = not self.shop_open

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
        self.draw_equipment(surf)
        self.draw_nest_front(surf)
        self.draw_particles(surf)
        self.draw_ui(surf, fonts)
        if self.shop_open:
            self.draw_shop(surf, fonts)

    def draw_equipment(self, surf):
        cx, cy = self.nest_x, self.nest_y
        # ふかふか毛布（巣の縁にかける）
        if self.has("blanket"):
            pygame.draw.ellipse(surf, (196, 110, 130), (cx - 128, cy - 2, 90, 40))
            pygame.draw.ellipse(surf, (220, 140, 158), (cx - 128, cy - 8, 90, 34))
            for i in range(4):
                pygame.draw.arc(surf, (196, 110, 130),
                                (cx - 122 + i * 20, cy - 4, 22, 26),
                                math.pi * 0.1, math.pi * 0.9, 2)
        # 自動餌やり機（巣の右側）
        if self.has("feeder"):
            fx, fy = cx + 150, cy + 6
            pygame.draw.rect(surf, (90, 96, 120), (fx - 26, fy - 58, 52, 62),
                             border_radius=8)
            pygame.draw.rect(surf, (70, 76, 98), (fx - 26, fy - 58, 52, 62),
                             2, border_radius=8)
            pygame.draw.ellipse(surf, (150, 200, 130), (fx - 18, fy - 50, 36, 22))
            pygame.draw.rect(surf, (60, 64, 86), (fx - 8, fy - 22, 16, 14))
            pygame.draw.ellipse(surf, (170, 130, 84), (fx - 30, fy + 2, 60, 18))
            pygame.draw.ellipse(surf, (210, 170, 110), (fx - 22, fy + 4, 44, 12))
            lamp = (140, 230, 150) if int(self.time * 1.5) % 2 == 0 else (90, 160, 110)
            pygame.draw.circle(surf, lamp, (fx + 16, fy - 50), 4)
        # おもちゃの鈴（巣の左側に吊るす）
        if self.has("bell"):
            bx = cx - 158
            sway = math.sin(self.time * 1.8) * 5
            pygame.draw.line(surf, TREE_DARK, (bx, cy - 96), (bx + sway, cy - 40), 2)
            pygame.draw.circle(surf, (246, 206, 96), (int(bx + sway), cy - 30), 13)
            pygame.draw.circle(surf, (214, 168, 64), (int(bx + sway), cy - 30), 13, 2)
            pygame.draw.line(surf, (214, 168, 64),
                             (bx + sway - 12, cy - 24), (bx + sway + 12, cy - 24), 2)
            pygame.draw.circle(surf, (120, 92, 40), (int(bx + sway), cy - 19), 3)
        # 孵化機（ガラスのドーム＋温めランプ）
        if self.has("incubator"):
            dome = pygame.Surface((300, 250), pygame.SRCALPHA)
            pygame.draw.ellipse(dome, (190, 220, 240, 46), (6, 6, 288, 238))
            pygame.draw.ellipse(dome, (210, 235, 250, 110), (6, 6, 288, 238), 3)
            pygame.draw.ellipse(dome, (255, 255, 255, 60), (44, 30, 90, 150))
            surf.blit(dome, (cx - 150, cy - 196))
            # ランプ
            lx, ly = cx, cy - 186
            glow_r = 52
            glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
            for i in range(10, 0, -1):
                pygame.draw.circle(glow, (255, 180, 110, 9),
                                   (glow_r, glow_r), int(glow_r * i / 10))
            surf.blit(glow, (lx - glow_r, ly - glow_r))
            pygame.draw.polygon(surf, (90, 96, 120),
                                [(lx - 20, ly - 14), (lx + 20, ly - 14),
                                 (lx + 12, ly + 4), (lx - 12, ly + 4)])
            pygame.draw.circle(surf, (255, 196, 120), (lx, ly + 6), 8)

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
        stage_text = label_font.render(
            f"いまは {STAGE_LABEL[self.stage]}　{self.day_count()}日目",
            True, TEXT_DIM)
        surf.blit(stage_text, (27, 62))

        # コイン
        pygame.draw.circle(surf, (246, 206, 96), (40, 102), 11)
        pygame.draw.circle(surf, (214, 168, 64), (40, 102), 11, 2)
        coin_text = label_font.render(f"{self.coins}", True, TEXT)
        surf.blit(coin_text, (58, 92))

        # 里のお願い
        req = self.request
        if req:
            unit = "秒" if req["type"] == "warm" else "回"
            if req["done"]:
                line = f"お願い達成！また明日ね（{req['giver']}）"
            else:
                line = (f"{req['giver']}のお願い：{req['label']} "
                        f"{int(req['progress'])}/{req['target']}{unit}"
                        f"（{req['reward']}コイン）")
            req_text = small_font.render(line, True, TEXT_DIM)
            bg = pygame.Surface((req_text.get_width() + 20, 26), pygame.SRCALPHA)
            pygame.draw.rect(bg, (*PANEL, 140), bg.get_rect(), border_radius=13)
            surf.blit(bg, (18, 122))
            surf.blit(req_text, (28, 127))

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


    def draw_shop(self, surf, fonts):
        title_font, label_font, small_font, msg_font = fonts
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 12, 30, 170))
        surf.blit(overlay, (0, 0))
        pw, ph = 520, 430
        px, py = (WIDTH - pw) // 2, (HEIGHT - ph) // 2 - 10
        panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
        pygame.draw.rect(panel, (30, 32, 60, 245), panel.get_rect(),
                         border_radius=18)
        pygame.draw.rect(panel, (150, 144, 190), panel.get_rect(), 2,
                         border_radius=18)
        surf.blit(panel, (px, py))
        title = title_font.render("里のお店", True, TEXT)
        surf.blit(title, (px + 28, py + 20))
        coin_text = label_font.render(f"コイン {self.coins}", True,
                                      (246, 206, 96))
        surf.blit(coin_text, (px + pw - coin_text.get_width() - 28, py + 30))

        self.shop_rects = []
        mouse = pygame.mouse.get_pos()
        iy = py + 84
        for item in SHOP_ITEMS:
            rect = pygame.Rect(px + 24, iy, pw - 48, 68)
            owned = item["id"] in self.equipment
            afford = self.coins >= item["price"]
            if owned:
                color = (44, 58, 52)
            elif rect.collidepoint(mouse) and afford:
                color = BUTTON_HOVER
            else:
                color = BUTTON
            pygame.draw.rect(surf, color, rect, border_radius=12)
            pygame.draw.rect(surf, (150, 144, 190), rect, 1, border_radius=12)
            name = label_font.render(item["name"], True, TEXT)
            surf.blit(name, (rect.x + 18, rect.y + 8))
            desc = small_font.render(item["desc"], True, TEXT_DIM)
            surf.blit(desc, (rect.x + 18, rect.y + 38))
            if owned:
                tag = label_font.render("置いてある", True, (150, 220, 170))
            else:
                tag = label_font.render(
                    f"{item['price']} コイン", True,
                    (246, 206, 96) if afford else (160, 150, 150))
            surf.blit(tag, (rect.right - tag.get_width() - 18, rect.y + 20))
            self.shop_rects.append((rect, item))
            iy += 78
        close = pygame.Rect(px + pw // 2 - 70, py + ph - 58, 140, 42)
        color = BUTTON_HOVER if close.collidepoint(mouse) else BUTTON
        pygame.draw.rect(surf, color, close, border_radius=12)
        pygame.draw.rect(surf, (150, 144, 190), close, 1, border_radius=12)
        close_text = label_font.render("とじる", True, TEXT)
        surf.blit(close_text, (close.centerx - close_text.get_width() // 2,
                               close.y + 9))
        self.shop_rects.append((close, None))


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
                if game.shop_open:
                    game.shop_open = False
                else:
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
