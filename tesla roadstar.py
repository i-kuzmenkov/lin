import tkinter as tk
import random
import math

WIDTH = 850
HEIGHT = 520

class TeslaRoadAndFlightGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Tesla Roadster: Шоссе, Полёт и Бочка")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#0a0a1a", highlightthickness=0)
        self.canvas.pack()

        self.keys = set()
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)

        self.reset_game()
        self.game_loop()

    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys.add(key)

        if self.game_over and key in ("r", "return"):
            self.reset_game()
            return

        if not self.game_over and key in ("e", "shift_l", "shift_r", "cyrillic_u"):
            self.trigger_barrel_roll()

    def on_key_release(self, event):
        key = event.keysym.lower()
        if key in self.keys:
            self.keys.remove(key)

    def trigger_barrel_roll(self):
        if self.roll_timer == 0 and self.roll_cooldown == 0:
            self.roll_timer = 24
            self.roll_cooldown = 45
            self.roll_dir = -1 if ("a" in self.keys or "left" in self.keys) else 1
            self.score += 150
            self.bonus_text_timer = 35

    def reset_game(self):
        self.player_x = 0.0
        self.altitude = 0.0
        self.vertical_vel = 0.0

        self.roll_timer = 0
        self.roll_cooldown = 0
        self.roll_dir = 1
        self.bonus_text_timer = 0

        self.score = 0.0
        self.speed = 16.0
        self.road_offset = 0.0
        self.game_over = False

        self.buildings = []
        for _ in range(36):
            self.buildings.append(self.create_building(initial=True))

        self.obstacles = []
        for i in range(6):
            self.obstacles.append(self.create_obstacle(z=650 + i * 260))

    def create_building(self, initial=False):
        side = random.choice([-1, 1])
        x = side * random.uniform(430, 820)
        w = random.uniform(110, 180)
        h = random.uniform(240, 560)
        z = random.uniform(140, 1700) if initial else random.uniform(1450, 1750)
        shade = random.randint(24, 46)
        color = f"#{shade:02x}{shade + 6:02x}{shade + 35:02x}"
        return {"x": x, "w": w, "h": h, "z": z, "color": color}

    def create_obstacle(self, z):
        lane_x = random.choice([-150, 0, 150])
        is_drone = random.random() < 0.25
        obs_y = random.uniform(85, 130) if is_drone else 0
        return {
            "x": lane_x,
            "y": obs_y,
            "z": z,
            "type": "drone" if is_drone else "barrier"
        }

    def project(self, x, y, z):
        fov = 310.0
        scale = fov / max(10.0, z)
        # Подняли горизонт и дорогу выше к центру окна (на земле машина на y ≈ 380)
        horizon_y = HEIGHT * 0.34
        sx = WIDTH / 2 + x * scale
        sy = horizon_y + (155.0 - y) * scale
        return sx, sy, scale

    def update(self):
        if self.game_over:
            return

        self.speed += 0.004
        self.score += self.speed * 0.12
        self.road_offset = (self.road_offset + self.speed) % 120

        if self.roll_timer > 0:
            self.roll_timer -= 1
        if self.roll_cooldown > 0:
            self.roll_cooldown -= 1
        if self.bonus_text_timer > 0:
            self.bonus_text_timer -= 1

        move_x = ("d" in self.keys or "right" in self.keys) - ("a" in self.keys or "left" in self.keys)
        if self.roll_timer > 0:
            self.player_x += self.roll_dir * 7.5
        else:
            self.player_x += move_x * 9.5
        self.player_x = max(-220.0, min(220.0, self.player_x))

        flying = "space" in self.keys
        if flying:
            self.vertical_vel += 0.85
        else:
            self.vertical_vel -= 0.65

        self.vertical_vel = max(-11.0, min(11.0, self.vertical_vel))
        self.altitude += self.vertical_vel

        if self.altitude <= 0.0:
            self.altitude = 0.0
            self.vertical_vel = 0.0
        elif self.altitude > 160.0:
            self.altitude = 160.0
            self.vertical_vel = 0.0

        for i, b in enumerate(self.buildings):
            b["z"] -= self.speed
            if b["z"] <= 30:
                self.buildings[i] = self.create_building(initial=False)
        self.buildings.sort(key=lambda item: item["z"], reverse=True)

        for i, obs in enumerate(self.obstacles):
            obs["z"] -= self.speed
            if obs["z"] <= 40:
                max_z = max(o["z"] for o in self.obstacles)
                self.obstacles[i] = self.create_obstacle(z=max(1450, max_z + 250))

            if 220 < obs["z"] < 260:
                dx = abs(self.player_x - obs["x"])
                if obs["type"] == "barrier":
                    if dx < 68 and self.altitude < 45:
                        self.game_over = True
                else:
                    if self.roll_timer == 0 and dx < 65 and abs(self.altitude - obs["y"]) < 36:
                        self.game_over = True

        self.obstacles.sort(key=lambda item: item["z"], reverse=True)

    def draw_road(self):
        horizon_y = HEIGHT * 0.34
        self.canvas.create_rectangle(0, 0, WIDTH, horizon_y, fill="#080818", outline="")
        self.canvas.create_rectangle(0, horizon_y, WIDTH, HEIGHT, fill="#0d0d1f", outline="")

        x_left_far, y_far, _ = self.project(-280, 0, 1700)
        x_right_far, _, _ = self.project(280, 0, 1700)
        x_left_near, y_near, _ = self.project(-280, 0, 140)
        x_right_near, _, _ = self.project(280, 0, 140)

        self.canvas.create_polygon(
            x_left_far, y_far,
            x_right_far, y_far,
            x_right_near, y_near,
            x_left_near, y_near,
            fill="#1a1a28", outline=""
        )

        self.canvas.create_line(x_left_far, y_far, x_left_near, y_near, fill="#00ffff", width=3)
        self.canvas.create_line(x_right_far, y_far, x_right_near, y_near, fill="#00ffff", width=3)

        for lane_div in (-75, 75):
            z = 1680 - self.road_offset
            while z > 150:
                z1 = z
                z2 = max(150, z - 55)
                sx1, sy1, _ = self.project(lane_div, 0, z1)
                sx2, sy2, _ = self.project(lane_div, 0, z2)
                self.canvas.create_line(sx1, sy1, sx2, sy2, fill="#8899bb", width=2)
                z -= 120

    def draw_obstacles(self):
        for obs in self.obstacles:
            sx, sy, scale = self.project(obs["x"], obs["y"], obs["z"])
            if obs["type"] == "barrier":
                w = 85 * scale
                h = 42 * scale
                self.canvas.create_rectangle(sx - w / 2, sy - h, sx + w / 2, sy, fill="#d92626", outline="#ffffff", width=max(1, int(2 * scale)))
                self.canvas.create_line(sx - w / 2, sy - h / 2, sx + w / 2, sy - h / 2, fill="#ffffff", width=max(1, int(3 * scale)))
            else:
                _, ground_y, _ = self.project(obs["x"], 0, obs["z"])
                sw = 55 * scale
                self.canvas.create_oval(sx - sw, ground_y - 6 * scale, sx + sw, ground_y + 6 * scale, fill="#090912", outline="")

                dw = 75 * scale
                dh = 22 * scale
                self.canvas.create_oval(sx - dw / 2, sy - dh, sx + dw / 2, sy, fill="#33394d", outline="#ff3355", width=2)
                self.canvas.create_oval(sx - 10 * scale, sy - dh * 0.7, sx + 10 * scale, sy - dh * 0.2, fill="#ff3355", outline="")

    def rotate_points(self, points, cx, cy, angle_rad):
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        rotated = []
        for px, py in points:
            dx = px - cx
            dy = py - cy
            rx = cx + dx * cos_a - dy * sin_a
            ry = cy + dx * sin_a + dy * cos_a
            rotated.extend([rx, ry])
        return rotated

    def draw_tesla(self):
        # Глубина car_z = 240 ставит машину ровно на y = 377 px (всегда по центру нижней половины окна!)
        car_z = 240
        sx, ground_y, _ = self.project(self.player_x, 0, car_z)

        # Тень на асфальте под машиной
        shadow_shrink = max(0.45, 1.0 - self.altitude / 280.0)
        sw = 68 * shadow_shrink
        sh = 14 * shadow_shrink
        self.canvas.create_oval(sx - sw, ground_y - sh + 16, sx + sw, ground_y + sh + 16, fill="#05050d", outline="#006677", width=2)

        _, y, _ = self.project(self.player_x, self.altitude, car_z)
        x = sx

        angle = 0.0
        if self.roll_timer > 0:
            progress = (24 - self.roll_timer) / 24.0
            angle = progress * 2 * math.pi * self.roll_dir
            self.canvas.create_oval(x - 80, y - 50, x + 80, y + 50, outline="#00ffff", width=2, dash=(6, 4))

        flying = self.altitude > 2.0
        thrusting = "space" in self.keys and not self.game_over

        if flying or thrusting:
            neon_pts = self.rotate_points([(x - 66, y + 14), (x + 66, y + 14)], x, y, angle)
            self.canvas.create_line(*neon_pts, fill="#00ffff", width=4)
            if thrusting:
                r = random.randint(7, 13)
                tl = self.rotate_points([(x - 40, y + 18)], x, y, angle)
                tr = self.rotate_points([(x + 40, y + 18)], x, y, angle)
                self.canvas.create_oval(tl[0] - r, tl[1] - r, tl[0] + r, tl[1] + r, fill="#00ffff", outline="")
                self.canvas.create_oval(tr[0] - r, tr[1] - r, tr[0] + r, tr[1] + r, fill="#00ffff", outline="")
        else:
            # Колёса машины на дороге
            wl = self.rotate_points([(x - 58, y + 8), (x - 38, y + 8), (x - 38, y + 22), (x - 58, y + 22)], x, y, angle)
            wr = self.rotate_points([(x + 38, y + 8), (x + 58, y + 8), (x + 58, y + 22), (x + 38, y + 22)], x, y, angle)
            self.canvas.create_polygon(*wl, fill="#111111", outline="#666666", width=2)
            self.canvas.create_polygon(*wr, fill="#111111", outline="#666666", width=2)

        # Стеклянная кабина
        cabin_pts = self.rotate_points([
            (x - 34, y - 4),
            (x - 20, y - 22),
            (x + 20, y - 22),
            (x + 34, y - 4)
        ], x, y, angle)
        self.canvas.create_polygon(*cabin_pts, fill="#1e2b4a", outline="#6699cc", width=2)

        # Красный кузов Tesla Roadster
        body_pts = self.rotate_points([
            (x - 66, y + 4),
            (x - 48, y - 7),
            (x + 48, y - 7),
            (x + 66, y + 4),
            (x + 60, y + 15),
            (x - 60, y + 15)
        ], x, y, angle)
        self.canvas.create_polygon(*body_pts, fill="#ff1e32", outline="#ff7788", width=2)

        # Задний стоп-сигнал
        tail_pts = self.rotate_points([
            (x - 50, y + 3),
            (x + 50, y + 3),
            (x + 50, y + 8),
            (x - 50, y + 8)
        ], x, y, angle)
        self.canvas.create_polygon(*tail_pts, fill="#ff4444", outline="")

        if self.bonus_text_timer > 0:
            self.canvas.create_text(x, y - 48, text="БОЧКА! +150", fill="#00ffff", font=("Arial", 15, "bold"))

    def draw(self):
        self.canvas.delete("all")
        self.draw_road()

        for b in self.buildings:
            x1, y2, scale = self.project(b["x"] - b["w"] / 2, 0, b["z"])
            x2, y1, _ = self.project(b["x"] + b["w"] / 2, b["h"], b["z"])
            if x2 < 0 or x1 > WIDTH:
                continue
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=b["color"], outline="#3a4570")

            if b["z"] < 900 and (x2 - x1) > 22:
                win_w = max(2, int(6 * scale))
                win_h = max(3, int(9 * scale))
                step_x = max(7, int(18 * scale))
                step_y = max(9, int(24 * scale))
                wy = int(y1 + step_y)
                while wy < y2 - step_y:
                    wx = int(x1 + step_x // 2)
                    while wx < x2 - win_w:
                        if (wx + wy) % 3 != 0:
                            self.canvas.create_rectangle(wx, wy, wx + win_w, wy + win_h, fill="#ffdc78", outline="")
                        wx += step_x
                    wy += step_y

        self.draw_obstacles()
        self.draw_tesla()

        mode_text = "РЕЖИМ: ПОЛЁТ" if self.altitude > 2.0 else "РЕЖИМ: ШОССЕ"
        mode_color = "#00ffff" if self.altitude > 2.0 else "#ff5566"
        roll_status = "БОЧКА: ГОТОВА (E / Shift)" if self.roll_cooldown == 0 else "БОЧКА: ПЕРЕЗАРЯДКА..."
        roll_color = "#55ff88" if self.roll_cooldown == 0 else "#888899"

        self.canvas.create_text(20, 22, anchor="w", text=f"Счёт: {int(self.score)}", fill="#ffffff", font=("Arial", 18, "bold"))
        self.canvas.create_text(20, 48, anchor="w", text=mode_text, fill=mode_color, font=("Arial", 13, "bold"))
        self.canvas.create_text(20, 72, anchor="w", text=roll_status, fill=roll_color, font=("Arial", 12, "bold"))
        self.canvas.create_text(20, 95, anchor="w", text="A/D или Стрелки — руль | ПРОБЕЛ — взлёт | E / Shift — бочка", fill="#b4b4c8", font=("Arial", 11))

        if self.game_over:
            self.canvas.create_rectangle(WIDTH / 2 - 220, HEIGHT / 2 - 90, WIDTH / 2 + 220, HEIGHT / 2 + 90, fill="#080814", outline="#e61928", width=3)
            self.canvas.create_text(WIDTH / 2, HEIGHT / 2 - 40, text="АВАРИЯ!", fill="#e61928", font=("Arial", 32, "bold"))
            self.canvas.create_text(WIDTH / 2, HEIGHT / 2 + 10, text=f"Ваш счёт: {int(self.score)}", fill="#ffffff", font=("Arial", 16, "bold"))
            self.canvas.create_text(WIDTH / 2, HEIGHT / 2 + 50, text="Нажмите R или Enter, чтобы начать заново", fill="#00ffff", font=("Arial", 12))

    def game_loop(self):
        self.update()
        self.draw()
        self.root.after(16, self.game_loop)

if __name__ == "__main__":
    root = tk.Tk()
    game = TeslaRoadAndFlightGame(root)
    root.mainloop()
