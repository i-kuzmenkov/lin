import tkinter as tk
import math
import random

W, H, RW = 800, 600, 130

class CityGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Мегаполис — Река, мосты, тупики и полиция")
        self.root.resizable(False, False)
        self.cv = tk.Canvas(root, width=W, height=H, bg="#1e2024", highlightthickness=0)
        self.cv.pack()

        self.mw, self.mh = 4200, 3600
        self.hy = [65, 620, 1180, 2100, 3450]
        self.vx = [65, 580, 1140, 1850, 3850]
        self.rx1, self.rx2 = 1380, 1620
        self.parks = [(680, 720, 1040, 1080), (1950, 720, 2450, 1080), (680, 2200, 1040, 2650), (2600, 2200, 3150, 2650)]

        self.roads = [("H", y, 0, self.mw, False) for y in self.hy] + [("V", x, 0, self.mh, False) for x in self.vx]
        self.deads = []
        self.inters = [(x, y) for x in self.vx for y in self.hy]
        self.station = (150, 150, 435, 255)
        self.sx, self.sy = 290, 95
        self.cws = [{"a": "H", "x": 850, "y": 620}, {"a": "H", "x": 2050, "y": 1180}, {"a": "V", "x": 580, "y": 890}, {"a": "V", "x": 1140, "y": 1550}]

        self.in_car = True
        self.x, self.y, self.ang, self.spd = float(self.sx), float(self.sy), 0.0, 0.0
        self.cx, self.cy, self.cang, self.ccol = self.x, self.y, 0.0, "#e74c3c"
        self.keys = set()
        root.bind("<KeyPress>", self.on_key)
        root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keycode))
        root.bind("<FocusOut>", lambda e: self.keys.clear())

        self.blocks, self.blds = self.gen_city()
        self.traffic = self.gen_traffic()
        self.police = self.gen_police()
        self.peds = self.gen_peds()
        self.cpx, self.cpy = self.spawn_cp()

        self.score, self.w_t, self.stars, self.arr_t = 10, 0, 0, 0
        self.warn, self.warn_t, self.red_cd, self.lt = "", 0, 0, 0
        self.blink, self.b_ang = 0, None
        self.hits, self.hit_cd, self.exp_t, self.parts, self.fire_t, self.player_died = 0, 0, 0, [], 0, False
        self.update()

    def on_key(self, e):
        self.keys.add(e.keycode)
        if e.keycode == 24: self.set_blink(-1)
        if e.keycode == 27: self.set_blink(1)
        if e.keycode in (41, 26, 36): self.toggle_car()

    def toggle_car(self):
        if self.in_car:
            self.in_car = False
            self.cx, self.cy, self.cang, self.spd = self.x, self.y, self.ang, 0.0
            r = math.radians(self.cang - 90)
            ex, ey = self.cx + math.cos(r) * 28, self.cy + math.sin(r) * 28
            if not self.hit_bld(ex, ey, 8): self.x, self.y = ex, ey
            self.msg("Вы вышли из машины (F — сесть)")
        else:
            if math.hypot(self.x - self.cx, self.y - self.cy) < 48:
                self.in_car, self.x, self.y, self.ang, self.spd = True, self.cx, self.cy, self.cang, 0.0
                self.msg("Вы сели в машину")
                return
            for i, c in enumerate(self.traffic):
                if math.hypot(self.x - c["x"], self.y - c["y"]) < 48:
                    self.traffic.append({"x": self.cx, "y": self.cy, "d": round(self.cang / 90) * 90 % 360, "s": 4.2, "c": self.ccol})
                    self.in_car, self.x, self.y, self.ang = True, c["x"], c["y"], float(c["d"])
                    self.cx, self.cy, self.cang, self.ccol, self.spd = self.x, self.y, self.ang, c["c"], 0.0
                    self.traffic.pop(i)
                    self.msg("Вы сели в другое авто!")
                    return

    def msg(self, t):
        self.warn, self.warn_t = t, 110

    def light_st(self):
        t = self.lt % 600
        if t < 240: return "GREEN", "RED"
        if t < 300: return "YELLOW", "RED"
        if t < 540: return "RED", "GREEN"
        return "RED", "YELLOW"

    def on_road(self, x, y, m=0):
        h = RW // 2 - m
        for a, f, s, e, _ in self.roads:
            if a == "H" and (s - m) <= x <= (e + m) and abs(y - f) <= h: return True
            if a == "V" and (s - m) <= y <= (e + m) and abs(x - f) <= h: return True
        return False

    def gen_city(self):
        bl, bd, h = [], [self.station], RW // 2
        for gx in range(h + 20, self.mw - h - 180, 260):
            for gy in range(h + 20, self.mh - h - 180, 260):
                x1, y1, x2, y2 = gx, gy, gx + 232, gy + 232
                cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                pts = [(x1, y1), (x2, y1), (x1, y2), (x2, y2), (cx, cy), (cx, y1), (cx, y2), (x1, cy), (x2, cy)]
                if any(self.on_road(px, py, -18) for px, py in pts): continue
                if x1 < 460 and y1 < 280: continue
                if not (x2 < self.rx1 - 35 or x1 > self.rx2 + 35): continue
                if any(not (x2 < px1 or x1 > px2 or y2 < py1 or y1 > py2) for px1, py1, px2, py2 in self.parks): continue
                bl.append((x1 - 12, y1 - 12, x2 + 12, y2 + 12))
                bd.append((x1, y1, x2, y2))
        return bl, bd

    def gen_traffic(self):
        cars, cols = [], ["#3498db", "#ecf0f1", "#95a5a6", "#e67e22", "#9b59b6", "#2ecc71"]
        for y in self.hy:
            for _ in range(2):
                cars.append({"x": random.randint(100, self.mw - 100), "y": y + 30, "d": 0, "s": 4.2, "c": random.choice(cols)})
                cars.append({"x": random.randint(100, self.mw - 100), "y": y - 30, "d": 180, "s": 4.2, "c": random.choice(cols)})
        for x in self.vx:
            for _ in range(2):
                cars.append({"x": x - 30, "y": random.randint(100, self.mh - 100), "d": 90, "s": 4.2, "c": random.choice(cols)})
                cars.append({"x": x + 30, "y": random.randint(100, self.mh - 100), "d": 270, "s": 4.2, "c": random.choice(cols)})
        return cars

    def gen_police(self):
        cops = [{"x": random.randint(400, self.mw - 400), "y": y + 30, "d": 0, "s": 4.4, "cd": 0} for y in self.hy[:4]]
        cops += [{"x": x - 30, "y": random.randint(400, self.mh - 400), "d": 90, "s": 4.4, "cd": 0} for x in self.vx[:4]]
        return cops

    def gen_peds(self):
        peds, h, cols = [], RW // 2, ["#ff6b6b", "#4ecdc4", "#ffe66d", "#a8e6cf", "#ff8b94"]
        for y in self.hy[:3]:
            for sd in (-h - 10, h + 10):
                for _ in range(3):
                    peds.append({"x": random.randint(100, 1250), "y": y + sd, "a": "H", "d": random.choice([-1, 1]), "s": 1.3, "c": random.choice(cols), "cd": 0})
        for cw in self.cws:
            if cw["a"] == "H": peds.append({"x": cw["x"], "y": cw["y"] - h - 12, "a": "V", "d": 1, "s": 1.3, "c": "#ff9ff3", "cd": 0})
            else: peds.append({"x": cw["x"] - h - 12, "y": cw["y"], "a": "H", "d": 1, "s": 1.3, "c": "#54a0ff", "cd": 0})
        return peds

    def spawn_cp(self):
        a, f, s, e, _ = random.choice(self.roads)
        return (random.randint(int(s + 80), int(e - 80)), f) if a == "H" else (f, random.randint(int(s + 80), int(e - 80)))

    def hit_bld(self, x, y, r):
        if self.on_road(x, y, r): return False
        return any(x1 - r < x < x2 + r and y1 - r < y < y2 + r for x1, y1, x2, y2 in self.blds)

    def can_turn(self, side):
        r, sr = math.radians(self.ang), math.radians(self.ang + side * 90)
        return any(self.on_road(self.x + math.cos(r) * d + math.cos(sr) * 75, self.y + math.sin(r) * d + math.sin(sr) * 75, 10) for d in (0, 45, 90, 135))

    def set_blink(self, side):
        if not self.in_car: return
        if self.blink == side: self.blink, self.b_ang = 0, None; return
        if self.can_turn(side): self.blink, self.b_ang = side, (round(self.ang / 90) * 90 + side * 90) % 360
        else: self.msg("Поворот запрещён (нет дороги)")

    def upd_blink(self):
        if not self.in_car: self.blink = 0; return
        l, r = (38 in self.keys) or (113 in self.keys), (40 in self.keys) or (114 in self.keys)
        if abs(self.spd) > 1.0:
            if l and self.blink != -1 and self.can_turn(-1): self.blink, self.b_ang = -1, (round(self.ang / 90) * 90 - 90) % 360
            elif r and self.blink != 1 and self.can_turn(1): self.blink, self.b_ang = 1, (round(self.ang / 90) * 90 + 90) % 360
        if self.blink != 0 and self.b_ang is not None and not l and not r and abs((self.ang - self.b_ang + 180) % 360 - 180) < 14:
            self.blink, self.b_ang = 0, None

    def handle_input(self):
        if self.exp_t > 0 and getattr(self, "player_died", False): return
        u, d = (25 in self.keys) or (111 in self.keys), (39 in self.keys) or (116 in self.keys)
        l, r = (38 in self.keys) or (113 in self.keys), (40 in self.keys) or (114 in self.keys)
        if self.in_car:
            if u: self.spd += 0.34
            elif d: self.spd -= 0.27
            else: self.spd = 0 if abs(self.spd) < 0.1 else (self.spd - 0.1 if self.spd > 0 else self.spd + 0.1)
            self.spd = max(-6.0, min(12.0, self.spd))
            if abs(self.spd) > 0.2:
                dr = 1 if self.spd > 0 else -1
                if l: self.ang -= 4.5 * dr
                if r: self.ang += 4.5 * dr
            self.upd_blink()
        else:
            vx, vy = (-1 if l else 0) + (1 if r else 0), (-1 if u else 0) + (1 if d else 0)
            if vx or vy:
                ln = math.hypot(vx, vy)
                vx, vy = (vx / ln) * 3.2, (vy / ln) * 3.2
                self.ang = math.degrees(math.atan2(vy, vx))
                self.x += vx
                if self.hit_bld(self.x, self.y, 7) or not (10 < self.x < self.mw - 10): self.x -= vx
                self.y += vy
                if self.hit_bld(self.x, self.y, 7) or not (10 < self.y < self.mh - 10): self.y -= vy

    def explode(self):
        self.fire_t = 0
        self.player_died = self.in_car
        self.exp_t, self.spd, self.w_t, self.stars, self.arr_t = 150, 0.0, 0, 0, 0
        self.parts = [{"x": self.cx, "y": self.cy, "vx": math.cos(a) * s, "vy": math.sin(a) * s, "sz": random.randint(6, 16), "c": random.choice(["#ff2a2a", "#ff7b00", "#ffd000", "#333333"])} for a, s in [(random.uniform(0, 6.28), random.uniform(2, 9.5)) for _ in range(32)]]

    def upd_police(self):
        near = False
        for cp in self.police:
            if cp["cd"] > 0: cp["cd"] -= 1
            dist = math.hypot(self.x - cp["x"], self.y - cp["y"])
            if self.w_t > 0 and dist < 1200:
                if dist <= 85:
                    spd, cp["d"] = 0.0, round(math.degrees(math.atan2(self.y - cp["y"], self.x - cp["x"])) / 90) * 90 % 360
                else:
                    spd = 6.5
                    if cp["cd"] == 0:
                        for rx, ry in self.inters:
                            if abs(cp["x"] - rx) < 45 and abs(cp["y"] - ry) < 45:
                                dx, dy = self.x - cp["x"], self.y - cp["y"]
                                if abs(dx) > abs(dy): cp["d"], cp["y"] = (0 if dx > 0 else 180), ry + (30 if dx > 0 else -30)
                                else: cp["d"], cp["x"] = (90 if dy > 0 else 270), rx + (-30 if dy > 0 else 30)
                                cp["cd"] = 35
            else: spd = cp["s"]

            if spd > 0 and abs(cp.get("vx", 0)) < 0.4 and abs(cp.get("vy", 0)) < 0.4:
                nx, ny = cp["x"], cp["y"]
                if cp["d"] == 0:
                    nx += spd
                    if nx > self.mw - 50: cp["d"], ny = 180, ny - 60
                elif cp["d"] == 180:
                    nx -= spd
                    if nx < 50: cp["d"], ny = 0, ny + 60
                elif cp["d"] == 90:
                    ny += spd
                    if ny > self.mh - 50: cp["d"], nx = 270, nx + 60
                elif cp["d"] == 270:
                    ny -= spd
                    if ny < 50: cp["d"], nx = 90, nx - 60
                if math.hypot(self.cx - nx, self.cy - ny) >= 38: cp["x"], cp["y"] = nx, ny
            if self.w_t > 0 and dist < 115: near = True

        if near:
            self.arr_t += 1
            if self.arr_t >= 60:
                self.arr_t = self.w_t = self.stars = 0
                self.score, self.in_car = max(0, self.score - 5), True
                self.x = self.cx = float(self.sx); self.y = self.cy = float(self.sy); self.ang = self.cang = self.spd = 0.0
                self.msg("ВЫ АРЕСТОВАНЫ! Штраф -5 очков у участка")
        else: self.arr_t = max(0, self.arr_t - 3)

    def collisions(self):
        all_c = self.traffic + self.police
        for c in all_c:
            c.setdefault("vx", 0.0); c.setdefault("vy", 0.0)
            if abs(c["vx"]) > 0.05 or abs(c["vy"]) > 0.05:
                nx, ny = c["x"] + c["vx"], c["y"] + c["vy"]
                if not self.hit_bld(nx, ny, 16) and 15 < nx < self.mw - 15 and 15 < ny < self.mh - 15: c["x"], c["y"] = nx, ny
                c["vx"] *= 0.85; c["vy"] *= 0.85

        for c in all_c:
            dx, dy = self.cx - c["x"], self.cy - c["y"]
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 38.0:
                nx, ny, ov = dx / dist, dy / dist, (38.0 - dist) * 0.55
                px, py = self.cx + nx * ov, self.cy + ny * ov
                if not self.hit_bld(px, py, 16) and 15 < px < self.mw - 15 and 15 < py < self.mh - 15:
                    self.cx, self.cy = px, py
                    if self.in_car: self.x, self.y = px, py
                cx, cy = c["x"] - nx * ov, c["y"] - ny * ov
                if not self.hit_bld(cx, cy, 16) and 15 < cx < self.mw - 15 and 15 < cy < self.mh - 15: c["x"], c["y"] = cx, cy
                imp = max(3.5, abs(self.spd) * 0.85) if self.in_car else 3.5
                c["vx"] -= nx * imp; c["vy"] -= ny * imp
                if self.in_car and abs(self.spd) > 1.2:
                    self.spd *= -0.35
                    if c in self.police:
                        self.stars, self.w_t = 3, max(self.w_t, 600)
                        self.msg("ВЫ УДАРИЛИ ПОЛИЦИЮ! +3 ЗВЕЗДЫ")
                    if self.hit_cd == 0 and self.exp_t == 0:
                        self.hit_cd, self.hits = 25, self.hits + 1
                        if self.hits >= 5 and getattr(self, "fire_t", 0) == 0:
                            self.fire_t = 60
                            self.msg("МАШИНА ГОРИТ! ВЫПРЫГИВАЙТЕ (F)!")
                            return
                        self.score = max(0, self.score - 2)
                        self.msg(f"УДАР ПО МАШИНЕ ({self.hits}/5)! На 5-й раз взрыв!")

        for i in range(len(all_c)):
            for j in range(i + 1, len(all_c)):
                c1, c2 = all_c[i], all_c[j]
                dx, dy = c1["x"] - c2["x"], c1["y"] - c2["y"]
                dist = math.hypot(dx, dy)
                if 0.001 < dist < 38.0:
                    nx, ny, ov = dx / dist, dy / dist, (38.0 - dist) * 0.5
                    c1["x"] += nx * ov; c1["y"] += ny * ov; c2["x"] -= nx * ov; c2["y"] -= ny * ov
                    c1["vx"] += nx * 2; c1["vy"] += ny * 2; c2["vx"] -= nx * 2; c2["vy"] -= ny * 2

    def update_physics(self):
        self.lt += 1
        if self.hit_cd > 0: self.hit_cd -= 1
        if self.warn_t > 0: self.warn_t -= 1
        if self.red_cd > 0: self.red_cd -= 1
        if getattr(self, "fire_t", 0) > 0:
            self.fire_t -= 1
            if self.in_car:
                self.spd *= 0.94
            if self.fire_t == 0:
                self.explode()
                if self.player_died:
                    return

        if self.exp_t > 0:
            self.exp_t -= 1
            for pt in self.parts: pt["x"] += pt["vx"]; pt["y"] += pt["vy"]; pt["vx"] *= 0.92; pt["vy"] *= 0.92
            if self.exp_t == 0:
                self.hits = 0
                if getattr(self, "player_died", False):
                    self.player_died = False
                    self.in_car, self.score = True, max(0, self.score - 10)
                    self.x = self.cx = float(self.sx); self.y = self.cy = float(self.sy); self.ang = self.cang = self.spd = 0.0
                    self.msg("НОВАЯ МАШИНА! Штраф за ремонт: -10 очков")
                else:
                    self.cx, self.cy = -9999.0, -9999.0
                    self.msg("ВЫ УСПЕЛИ ВЫПРЫГНУТЬ! Угоните другое авто (F)")
            if getattr(self, "player_died", False):
                return

        if self.w_t > 0: self.w_t -= 1
        else: self.stars = 0
        hl, vl = self.light_st()
        h = RW // 2

        if self.in_car:
            r = math.radians(self.ang)
            dx, dy = math.cos(r) * self.spd, math.sin(r) * self.spd
            self.x += dx
            if self.hit_bld(self.x, self.y, 16) or not (15 < self.x < self.mw - 15): self.x -= dx; self.spd *= -0.35
            self.y += dy
            if self.hit_bld(self.x, self.y, 16) or not (15 < self.y < self.mh - 15): self.y -= dy; self.spd *= -0.35
            if (self.rx1 < self.x < self.rx2) and not any(abs(self.y - y) <= h for y in self.hy):
                self.x = self.cx = float(self.sx); self.y = self.cy = float(self.sy); self.ang = self.cang = self.spd = 0.0
                self.score = max(0, self.score - 5)
                self.msg("ВЫ УПАЛИ В РЕКУ! Эвакуация: -5 очков")
            self.cx, self.cy, self.cang = self.x, self.y, self.ang

            if abs(self.spd) > 1.5 and self.red_cd == 0:
                hz = abs(math.cos(r)) > abs(math.sin(r))
                for rx, ry in self.inters:
                    if abs(self.x - rx) < h - 15 and abs(self.y - ry) < h - 15 and ((hz and hl == "RED") or (not hz and vl == "RED")):
                        self.score, self.red_cd = max(0, self.score - 5), 90
                        self.msg("ПРОЕЗД НА КРАСНЫЙ: -5 очков")

        for c in self.traffic:
            c.setdefault("tcd", 0)
            if c["tcd"] > 0: c["tcd"] -= 1
            stop, sd = False, h + 22
            if c["d"] == 0 and hl != "GREEN" and any(0 < (rx - sd) - c["x"] < 25 for rx in self.vx): stop = True
            elif c["d"] == 180 and hl != "GREEN" and any(0 < c["x"] - (rx + sd) < 25 for rx in self.vx): stop = True
            elif c["d"] == 90 and vl != "GREEN" and any(0 < (ry - sd) - c["y"] < 25 for ry in self.hy): stop = True
            elif c["d"] == 270 and vl != "GREEN" and any(0 < c["y"] - (ry + sd) < 25 for ry in self.hy): stop = True
            for cw in self.cws:
                if math.hypot(c["x"] - cw["x"], c["y"] - cw["y"]) < 95 and any(math.hypot(p["x"] - cw["x"], p["y"] - cw["y"]) < h + 10 for p in self.peds): stop = True
            if not stop and abs(c.get("vx", 0)) < 0.4 and abs(c.get("vy", 0)) < 0.4:
                if c["tcd"] == 0:
                    for rx, ry in self.inters:
                        if abs(c["x"] - rx) < 18 and abs(c["y"] - ry) < 18:
                            if random.random() < 0.45:
                                if c["d"] in (0, 180): c["d"] = random.choice([90, 270]); c["x"] = rx + (-30 if c["d"] == 90 else 30)
                                else: c["d"] = random.choice([0, 180]); c["y"] = ry + (30 if c["d"] == 0 else -30)
                            c["tcd"] = 45
                nx, ny = c["x"] + (c["s"] if c["d"] == 0 else (-c["s"] if c["d"] == 180 else 0)), c["y"] + (c["s"] if c["d"] == 90 else (-c["s"] if c["d"] == 270 else 0))
                if self.hit_bld(nx, ny, 16):
                    c["d"], c["tcd"] = (c["d"] + 180) % 360, 30
                    if c["d"] == 0: c["y"] += 60
                    elif c["d"] == 180: c["y"] -= 60
                    elif c["d"] == 90: c["x"] -= 60
                    elif c["d"] == 270: c["x"] += 60
                else: c["x"], c["y"] = nx % self.mw, ny % self.mh

        self.upd_police()
        self.collisions()

        for p in self.peds:
            if p["cd"] > 0: p["cd"] -= 1
            if p["a"] == "H":
                nx = p["x"] + p["d"] * p["s"]
                if not any(abs(p["x"] - rx) >= h and abs(nx - rx) < h and vl != "RED" for rx in self.vx):
                    p["x"] = nx
                    if p["x"] < 20 or p["x"] > 1280: p["d"] *= -1
            else:
                ny = p["y"] + p["d"] * p["s"]
                if not any(abs(p["y"] - ry) >= h and abs(ny - ry) < h and hl != "RED" for ry in self.hy):
                    p["y"] = ny
                    if p["y"] < 20 or p["y"] > 1850: p["d"] *= -1
            if self.in_car and p["cd"] == 0 and math.hypot(self.x - p["x"], self.y - p["y"]) < 24:
                p["cd"], self.spd, self.score = 60, self.spd * 0.4, max(0, self.score - 10)
                self.msg("НАЕЗД НА ПЕШЕХОДА: -10 очков")

        if math.hypot(self.x - self.cpx, self.y - self.cpy) < 40:
            self.score += 10; self.cpx, self.cpy = self.spawn_cp()

    def draw_car(self, cx, cy, ang, col, lgt=True, cop=False):
        r = math.radians(ang)
        ca, sa = math.cos(r), math.sin(r)
        pts = [
            cx + (-23 * ca + 12 * sa), cy + (-23 * sa - 12 * ca),
            cx + (23 * ca + 12 * sa), cy + (23 * sa - 12 * ca),
            cx + (23 * ca - 12 * sa), cy + (23 * sa + 12 * ca),
            cx + (-23 * ca - 12 * sa), cy + (-23 * sa + 12 * ca),
        ]
        self.cv.create_polygon(*pts, fill="#111111" if cop else col, outline="#ffffff", width=2)
        rpts = [
            cx + (-11 * ca + 8 * sa), cy + (-11 * sa - 8 * ca),
            cx + (11 * ca + 8 * sa), cy + (11 * sa - 8 * ca),
            cx + (11 * ca - 8 * sa), cy + (11 * sa + 8 * ca),
            cx + (-11 * ca - 8 * sa), cy + (-11 * sa + 8 * ca),
        ]
        self.cv.create_polygon(*rpts, fill="#f8f9fa" if cop else "#1e293b", outline="")
        if cop:
            self.cv.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#ff2a2a" if (self.lt // 8) % 2 == 0 else "#2a7fff", outline="")
        if lgt:
            for py in (-7, 7):
                fx, fy = cx + (23 * ca - py * sa), cy + (23 * sa + py * ca)
                bx, by = cx + (-23 * ca - py * sa), cy + (-23 * sa + py * ca)
                self.cv.create_oval(fx - 3, fy - 3, fx + 3, fy + 3, fill="#fff68f", outline="")
                self.cv.create_oval(bx - 2, by - 2, bx + 2, by + 2, fill="#ff3b30", outline="")

    def render(self):
        self.cv.delete("all")
        cx, cy, h = self.x - W // 2, self.y - H // 2, RW // 2
        hl, vl = self.light_st()

        rx1, rx2 = self.rx1 - cx, self.rx2 - cx
        if rx2 > -40 and rx1 < W + 40:
            self.cv.create_rectangle(rx1 - 16, 0, rx2 + 16, H, fill="#64748b", outline="")
            self.cv.create_rectangle(rx1, 0, rx2, H, fill="#1d4ed8", outline="")
            for wy in range(-int(cy) % 90, H, 90):
                self.cv.create_line(rx1 + 25, wy, rx1 + 75, wy + 8, rx1 + 125, wy, fill="#60a5fa", width=2)
                self.cv.create_line(rx1 + 110, wy + 40, rx1 + 165, wy + 48, rx1 + 215, wy + 40, fill="#60a5fa", width=2)

        for x1, y1, x2, y2 in self.parks:
            sx1, sy1, sx2, sy2 = x1 - cx, y1 - cy, x2 - cx, y2 - cy
            if sx2 > 0 and sx1 < W and sy2 > 0 and sy1 < H:
                self.cv.create_rectangle(sx1, sy1, sx2, sy2, fill="#15803d", outline="#86efac", width=3)
                self.cv.create_line(sx1, (sy1 + sy2) / 2, sx2, (sy1 + sy2) / 2, fill="#d6d3d1", width=10)
                self.cv.create_line((sx1 + sx2) / 2, sy1, (sx1 + sx2) / 2, sy2, fill="#d6d3d1", width=10)
                for tx in range(int(x1 + 45), int(x2 - 30), 85):
                    for ty in range(int(y1 + 45), int(y2 - 30), 85):
                        self.cv.create_oval(tx - cx - 18, ty - cy - 18, tx - cx + 18, ty - cy + 18, fill="#166534", outline="#14532d", width=2)
                        self.cv.create_oval(tx - cx - 10, ty - cy - 10, tx - cx + 10, ty - cy + 10, fill="#22c55e", outline="")

        for a, f, s, e, dead in self.roads:
            if a == "H":
                r1, r2, t1, t2 = s - h - cx, e + h - cx, f - h - cy, f + h - cy
                if r2 > 0 and r1 < W and t2 > 0 and t1 < H:
                    self.cv.create_rectangle(r1, t1, r2, t2, fill="#2c3038", outline="")
                    self.cv.create_line(r1, t1 + 6, r2, t1 + 6, fill="#d0d5dd", width=2)
                    self.cv.create_line(r1, t2 - 6, r2, t2 - 6, fill="#d0d5dd", width=2)
                    if dead: self.cv.create_line(r2 - 6, t1 + 6, r2 - 6, t2 - 6, fill="#d0d5dd", width=2)
            else:
                r1, r2, t1, t2 = f - h - cx, f + h - cx, s - h - cy, e + h - cy
                if r2 > 0 and r1 < W and t2 > 0 and t1 < H:
                    self.cv.create_rectangle(r1, t1, r2, t2, fill="#2c3038", outline="")
                    self.cv.create_line(r1 + 6, t1, r1 + 6, t2, fill="#d0d5dd", width=2)
                    self.cv.create_line(r2 - 6, t1, r2 - 6, t2, fill="#d0d5dd", width=2)
                    if dead: self.cv.create_line(r1 + 6, t2 - 6, r2 - 6, t2 - 6, fill="#d0d5dd", width=2)

        for a, f, s, e in self.deads:
            jx, jy = (s if a == "H" else f) - cx, (f if a == "H" else s) - cy
            if -h - 40 < jx < W + h + 40 and -h - 40 < jy < H + h + 40:
                self.cv.create_rectangle(jx - h + 7, jy - h + 7, jx + h - 7, jy + h - 7, fill="#2c3038", outline="")

        mw, mh = 168, 144; mx, my = W - mw - 15, H - mh - 15
        self.cv.create_rectangle(mx, my, mx + mw, my + mh, fill="#111317", outline="#64748b", width=2)
        self.cv.create_rectangle(mx + self.rx1 * mw / self.mw, my, mx + self.rx2 * mw / self.mw, my + mh, fill="#2563eb", outline="")
        for x1, y1, x2, y2 in self.parks: self.cv.create_rectangle(mx + x1 * mw / self.mw, my + y1 * mh / self.mh, mx + x2 * mw / self.mw, my + y2 * mh / self.mh, fill="#16a34a", outline="")
        for a, f, s, e, dead in self.roads:
            if a == "H":
                xs, xe, yc = (s - 2 - cx if dead else s - h - cx), (e + h - 14 - cx if dead else e + h - cx), f - cy
                if xe > 0 and xs < W and -20 < yc < H + 20:
                    self.cv.create_line(xs, yc - 2, xe, yc - 2, fill="#f1c40f", width=2)
                    self.cv.create_line(xs, yc + 2, xe, yc + 2, fill="#f1c40f", width=2)
                    if dead:
                        self.cv.create_line(xe, f - h + 8 - cy, xe, f + h - 8 - cy, fill="#f1c40f", width=2)
                        self.cv.create_line(xe + 4, f - h + 8 - cy, xe + 4, f + h - 8 - cy, fill="#f1c40f", width=2)
            else:
                ys, ye, xc = (s - 2 - cy if dead else s - h - cy), (e + h - 14 - cy if dead else e + h - cy), f - cx
                if ye > 0 and ys < H and -20 < xc < W + 20:
                    self.cv.create_line(xc - 2, ys, xc - 2, ye, fill="#f1c40f", width=2)
                    self.cv.create_line(xc + 2, ys, xc + 2, ye, fill="#f1c40f", width=2)
                    if dead:
                        self.cv.create_line(f - h + 8 - cx, ye, f + h - 8 - cx, ye, fill="#f1c40f", width=2)
                        self.cv.create_line(f - h + 8 - cx, ye + 4, f + h - 8 - cx, ye + 4, fill="#f1c40f", width=2)

        for y in self.hy:
            by1, by2, bx1, bx2 = y - h - cy, y + h - cy, self.rx1 - 18 - cx, self.rx2 + 18 - cx
            if bx2 > 0 and bx1 < W and by2 > 0 and by1 < H:
                self.cv.create_rectangle(bx1, by1 - 8, bx2, by1 + 4, fill="#cbd5e1", outline="#334155", width=2)
                self.cv.create_rectangle(bx1, by2 - 4, bx2, by2 + 8, fill="#cbd5e1", outline="#334155", width=2)
                for lx in range(int(bx1 + 25), int(bx2 - 15), 55):
                    self.cv.create_line(lx, by1 - 6, lx, by2 + 6, fill="#94a3b8", width=2)
                    self.cv.create_oval(lx - 4, by1 - 10, lx + 4, by1 - 2, fill="#fef08a", outline="")
                    self.cv.create_oval(lx - 4, by2 + 2, lx + 4, by2 + 10, fill="#fef08a", outline="")

        for cw in self.cws:
            x, y = cw["x"] - cx, cw["y"] - cy
            if -80 < x < W + 80 and -80 < y < H + 80:
                for off in range(-h + 12, h - 12, 14):
                    if cw["a"] == "H": self.cv.create_rectangle(x - 14, y + off, x + 14, y + off + 7, fill="#e5e7eb", outline="")
                    else: self.cv.create_rectangle(x + off, y - 14, x + off + 7, y + 14, fill="#e5e7eb", outline="")

        for rx, ry in self.inters:
            ix, iy = rx - cx, ry - cy
            if -h - 90 < ix < W + h + 90 and -h - 90 < iy < H + h + 90:
                self.cv.create_rectangle(ix - h + 7, iy - h + 7, ix + h - 7, iy + h - 7, fill="#2c3038", outline="")
                for px, py, st in ((ix - h - 18, iy + h + 28, hl), (ix + h + 18, iy - h - 28, hl), (ix - h - 18, iy - h - 28, vl), (ix + h + 18, iy + h + 28, vl)):
                    self.cv.create_line(px, py + 22, px, py + 34, fill="#64748b", width=4)
                    self.cv.create_rectangle(px - 9, py - 22, px + 9, py + 22, fill="#9ca3af", outline="#374151", width=2)
                    for sn, sy, oc in (("RED", py - 14, "#ff2a2a"), ("YELLOW", py, "#ffd000"), ("GREEN", py + 14, "#22c55e")):
                        if st == sn: self.cv.create_oval(px - 5, sy - 5, px + 5, sy + 5, fill=oc, outline="#fff", width=2)
                        else: self.cv.create_oval(px - 4, sy - 4, px + 4, sy + 4, fill="#374151", outline="")

        for x1, y1, x2, y2 in self.blocks:
            if x2 - cx > 0 and x1 - cx < W and y2 - cy > 0 and y1 - cy < H:
                self.cv.create_rectangle(x1 - cx, y1 - cy, x2 - cx, y2 - cy, fill="#6c757d", outline="#adb5bd", width=2)

        px1, py1, px2, py2 = self.station
        if px2 - cx > 0 and px1 - cx < W and py2 - cy > 0 and py1 - cy < H:
            self.cv.create_rectangle(px1 - cx, py1 - cy, px2 - cx, py2 - cy, fill="#2b4c7e", outline="#0f172a", width=3)
            self.cv.create_text((px1 + px2) / 2 - cx, (py1 + py2) / 2 - cy, text="ПОЛИЦИЯ / УЧАСТОК", fill="#fff", font=("Arial", 13, "bold"))

        bcols = ("#475569", "#52525b", "#57534e", "#3f3f46")
        for x1, y1, x2, y2 in self.blds:
            if (x1, y1, x2, y2) == self.station: continue
            if x2 - cx > 0 and x1 - cx < W and y2 - cy > 0 and y1 - cy < H:
                self.cv.create_rectangle(x1 - cx, y1 - cy, x2 - cx, y2 - cy, fill=bcols[(int(x1) + int(y1)) % 4], outline="#0f172a", width=2)
                self.cv.create_rectangle(x1 + 14 - cx, y1 + 14 - cy, x2 - 14 - cx, y2 - 14 - cy, fill="#1e293b", outline="#64748b")
                self.cv.create_rectangle(x1 + 26 - cx, y1 + 26 - cy, x1 + 52 - cx, y1 + 48 - cy, fill="#94a3b8", outline="#334155")

        for p in self.peds:
            px, py = p["x"] - cx, p["y"] - cy
            if -20 < px < W + 20 and -20 < py < H + 20:
                self.cv.create_oval(px - 6, py - 6, px + 6, py + 6, fill=p["c"], outline="#111")
                self.cv.create_oval(px - 3, py - 3, px + 3, py + 3, fill="#f5cba7", outline="")

        self.cv.create_oval(self.cpx - cx - 22, self.cpy - cy - 22, self.cpx - cx + 22, self.cpy - cy + 22, outline="#00ffff", width=4)
        a = math.atan2(self.cpy - self.y, self.cpx - self.x)
        self.cv.create_oval(W // 2 + math.cos(a) * 55 - 5, H // 2 + math.sin(a) * 55 - 5, W // 2 + math.cos(a) * 55 + 5, H // 2 + math.sin(a) * 55 + 5, fill="#00ffff", outline="")

        for c in self.traffic:

            if a == "H": self.cv.create_line(mx + s * mw / self.mw, my + f * mh / self.mh, mx + e * mw / self.mw, my + f * mh / self.mh, fill="#64748b" if dead else "#94a3b8", width=2)
            else: self.cv.create_line(mx + f * mw / self.mw, my + s * mh / self.mh, mx + f * mw / self.mw, my + e * mh / self.mh, fill="#64748b" if dead else "#94a3b8", width=2)
        self.cv.create_oval(mx + self.cpx * mw / self.mw - 3, my + self.cpy * mh / self.mh - 3, mx + self.cpx * mw / self.mw + 3, my + self.cpy * mh / self.mh + 3, fill="#00ffff", outline="")
        self.cv.create_oval(mx + self.x * mw / self.mw - 3, my + self.y * mh / self.mh - 3, mx + self.x * mw / self.mw + 3, my + self.y * mh / self.mh + 3, fill="#ef4444", outline="")

        if self.arr_t > 0:
            bx, by = W // 2 - 130, 115
            self.cv.create_rectangle(bx, by, bx + 260, by + 22, fill="#111", outline="#ff3b30", width=2)
            self.cv.create_rectangle(bx + 2, by + 2, bx + int(260 * (self.arr_t / 60.0)) - 2, by + 20, fill="#ff3b30", outline="")
            self.cv.create_text(W // 2, by + 11, text=f"АРЕСТ: {max(0.0, 1.0 - self.arr_t / 60.0):.1f} сек", fill="#fff", font=("Arial", 11, "bold"))
        if self.warn_t > 0: self.cv.create_text(W // 2, 85, text=self.warn, fill="#ff4d4d", font=("Arial", 16, "bold"))
        if self.exp_t > 0 and getattr(self, "player_died", False):
            self.cv.create_rectangle(W // 2 - 230, H // 2 - 50, W // 2 + 230, H // 2 + 50, fill="#111", outline="#ff2a2a", width=3)
            if getattr(self, "player_died", False): self.cv.create_text(W // 2, H // 2 - 14, text="ВЫ ПОГИБЛИ", fill="#ff2a2a", font=("Arial", 28, "bold"))
            self.cv.create_text(W // 2, H // 2 + 22, text="Машина взорвалась после 5 столкновений", fill="#fff", font=("Arial", 13, "bold"))

    def update(self):
        self.handle_input()
        self.update_physics()
        self.render()
        if getattr(self, "in_car", True):
            self.draw_car(W // 2, H // 2, getattr(self, "ang", 0.0), getattr(self, "ccol", "#e74c3c"), True, False)
        cx_cam = getattr(self, "x", 0.0) - W // 2
        cy_cam = getattr(self, "y", 0.0) - H // 2
        for c in getattr(self, "traffic", []):
            sx, sy = c["x"] - cx_cam, c["y"] - cy_cam
            if -60 < sx < W + 60 and -60 < sy < H + 60:
                self.draw_car(sx, sy, float(c.get("d", c.get("dir", 0))), c.get("c", c.get("color", "#3498db")), True, False)
        for cp in getattr(self, "police", []):
            sx, sy = cp["x"] - cx_cam, cp["y"] - cy_cam
            if -60 < sx < W + 60 and -60 < sy < H + 60:
                self.draw_car(sx, sy, float(cp.get("d", cp.get("dir", 0))), "#111111", True, True)
        if not getattr(self, "in_car", True):
            self.draw_car(getattr(self, "cx", self.x) - cx_cam, getattr(self, "cy", self.y) - cy_cam, getattr(self, "cang", 0.0), getattr(self, "ccol", "#e74c3c"), False, False)
        exp_t = getattr(self, "exp_t", getattr(self, "explosion_timer", 0))
        if exp_t > 0:
            ex = getattr(self, "cx", self.x) - (self.x - W // 2)
            ey = getattr(self, "cy", self.y) - (self.y - H // 2)
            self.draw_car(ex, ey, getattr(self, "ang", 0.0), "#1f2937", False, False)
            pr = 150 - exp_t
            if pr < 50:
                wr = 25 + pr * 4.0
                self.cv.create_oval(ex - wr, ey - wr, ex + wr, ey + wr, outline="#ffd000", width=4)
                for r_sz, col in ((80 - pr, "#ff2a2a"), (55 - pr * 0.8, "#ff8800"), (30 - pr * 0.6, "#ffffff")):
                    if r_sz > 3:
                        self.cv.create_oval(ex - r_sz, ey - r_sz, ex + r_sz, ey + r_sz, fill=col, outline="")
            for pt in getattr(self, "parts", getattr(self, "explosion_particles", [])):
                px, py = pt["x"] - (self.x - W // 2), pt["y"] - (self.y - H // 2)
                sz = pt.get("sz", pt.get("size", 8))
                self.cv.create_oval(px - sz, py - sz, px + sz, py + sz, fill=pt.get("c", pt.get("col", "#ff7b00")), outline="")
            self.cv.create_rectangle(W // 2 - 230, H // 2 - 50, W // 2 + 230, H // 2 + 50, fill="#111111", outline="#ff2a2a", width=3)
            if getattr(self, "player_died", False): self.cv.create_text(W // 2, H // 2 - 14, text="ВЫ ПОГИБЛИ", fill="#ff2a2a", font=("Arial", 28, "bold"))
            self.cv.create_text(W // 2, H // 2 + 22, text="Машина взорвалась после 5 столкновений", fill="#ffffff", font=("Arial", 13, "bold"))
        ft = getattr(self, "fire_t", 0)
        if ft > 0:
            fx = getattr(self, "cx", self.x) - (self.x - W // 2)
            fy = getattr(self, "cy", self.y) - (self.y - H // 2)
            for _ in range(4):
                ox, oy = random.randint(-12, 12), random.randint(-12, 12)
                self.cv.create_oval(fx + ox - 9, fy + oy - 9, fx + ox + 9, fy + oy + 9, fill=random.choice(["#ff2a2a", "#ff8800", "#ffd000", "#222222"]), outline="")
            sec_f = ft / 60.0
            self.cv.create_rectangle(W // 2 - 210, 108, W // 2 + 210, 144, fill="#111111", outline="#ff3b30", width=2)
            self.cv.create_text(W // 2, 126, text=f"ПОЖАР! ВЫПРЫГИВАЙТЕ (F): {sec_f:.1f} сек", fill="#ff3b30", font=("Arial", 14, "bold"))
        self.root.after(16, self.update)


if __name__ == "__main__":
    root = tk.Tk()
    CityGame(root)
    root.mainloop()
