import tkinter as tk
import random
import math
import os
import struct
import fcntl

WIDTH, HEIGHT = 850, 520
KEY_LEFT, KEY_RIGHT, KEY_SPACE, KEY_RESTART = {38, 113}, {40, 114}, {65}, {27, 36}

def get_trick_name(count):
    names = {
        1: "БОЧКА!",
        2: "ДВОЙНАЯ БОЧКА!",
        3: "ТРОЙНАЯ БОЧКА!",
        4: "ЧЕТВЕРНАЯ БОЧКА!",
        5: "МЕГА БОЧКА!"
    }
    return names.get(count, f"УЛЬТРА БОЧКА x{count}!")

class LinuxGamepad:
    """Чтение геймпада напрямую через стандартный интерфейс Linux /dev/input/js0."""
    def __init__(self):
        self.fd = None
        self.connected = False
        self.axes = {}
        self.buttons = set()
        self.just_pressed = set()
        self.scan_timer = 0
        self.try_connect()

    def try_connect(self):
        if self.connected:
            return
        for idx in range(4):
            path = f"/dev/input/js{idx}"
            if os.path.exists(path):
                try:
                    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                    flags = fcntl.fcntl(fd, fcntl.F_GETFL)
                    fcntl.fcntl(fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)
                    self.fd = fd
                    self.connected = True
                    self.axes.clear()
                    self.buttons.clear()
                    return
                except OSError:
                    pass

    def poll(self):
        self.just_pressed.clear()
        if not self.connected:
            self.scan_timer += 1
            if self.scan_timer >= 60:
                self.scan_timer = 0
                self.try_connect()
            return

        try:
            while True:
                data = os.read(self.fd, 8)
                if not data or len(data) < 8:
                    break
                _, value, ev_type, number = struct.unpack("IhBB", data)
                base_type = ev_type & ~0x80
                if base_type == 1:
                    if value == 1:
                        self.buttons.add(number)
                        self.just_pressed.add(number)
                    else:
                        self.buttons.discard(number)
                elif base_type == 2:
                    self.axes[number] = value / 32767.0
        except BlockingIOError:
            pass
        except OSError:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = None
            self.connected = False
            self.axes.clear()
            self.buttons.clear()

    def get_turn(self):
        if not self.connected:
            return 0.0
        # Ось 0 — левый стик по горизонтали (мёртвая зона 0.28 против дрифта)
        stick_x = self.axes.get(0, 0.0)
        if abs(stick_x) < 0.28:
            stick_x = 0.0
        else:
            sign = 1.0 if stick_x > 0 else -1.0
            stick_x = sign * ((abs(stick_x) - 0.28) / 0.72)

        # Ось 6 — стандартная крестовина D-Pad влево/вправо
        dpad_x = self.axes.get(6, 0.0)
        if abs(dpad_x) < 0.5:
            dpad_x = 0.0

        val = stick_x if abs(stick_x) >= abs(dpad_x) else dpad_x
        return max(-1.0, min(1.0, val))

    def is_thrust(self):
        if not self.connected:
            return False
        # Цифровые кнопки: A/Крестик (0), B/Круг (1), RB/R1 (5), цифровой RT/R2 (7)
        btn_thrust = bool(self.buttons & {0, 1, 5, 7})
        # Аналоговый правый курок RT / R2 (в отпущенном виде -1.0, при нажатии > -0.4)
        rt_axis_5 = self.axes.get(5, -1.0) > -0.4
        # На некоторых контроллерах RT висит на оси 4 (в покое -1.0 или 0.0, при нажатии > 0.25)
        rt_axis_4 = self.axes.get(4, -1.0) > 0.25
        return btn_thrust or rt_axis_5 or rt_axis_4

    def is_action_just_pressed(self):
        if not self.connected:
            return False
        return bool(self.just_pressed & {0, 1, 7, 9})


class TeslaGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Tesla Roadster: Угон с презентации (Клавиатура + Геймпад)")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#0a0a1a", highlightthickness=0)
        self.canvas.pack()

        self.gamepad = LinuxGamepad()
        self.pressed, self.timers = set(), {}
        self.root.bind("<KeyPress>", self.on_press)
        self.root.bind("<KeyRelease>", self.on_release)
        self.canvas.focus_set()

        self.tick = 0
        self.reset()
        self.loop()

    def on_press(self, e):
        c = e.keycode
        if c in self.timers:
            self.root.after_cancel(self.timers.pop(c))
        self.pressed.add(c)

        if self.state == "CUTSCENE" and c in (KEY_SPACE | {36}):
            self.state = "PLAYING"
            self.chaser_timer = 260
            return

        if self.game_over and c in KEY_RESTART:
            self.reset()

    def on_release(self, e):
        c = e.keycode
        if c in self.timers:
            self.root.after_cancel(self.timers[c])
        self.timers[c] = self.root.after(25, lambda: (self.pressed.discard(c), self.timers.pop(c, None)))

    def reset(self):
        self.px, self.alt, self.vx, self.vy = 0.0, 0.0, 0.0, 0.0
        self.angle, self.cum_roll = 0.0, 0.0

        self.state = "CUTSCENE"
        self.cutscene_timer = 0
        self.shutter_open = 0.0

        self.chaser_timer = 0
        self.chaser_x = 0.0

        self.air_rolls = 0
        self.pending_points = 0
        self.landed_text = ""
        self.landed_timer = 0

        self.score, self.speed, self.road_off, self.game_over = 0.0, 16.0, 0.0, False
        self.buildings = [self.new_building(True) for _ in range(34)]
        self.obstacles = [self.new_obs(950 + i * 280) for i in range(6)]

    def new_building(self, init=False):
        x = random.choice([-1, 1]) * random.uniform(430, 800)
        z = random.uniform(140, 1700) if init else random.uniform(1450, 1750)
        s = random.randint(24, 46)
        return {"x": x, "w": random.uniform(110, 180), "h": random.uniform(240, 560), "z": z, "c": f"#{s:02x}{s+6:02x}{s+35:02x}"}

    def new_obs(self, z):
        drone = random.random() < 0.30
        return {"x": random.choice([-150, 0, 150]), "y": random.uniform(85, 130) if drone else 0, "z": z, "drone": drone}

    def proj(self, x, y, z):
        sc = 310.0 / max(10.0, z)
        return WIDTH / 2 + x * sc, HEIGHT * 0.34 + (155.0 - y) * sc, sc

    def rot(self, pts, cx, cy, rad):
        ca, sa = math.cos(rad), math.sin(rad)
        res = []
        for x, y in pts:
            res.extend([cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca])
        return res

    def update(self):
        self.tick += 1
        self.gamepad.poll()

        if self.gamepad.is_action_just_pressed():
            if self.state == "CUTSCENE":
                self.state = "PLAYING"
                self.chaser_timer = 260
                return
            elif self.game_over:
                self.reset()
                return

        if self.state == "CUTSCENE":
            self.cutscene_timer += 1
            if 75 < self.cutscene_timer <= 145:
                self.shutter_open = min(1.0, self.shutter_open + 0.016)
            if self.cutscene_timer >= 245:
                self.state = "PLAYING"
                self.chaser_timer = 260
            return

        if self.game_over:
            return

        self.speed += 0.004
        self.score += self.speed * 0.12
        self.road_off = (self.road_off + self.speed) % 120
        if self.landed_timer > 0:
            self.landed_timer -= 1

        if self.chaser_timer > 0:
            self.chaser_timer -= 1
            self.chaser_x += (self.px - self.chaser_x) * 0.08
        elif random.random() < 0.003:
            self.chaser_timer = 170

        kb_turn = float(int(bool(self.pressed & KEY_RIGHT)) - int(bool(self.pressed & KEY_LEFT)))
        gp_turn = self.gamepad.get_turn()
        turn = gp_turn if abs(gp_turn) > 0.05 else kb_turn

        thrust = bool(self.pressed & KEY_SPACE) or self.gamepad.is_thrust()
        self.current_thrust = thrust
        in_air = self.alt > 0.5

        if in_air:
            if abs(turn) > 0.05:
                da = turn * 9.5
                self.angle = (self.angle + da) % 360.0
                self.cum_roll += da

                if self.cum_roll >= 350.0:
                    self.air_rolls += 1
                    self.pending_points += 150 * self.air_rolls
                    self.cum_roll = max(0.0, self.cum_roll - 360.0)
                elif self.cum_roll <= -350.0:
                    self.air_rolls += 1
                    self.pending_points += 150 * self.air_rolls
                    self.cum_roll = min(0.0, self.cum_roll + 360.0)
            else:
                self.cum_roll = 0.0

            rad = math.radians(self.angle)
            if thrust:
                self.vx += math.sin(rad) * 1.05
                self.vy += math.cos(rad) * 1.05
            self.vy -= 0.52
            self.vx *= 0.94
            self.vy *= 0.95
        else:
            self.cum_roll = 0.0
            self.vx = turn * 9.5
            na = ((self.angle + 180.0) % 360.0) - 180.0
            self.angle = (na + (turn * 18.0 - na) * 0.25) % 360.0
            if thrust:
                self.vx += math.sin(math.radians(self.angle)) * 3.5
                self.vy = 6.5

        self.px = max(-225.0, min(225.0, self.px + self.vx))
        self.alt = max(0.0, min(175.0, self.alt + self.vy))

        if self.alt <= 0.0:
            self.alt = 0.0
            self.vy = 0.0
            if self.air_rolls > 0:
                self.score += self.pending_points
                self.landed_text = f"ПРИЗЕМЛЕНИЕ! {get_trick_name(self.air_rolls)} +{self.pending_points}"
                self.landed_timer = 65
                self.air_rolls = 0
                self.pending_points = 0
                self.cum_roll = 0.0
        elif self.alt >= 175.0:
            self.alt = 175.0
            if self.vy > 0:
                self.vy = 0.0

        for i, b in enumerate(self.buildings):
            b["z"] -= self.speed
            if b["z"] <= 30:
                self.buildings[i] = self.new_building()
        self.buildings.sort(key=lambda b: b["z"], reverse=True)

        for i, o in enumerate(self.obstacles):
            rel_speed = self.speed * 0.72 if not o["drone"] else self.speed
            o["z"] -= rel_speed
            if o["z"] <= 40:
                self.obstacles[i] = self.new_obs(max(1450, max(x["z"] for x in self.obstacles) + 270))
            if 220 < o["z"] < 260 and abs(self.px - o["x"]) < 66:
                if not o["drone"] and self.alt < 45:
                    self.game_over = True
                elif o["drone"] and not (self.alt > 0.5 and abs(turn) > 0.1) and abs(self.alt - o["y"]) < 36:
                    self.game_over = True
        self.obstacles.sort(key=lambda o: o["z"], reverse=True)

    def draw_presentation_cutscene(self):
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#080b16", outline="")
        self.canvas.create_polygon(180, 0, 230, 0, 420, 420, 260, 420, fill="#0e172b", outline="")
        self.canvas.create_polygon(620, 0, 670, 0, 620, 420, 460, 420, fill="#0e172b", outline="")
        self.canvas.create_rectangle(0, 410, WIDTH, HEIGHT, fill="#121624", outline="#00ffff", width=2)

        bx1, by1, bx2, by2 = 340, 150, 720, 410
        self.canvas.create_rectangle(bx1 - 14, by1 - 36, bx2 + 14, by2, fill="#1a2033", outline="#3a4a6b", width=3)
        self.canvas.create_text((bx1 + bx2) / 2, by1 - 18, text="T E S L A   R O A D S T E R   P R E M I E R E", fill="#ff2a3c", font=("Arial", 11, "bold"))

        self.canvas.create_rectangle(bx1, by1, bx2, by2, fill="#070912", outline="#222a40")
        self.canvas.create_oval(bx1 + 45, by2 - 48, bx2 - 45, by2 - 8, fill="#0f1526", outline="#00ffff", width=2)
        self.canvas.create_line(bx1 + 110, by2 - 25, bx1 + 80, by2 + 15, fill="#252a38", width=8)
        self.canvas.create_line(bx2 - 110, by2 - 25, bx2 - 80, by2 + 15, fill="#252a38", width=8)
        if self.shutter_open > 0.65:
            self.canvas.create_text((bx1 + bx2) / 2, (by1 + by2) / 2 + 15, text="[ ПОДИУМ ПУСТ — МАШИНА УГНАНА! ]", fill="#ff3355", font=("Arial", 12, "bold"))

        full_h = by2 - by1
        cur_h = full_h * (1.0 - self.shutter_open)
        if cur_h > 4:
            self.canvas.create_rectangle(bx1, by1, bx2, by1 + cur_h, fill="#252d42", outline="#556688", width=2)
            y_slat = by1 + 12
            while y_slat < by1 + cur_h - 4:
                self.canvas.create_line(bx1 + 3, y_slat, bx2 - 3, y_slat, fill="#161b29", width=2)
                y_slat += 14
            self.canvas.create_text((bx1 + bx2) / 2, by1 + cur_h / 2, text="TESLA", fill="#8899bb", font=("Arial", 20, "bold"))

        ex, ey = 215, 425
        shocked = self.shutter_open > 0.75
        self.canvas.create_oval(ex - 28, ey - 5, ex + 28, ey + 7, fill="#04050a", outline="")
        self.canvas.create_line(ex - 8, ey - 48, ex - 10, ey, fill="#182032", width=9)
        self.canvas.create_line(ex + 8, ey - 48, ex + 10, ey, fill="#182032", width=9)

        self.canvas.create_polygon(
            ex - 22, ey - 98, ex + 22, ey - 98,
            ex + 18, ey - 46, ex - 18, ey - 46,
            fill="#141824", outline="#3a4a6b", width=2
        )
        self.canvas.create_text(ex, ey - 74, text="T", fill="#ff2a3c", font=("Arial", 10, "bold"))

        if not shocked:
            self.canvas.create_line(ex - 20, ey - 92, ex - 28, ey - 55, fill="#141824", width=7)
            self.canvas.create_line(ex + 20, ey - 92, ex + 46, ey - 76, fill="#141824", width=7)
            self.canvas.create_rectangle(ex + 44, ey - 86, ex + 56, ey - 70, fill="#222a3a", outline="#00ffff")
            self.canvas.create_oval(ex + 47, ey - 83, ex + 53, ey - 77, fill="#00ffff", outline="")
        else:
            self.canvas.create_line(ex - 20, ey - 92, ex - 34, ey - 115, ex - 16, ey - 130, fill="#141824", width=7)
            self.canvas.create_line(ex + 20, ey - 92, ex + 42, ey - 106, fill="#141824", width=7)
            alarm_c = "#ff1e32" if (self.tick // 4) % 2 == 0 else "#ffdd55"
            self.canvas.create_rectangle(ex + 38, ey - 118, ex + 50, ey - 98, fill="#1f2433", outline=alarm_c, width=2)
            self.canvas.create_line(ex + 44, ey - 118, ex + 44, ey - 130, fill="#8899bb", width=2)

        self.canvas.create_oval(ex - 17, ey - 134, ex + 17, ey - 98, fill="#f0be9d", outline="#c99372", width=2)
        self.canvas.create_polygon(
            ex - 18, ey - 120, ex - 17, ey - 138, ex + 3, ey - 142,
            ex + 18, ey - 134, ex + 17, ey - 118, ex + 8, ey - 127, ex - 10, ey - 127,
            fill="#2b1e16", outline=""
        )

        self.canvas.create_oval(ex - 9, ey - 121, ex - 4, ey - 116, fill="#111111")
        self.canvas.create_oval(ex + 4, ey - 121, ex + 9, ey - 116, fill="#111111")
        if not shocked:
            self.canvas.create_arc(ex - 9, ey - 115, ex + 9, ey - 104, start=190, extent=160, style=tk.ARC, outline="#8c4a3a", width=2)
        else:
            self.canvas.create_oval(ex - 6, ey - 112, ex + 6, ey - 102, fill="#551a1a", outline="#8c4a3a", width=2)

        if self.cutscene_timer <= 75:
            speaker, text_msg, border_c = "ИЛОН МАСК:", "«Дамы и господа! Представляю новый Tesla Roadster!»", "#00ffff"
        elif not shocked:
            speaker, text_msg, border_c = "ИЛОН МАСК:", "«Открываем жалюзи...»", "#00ffff"
        else:
            speaker, text_msg, border_c = "ИЛОН МАСК (ТРЕВОГА!):", "«ЧТО?! ОН ПУСТОЙ! КТО-ТО УГНАЛ ROADSTER! ПОЛИЦИЯ, В ПОГОНЮ!»", "#ff2a3c"

        self.canvas.create_rectangle(60, 32, WIDTH - 60, 102, fill="#0e1528", outline=border_c, width=2)
        self.canvas.create_text(82, 54, anchor="w", text=speaker, fill=border_c, font=("Arial", 12, "bold"))
        self.canvas.create_text(82, 80, anchor="w", text=text_msg, fill="#ffffff", font=("Arial", 12, "bold"))

        if shocked and (self.tick // 5) % 2 == 0:
            self.canvas.create_rectangle(4, 4, WIDTH - 4, HEIGHT - 4, outline="#ff1e32", width=6)

        skip_hint = "ПРОБЕЛ или Кнопка A (Крестик) на геймпаде — начать побег"
        self.canvas.create_text(WIDTH / 2, HEIGHT - 18, text=skip_hint, fill="#8899bb", font=("Arial", 10))

    def draw_police_car(self, sx, sy, sc):
        self.canvas.create_oval(sx - 68*sc, sy + 4*sc, sx + 68*sc, sy + 20*sc, fill="#06060e", outline="")
        self.canvas.create_rectangle(sx - 60*sc, sy - 4*sc, sx - 40*sc, sy + 16*sc, fill="#101014", outline="#3a3a45")
        self.canvas.create_rectangle(sx + 40*sc, sy - 4*sc, sx + 60*sc, sy + 16*sc, fill="#101014", outline="#3a3a45")

        self.canvas.create_polygon(
            sx - 38*sc, sy - 14*sc,
            sx - 25*sc, sy - 32*sc,
            sx + 25*sc, sy - 32*sc,
            sx + 38*sc, sy - 14*sc,
            fill="#141c2e", outline="#5577aa"
        )

        blink = (self.tick // 5) % 2 == 0
        c_left = "#ff1e32" if blink else "#1e64ff"
        c_right = "#1e64ff" if blink else "#ff1e32"
        self.canvas.create_rectangle(sx - 22*sc, sy - 37*sc, sx - 2*sc, sy - 32*sc, fill=c_left, outline="#ffffff")
        self.canvas.create_rectangle(sx + 2*sc, sy - 37*sc, sx + 22*sc, sy - 32*sc, fill=c_right, outline="#ffffff")

        self.canvas.create_polygon(
            sx - 64*sc, sy - 4*sc,
            sx - 48*sc, sy - 16*sc,
            sx + 48*sc, sy - 16*sc,
            sx + 64*sc, sy - 4*sc,
            sx + 60*sc, sy + 8*sc,
            sx - 60*sc, sy + 8*sc,
            fill="#1b1e28", outline="#8899bb"
        )
        self.canvas.create_polygon(
            sx - 36*sc, sy - 14*sc,
            sx + 36*sc, sy - 14*sc,
            sx + 42*sc, sy + 4*sc,
            sx - 42*sc, sy + 4*sc,
            fill="#e6ecf5", outline=""
        )

        self.canvas.create_rectangle(sx - 44*sc, sy - 20*sc, sx + 44*sc, sy - 17*sc, fill="#0e1016", outline="#445577")
        self.canvas.create_rectangle(sx - 58*sc, sy - 6*sc, sx - 36*sc, sy - 1*sc, fill="#ff2233", outline="")
        self.canvas.create_rectangle(sx + 36*sc, sy - 6*sc, sx + 58*sc, sy - 1*sc, fill="#ff2233", outline="")

    def draw_patrol_drone(self, sx, sy, gy, sc):
        self.canvas.create_oval(sx - 52*sc, gy - 5*sc, sx + 52*sc, gy + 5*sc, fill="#080812", outline="")

        if sc > 0.25:
            self.canvas.create_polygon(
                sx - 8*sc, sy,
                sx + 8*sc, sy,
                sx + 34*sc, gy,
                sx - 34*sc, gy,
                fill="#260b14", outline=""
            )

        self.canvas.create_line(sx - 56*sc, sy - 18*sc, sx + 56*sc, sy - 10*sc, fill="#4b556e", width=max(1, int(3*sc)))
        self.canvas.create_line(sx + 56*sc, sy - 18*sc, sx - 56*sc, sy - 10*sc, fill="#4b556e", width=max(1, int(3*sc)))

        blade_w = (22 if self.tick % 2 == 0 else 12) * sc
        for rx, ry in [(-56, -18), (56, -18), (-44, -10), (44, -10)]:
            self.canvas.create_oval(
                sx + rx*sc - blade_w, sy + ry*sc - 3*sc,
                sx + rx*sc + blade_w, sy + ry*sc + 3*sc,
                fill="#88ccff", outline="#00ffff"
            )

        self.canvas.create_line(sx - 18*sc, sy - 4*sc, sx - 24*sc, sy + 8*sc, fill="#667799", width=max(1, int(2*sc)))
        self.canvas.create_line(sx + 18*sc, sy - 4*sc, sx + 24*sc, sy + 8*sc, fill="#667799", width=max(1, int(2*sc)))
        self.canvas.create_polygon(
            sx - 28*sc, sy - 14*sc,
            sx - 16*sc, sy - 24*sc,
            sx + 16*sc, sy - 24*sc,
            sx + 28*sc, sy - 14*sc,
            sx + 22*sc, sy - 2*sc,
            sx - 22*sc, sy - 2*sc,
            fill="#232838", outline="#ff3355", width=max(1, int(2*sc))
        )

        self.canvas.create_oval(sx - 8*sc, sy - 17*sc, sx + 8*sc, sy - 5*sc, fill="#ff1a3c", outline="#ffffff")

    def draw_tesla(self):
        x, gy, _ = self.proj(self.px, 0, 240)
        _, y, _ = self.proj(self.px, self.alt, 240)
        sh = max(0.45, 1.0 - self.alt / 280.0)
        self.canvas.create_oval(x - 76*sh, gy - 15*sh + 18, x + 76*sh, gy + 15*sh + 18, fill="#05050d", outline="#005566", width=2)

        rad = math.radians(self.angle)
        air = self.alt > 0.5
        thrust = getattr(self, "current_thrust", False) and not self.game_over

        if air or thrust:
            self.canvas.create_line(*self.rot([(x-64, y+15), (x-24, y+17)], x, y, rad), fill="#00ffff", width=4)
            self.canvas.create_line(*self.rot([(x+24, y+17), (x+64, y+15)], x, y, rad), fill="#00ffff", width=4)
            if thrust:
                for ox in (-44, 44):
                    fl = random.randint(20, 34)
                    self.canvas.create_polygon(*self.rot([(x+ox-9, y+14), (x+ox+9, y+14), (x+ox, y+14+fl)], x, y, rad), fill="#00bbff", outline="#ffffff")
        else:
            for wx1, wx2, rx1, rx2 in [(-66, -44, -62, -48), (44, 66, 48, 62)]:
                self.canvas.create_polygon(*self.rot([(x+wx1, y+6), (x+wx2, y+6), (x+wx2, y+24), (x+wx1, y+24)], x, y, rad), fill="#121216", outline="#383842", width=2)
                self.canvas.create_polygon(*self.rot([(x+rx1, y+11), (x+rx2, y+11), (x+rx2, y+19), (x+rx1, y+19)], x, y, rad), fill="#2a2d38", outline="#ff2a3c")

        self.canvas.create_polygon(*self.rot([(x-54, y-9), (x-65, y-12), (x-63, y-6), (x-51, y-5)], x, y, rad), fill="#b80d1e", outline="#ff6677")
        self.canvas.create_polygon(*self.rot([(x+54, y-9), (x+65, y-12), (x+63, y-6), (x+51, y-5)], x, y, rad), fill="#b80d1e", outline="#ff6677")
        self.canvas.create_polygon(*self.rot([(x-42, y-5), (x-27, y-24), (x+27, y-24), (x+42, y-5)], x, y, rad), fill="#121a2e", outline="#c8102e", width=2)
        self.canvas.create_polygon(*self.rot([(x-36, y-6), (x-24, y-21), (x+24, y-21), (x+36, y-6)], x, y, rad), fill="#1c2a48", outline="#446699")
        self.canvas.create_polygon(*self.rot([(x-16, y-19), (x-6, y-19), (x-18, y-7), (x-26, y-7)], x, y, rad), fill="#3b5988")

        self.canvas.create_polygon(*self.rot([(x-72, y+3), (x-56, y-8), (x-38, y-6), (x+38, y-6), (x+56, y-8), (x+72, y+3), (x+68, y+11), (x-68, y+11)], x, y, rad), fill="#e3192d", outline="#ff6b7a", width=2)
        sy = -11 if (air or thrust) else -8
        self.canvas.create_polygon(*self.rot([(x-46, y+sy), (x+46, y+sy), (x+42, y+sy+3), (x-42, y+sy+3)], x, y, rad), fill="#1a1a24", outline="#ff3344")
        self.canvas.create_polygon(*self.rot([(x-66, y+10), (x+66, y+10), (x+58, y+18), (x-58, y+18)], x, y, rad), fill="#181922", outline="#3a3d4d")

        self.canvas.create_polygon(*self.rot([(x-65, y+2), (x-36, y+3), (x-38, y+7), (x-62, y+6)], x, y, rad), fill="#ff1a1a", outline="#ff9999")
        self.canvas.create_polygon(*self.rot([(x+36, y+3), (x+65, y+2), (x+62, y+6), (x+38, y+7)], x, y, rad), fill="#ff1a1a", outline="#ff9999")
        self.canvas.create_line(*self.rot([(x-36, y+5), (x+36, y+5)], x, y, rad), fill="#ff3333", width=2)
        bx, by = self.rot([(x, y+1)], x, y, rad)
        self.canvas.create_text(bx, by, text="T E S L A", fill="#ffffff", font=("Arial", 6, "bold"), angle=-self.angle)

    def draw(self):
        self.canvas.delete("all")

        if self.state == "CUTSCENE":
            self.draw_presentation_cutscene()
            return

        hy = HEIGHT * 0.34
        self.canvas.create_rectangle(0, 0, WIDTH, hy, fill="#080818", outline="")
        self.canvas.create_rectangle(0, hy, WIDTH, HEIGHT, fill="#0d0d1f", outline="")

        xlf, yf, _ = self.proj(-280, 0, 1700)
        xrf, _, _ = self.proj(280, 0, 1700)
        xln, yn, _ = self.proj(-280, 0, 140)
        xrn, _, _ = self.proj(280, 0, 140)
        self.canvas.create_polygon(xlf, yf, xrf, yf, xrn, yn, xln, yn, fill="#1a1a28")
        self.canvas.create_line(xlf, yf, xln, yn, fill="#00ffff", width=3)
        self.canvas.create_line(xrf, yf, xrn, yn, fill="#00ffff", width=3)

        for ld in (-75, 75):
            z = 1680 - self.road_off
            while z > 150:
                self.canvas.create_line(*self.proj(ld, 0, z)[:2], *self.proj(ld, 0, max(150, z-55))[:2], fill="#8899bb", width=2)
                z -= 120

        for b in self.buildings:
            x1, y2, sc = self.proj(b["x"] - b["w"]/2, 0, b["z"])
            x2, y1, _ = self.proj(b["x"] + b["w"]/2, b["h"], b["z"])
            if 0 <= x2 and x1 <= WIDTH:
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=b["c"], outline="#3a4570")

        for o in self.obstacles:
            sx, sy, sc = self.proj(o["x"], o["y"], o["z"])
            if not o["drone"]:
                self.draw_police_car(sx, sy, sc)
            else:
                _, gy, _ = self.proj(o["x"], 0, o["z"])
                self.draw_patrol_drone(sx, sy, gy, sc)

        self.draw_tesla()

        if self.chaser_timer > 0 and not self.game_over:
            cx, cy, csc = self.proj(self.chaser_x, 0, 165)
            self.draw_police_car(cx, cy, csc)
            flash_c = "#ff1e32" if (self.tick // 5) % 2 == 0 else "#1e64ff"
            self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, outline=flash_c, width=6)
            self.canvas.create_text(WIDTH/2, HEIGHT - 18, text="ВЫ УГНАЛИ ROADSTER! ПОЛИЦИЯ НА ХВОСТЕ — ВЗЛЕТАЙ!", fill=flash_c, font=("Arial", 11, "bold"))

        deg = int(((self.angle + 180.0) % 360.0) - 180.0)
        self.canvas.create_text(20, 22, anchor="w", text=f"Счёт: {int(self.score)}", fill="#ffffff", font=("Arial", 18, "bold"))
        self.canvas.create_text(20, 48, anchor="w", text=f"ПОЛЁТ | КРЕН: {deg}°" if self.alt > 0.5 else "ПОГОНЯ | ГОТОВ К ВЗЛЁТУ", fill="#00ffff" if self.alt > 0.5 else "#ff5566", font=("Arial", 13, "bold"))
        self.canvas.create_text(20, 72, anchor="w", text="A/D или Стик — руль и бочка | ПРОБЕЛ / A / RT — тяга", fill="#b4b4c8", font=("Arial", 11))

        gp_text = "ГЕЙМПАД: ПОДКЛЮЧЁН" if self.gamepad.connected else "ГЕЙМПАД: ПОДКЛЮЧИТЕ (ИЛИ КЛАВИАТУРА)"
        gp_color = "#44ff88" if self.gamepad.connected else "#778899"
        self.canvas.create_text(WIDTH - 20, 22, anchor="e", text=gp_text, fill=gp_color, font=("Arial", 10, "bold"))

        if self.alt > 0.5 and self.air_rolls > 0:
            trick_title = get_trick_name(self.air_rolls)
            self.canvas.create_rectangle(WIDTH/2 - 175, 14, WIDTH/2 + 175, 68, fill="#0b1528", outline="#00ffff", width=2)
            self.canvas.create_text(WIDTH/2, 31, text=trick_title, fill="#00ffff", font=("Arial", 15, "bold"))
            self.canvas.create_text(WIDTH/2, 53, text=f"Приземлись для получения: +{self.pending_points}", fill="#ffdd55", font=("Arial", 11, "bold"))
        elif self.landed_timer > 0:
            self.canvas.create_rectangle(WIDTH/2 - 210, 14, WIDTH/2 + 210, 56, fill="#0b2818", outline="#44ff88", width=2)
            self.canvas.create_text(WIDTH/2, 35, text=self.landed_text, fill="#55ff99", font=("Arial", 13, "bold"))

        if self.game_over:
            self.canvas.create_rectangle(WIDTH/2-220, HEIGHT/2-90, WIDTH/2+220, HEIGHT/2+90, fill="#080814", outline="#e61928", width=3)
            self.canvas.create_text(WIDTH/2, HEIGHT/2-35, text="АВАРИЯ!", fill="#e61928", font=("Arial", 32, "bold"))
            self.canvas.create_text(WIDTH/2, HEIGHT/2+15, text=f"Ваш счёт: {int(self.score)}", fill="#ffffff", font=("Arial", 16, "bold"))
            self.canvas.create_text(WIDTH/2, HEIGHT/2+50, text="R / Enter / Кнопка A (Крестик) для рестарта", fill="#00ffff", font=("Arial", 11))

    def loop(self):
        self.update()
        self.draw()
        self.root.after(16, self.loop)

if __name__ == "__main__":
    root = tk.Tk()
    TeslaGame(root)
    root.mainloop()
