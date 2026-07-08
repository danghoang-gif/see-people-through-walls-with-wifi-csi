import os
import math
import random
import pygame

pygame.init()

WIDTH, HEIGHT = 900, 660
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Offline Shooter")
CLOCK = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 24)
BIG_FONT = pygame.font.SysFont("consolas", 48)
SMALL_FONT = pygame.font.SysFont("consolas", 18)

SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "offline_shooter_score.txt")


def load_best_score():
    try:
        with open(SCORE_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return 0


def save_best_score(score):
    try:
        with open(SCORE_FILE, "w", encoding="utf-8") as f:
            f.write(str(score))
    except Exception:
        pass


class Player:
    def __init__(self):
        self.width = 54
        self.height = 22
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - 80
        self.speed = 360
        self.lives = 3
        self.reload_time = 0.0
        self.rapid_fire = 0.0
        self.shield = 0.0
        self.weapon_type = "single"
        self.weapon_settings = {
            "single": {"cool": 0.16, "speed": 720, "radius": 5, "color": (255, 240, 90), "damage": 1, "angles": [0.0], "pierce": 0},
            "spread": {"cool": 0.30, "speed": 520, "radius": 5, "color": (120, 220, 255), "damage": 1, "angles": [-0.24, 0.0, 0.24], "pierce": 0},
            "cannon": {"cool": 0.45, "speed": 360, "radius": 10, "color": (255, 170, 80), "damage": 2, "angles": [0.0], "pierce": 0},
            "laser": {"cool": 0.18, "speed": 900, "radius": 4, "color": (255, 120, 240), "damage": 1, "angles": [0.0], "pierce": 1},
            "pierce": {"cool": 0.36, "speed": 560, "radius": 7, "color": (160, 255, 120), "damage": 1, "angles": [0.0], "pierce": 3},
            "missile": {"cool": 0.50, "speed": 420, "radius": 8, "color": (255, 120, 60), "damage": 2, "angles": [0.0], "pierce": 0},
        }

    def move(self, dt, keys):
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.x -= self.speed * dt
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.x += self.speed * dt
        self.x = max(20, min(WIDTH - self.width - 20, self.x))

    def can_shoot(self):
        return self.reload_time <= 0.0

    def shoot(self):
        weapon = self.weapon_settings[self.weapon_type]
        speed = weapon["speed"]
        cooldown = weapon["cool"] * (0.55 if self.rapid_fire > 0.0 else 1.0)
        self.reload_time = cooldown
        bullets = []
        center_x = self.x + self.width // 2
        center_y = self.y - 10
        for angle in weapon["angles"]:
            vx = math.sin(angle) * speed
            vy = -math.cos(angle) * speed
            bullets.append(Bullet(center_x, center_y, vx, vy, weapon["radius"], weapon["color"], self.weapon_type, weapon["damage"], weapon.get("pierce", 0)))
        return bullets

    def update(self, dt):
        self.reload_time = max(0.0, self.reload_time - dt)
        self.rapid_fire = max(0.0, self.rapid_fire - dt)
        self.shield = max(0.0, self.shield - dt)

    def draw(self, surf):
        points = [
            (self.x, self.y + self.height),
            (self.x + self.width, self.y + self.height),
            (self.x + self.width - 12, self.y + 4),
            (self.x + self.width - 18, self.y),
            (self.x + 18, self.y),
            (self.x + 12, self.y + 4),
        ]
        pygame.draw.polygon(surf, (60, 190, 140), points)
        pygame.draw.rect(surf, (200, 255, 190), (self.x + 18, self.y + 6, 18, 10))
        if self.shield > 0.0:
            pygame.draw.circle(surf, (110, 200, 255), (int(self.x + self.width / 2), int(self.y + self.height / 2)), 40, 2)
        if self.rapid_fire > 0.0:
            pygame.draw.circle(surf, (255, 220, 90), (int(self.x + self.width / 2), int(self.y + self.height / 2)), 46, 1)


class Bullet:
    def __init__(self, x, y, vx, vy, radius, color, kind, damage, pierce=0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color
        self.kind = kind
        self.damage = damage
        self.pierce = pierce
        self.active = True

    def update(self, dt):
        if self.kind == "missile":
            self.vy *= 0.998
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y < -16 or self.y > HEIGHT + 16 or self.x < -16 or self.x > WIDTH + 16:
            self.active = False

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)
        if self.kind == "laser":
            pygame.draw.line(surf, self.color, (int(self.x), int(self.y + 12)), (int(self.x), int(self.y - 16)), 3)
            pygame.draw.circle(surf, (255, 255, 255), (int(self.x), int(self.y)), max(2, self.radius - 1))
        elif self.kind == "cannon":
            pygame.draw.circle(surf, (220, 120, 40), (int(self.x), int(self.y)), max(2, self.radius - 3))
        elif self.kind == "spread":
            pygame.draw.circle(surf, (180, 255, 255), (int(self.x), int(self.y)), max(2, self.radius - 2))
        else:
            pygame.draw.circle(surf, (255, 130, 30), (int(self.x), int(self.y)), max(2, self.radius - 3))


class Enemy:
    def __init__(self, kind):
        self.kind = kind
        self.x = random.randint(50, WIDTH - 50)
        self.y = -30
        self.wobble = random.uniform(0.0, 2 * math.pi)
        self.init_stats()

    def init_stats(self):
        if self.kind == "fast":
            self.speed = 260
            self.hp = 1
            self.radius = 16
            self.color = (255, 140, 60)
            self.points = 8
        elif self.kind == "tank":
            self.speed = 120
            self.hp = 3
            self.radius = 24
            self.color = (90, 170, 240)
            self.points = 22
        else:
            self.speed = 170
            self.hp = 1
            self.radius = 18
            self.color = (220, 70, 90)
            self.points = 12

    def update(self, dt):
        self.y += self.speed * dt
        self.x += math.sin(self.y * 0.015 + self.wobble) * 90 * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255, 255, 255), (int(self.x) - 4, int(self.y) - 4), 5)
        if self.kind == "tank":
            pygame.draw.circle(surf, (180, 230, 255), (int(self.x), int(self.y)), 7)


class Explosion:
    def __init__(self, x, y):
        self.particles = []
        for _ in range(18):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(80, 260)
            self.particles.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed, random.uniform(0.35, 0.8)])

    def update(self, dt):
        alive = []
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] > 0:
                alive.append(p)
        self.particles = alive
        return bool(self.particles)

    def draw(self, surf):
        for px, py, _, _, life in self.particles:
            radius = max(1, int(life * 5))
            pygame.draw.circle(surf, (255, 180, 80), (int(px), int(py)), radius)


class PowerUp:
    def __init__(self, x, y, kind=None):
        self.x = x
        self.y = y
        self.kind = kind if kind else random.choice(["health", "rapid", "shield", "weapon"])
        self.speed = 140
        self.radius = 12

    def update(self, dt):
        self.y += self.speed * dt

    def draw(self, surf):
        colors = {
            "health": (120, 255, 140),
            "rapid": (255, 215, 90),
            "shield": (110, 180, 255),
            "weapon": (255, 120, 220),
        }
        letter = {
            "health": "H",
            "rapid": "R",
            "shield": "S",
            "weapon": "W",
        }
        color = colors[self.kind]
        pygame.draw.circle(surf, color, (int(self.x), int(self.y)), self.radius)
        text = SMALL_FONT.render(letter[self.kind], True, (20, 20, 30))
        surf.blit(text, (self.x - text.get_width() / 2, self.y - text.get_height() / 2))


class BossBullet:
    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = 8
        self.active = True

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y < -20 or self.y > HEIGHT + 20 or self.x < -20 or self.x > WIDTH + 20:
            self.active = False

    def draw(self, surf):
        pygame.draw.circle(surf, (255, 100, 100), (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255, 190, 190), (int(self.x), int(self.y)), 4)


class Boss:
    def __init__(self, hp, speed):
        self.x = WIDTH // 2
        self.y = -110
        self.hp = hp
        self.speed = speed
        self.radius = 38
        self.phase = random.uniform(0, 2 * math.pi)
        self.shoot_timer = 1.6

    def update(self, dt, player, bullets):
        if self.y < 120:
            self.y += self.speed * dt
        else:
            self.x += math.sin(self.y * 0.012 + self.phase) * 120 * dt
            self.x = max(60, min(WIDTH - 60, self.x))
        self.shoot_timer -= dt
        if self.shoot_timer <= 0.0:
            self.shoot_timer = 1.2
            for offset in (-22, 0, 22):
                angle = math.atan2(player.y - self.y, player.x + offset - self.x)
                speed = 260
                bullets.append(BossBullet(self.x + offset, self.y + 10, math.cos(angle) * speed, math.sin(angle) * speed))

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        pygame.draw.ellipse(surf, (100, 60, 190), (x - 42, y - 24, 84, 48))
        pygame.draw.rect(surf, (160, 100, 255), (x - 50, y - 10, 100, 14))
        pygame.draw.circle(surf, (255, 255, 255), (x - 18, y - 14), 6)
        pygame.draw.circle(surf, (255, 255, 255), (x + 18, y - 14), 6)
        pygame.draw.circle(surf, (0, 0, 0), (x - 18, y - 14), 3)
        pygame.draw.circle(surf, (0, 0, 0), (x + 18, y - 14), 3)
        pygame.draw.rect(surf, (200, 180, 90), (x - 20, y + 8, 40, 8))


class ShooterGame:
    def __init__(self):
        self.state = "menu"
        self.player = Player()
        self.bullets = []
        self.enemies = []
        self.explosions = []
        self.powerups = []
        self.boss = None
        self.boss_bullets = []
        self.spawn_timer = 1.0
        self.powerup_timer = 4.0
        self.score = 0
        self.best_score = load_best_score()
        self.level = 1
        self.stage = 1
        self.stage_target = 8
        self.stage_kills = 0
        self.enemy_count = 0
        self.level_up_timer = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.bosses_defeated = 0
        self.pause_flash = 0.0

    def reset(self):
        self.player = Player()
        self.bullets = []
        self.enemies = []
        self.explosions = []
        self.powerups = []
        self.boss = None
        self.boss_bullets = []
        self.spawn_timer = 1.0
        self.powerup_timer = 4.0
        self.score = 0
        self.level = 1
        self.stage = 1
        self.stage_target = 8
        self.stage_kills = 0
        self.enemy_count = 0
        self.level_up_timer = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.bosses_defeated = 0
        self.pause_flash = 0.0
        self.state = "playing"

    def draw_background(self):
        SCREEN.fill((12, 18, 30))
        for i in range(70):
            sx = (i * 23 + pygame.time.get_ticks() // 25) % WIDTH
            sy = (i * 15 + 42) % HEIGHT
            pygame.draw.circle(SCREEN, (45, 55, 85), (sx, sy), 2)

    def draw_text(self, text, font_obj, color, x, y):
        surf = font_obj.render(text, True, color)
        SCREEN.blit(surf, (x, y))

    def draw_centered_text(self, text, font_obj, color, y):
        surf = font_obj.render(text, True, color)
        SCREEN.blit(surf, ((WIDTH - surf.get_width()) // 2, y))

    def get_stage_name(self):
        names = ["Sky Patrol", "Frenzy Fleet", "Heavy Assault", "Boss Rush", "Endless Mode"]
        return names[min(self.stage - 1, len(names) - 1)]

    def draw_menu(self):
        self.draw_background()
        self.draw_centered_text("OFFLINE SHOOTER", BIG_FONT, (255, 215, 110), 120)
        self.draw_centered_text("A / D or ← / →: move", FONT, (220, 220, 220), 240)
        self.draw_centered_text("SPACE: shoot", FONT, (220, 220, 220), 280)
        self.draw_centered_text("1-6: switch weapon", FONT, (220, 220, 220), 320)
        self.draw_centered_text("P: pause", FONT, (220, 220, 220), 360)
        self.draw_centered_text("Collect power-ups to heal, shield, or buff your gun.", FONT, (220, 220, 220), 400)
        self.draw_centered_text(f"Best score: {self.best_score}", FONT, (255, 240, 120), 450)
        self.draw_centered_text("Press SPACE to start", FONT, (180, 255, 180), 520)

    def draw_hud(self):
        pygame.draw.rect(SCREEN, (30, 40, 55), (14, 14, 270, 136), border_radius=12)
        pygame.draw.rect(SCREEN, (65, 95, 120), (20, 22, 256, 116), border_radius=10)
        self.draw_text(f"Score: {self.score}", SMALL_FONT, (240, 240, 240), 30, 26)
        self.draw_text(f"Best: {self.best_score}", SMALL_FONT, (240, 220, 110), 30, 52)
        self.draw_text(f"Lives: {self.player.lives}", SMALL_FONT, (240, 240, 240), 30, 78)
        self.draw_text(f"Level: {self.level}", SMALL_FONT, (240, 240, 240), 180, 78)
        self.draw_text(f"Stage: {self.stage} - {self.get_stage_name()}", SMALL_FONT, (230, 230, 210), 30, 102)
        self.draw_text(f"Weapon: {self.player.weapon_type.title()}", SMALL_FONT, (200, 240, 255), 30, 126)
        if self.message_timer > 0.0:
            self.draw_centered_text(self.message, FONT, (220, 240, 255), HEIGHT - 60)

    def draw_game_over(self):
        self.draw_background()
        self.draw_centered_text("GAME OVER", BIG_FONT, (235, 110, 110), 170)
        self.draw_centered_text(f"Your score: {self.score}", FONT, (245, 245, 245), 260)
        self.draw_centered_text("Press R to play again", FONT, (220, 220, 220), 320)
        self.draw_centered_text("Press ESC to quit", FONT, (220, 220, 220), 360)

    def draw_victory(self):
        self.draw_background()
        self.draw_centered_text("VICTORY!", BIG_FONT, (140, 235, 140), 170)
        self.draw_centered_text(f"Final score: {self.score}", FONT, (245, 245, 245), 260)
        self.draw_centered_text("Press R to play again", FONT, (220, 220, 220), 320)

    def draw_boss_bar(self):
        if self.boss is None:
            return
        bar_width = 300
        x = WIDTH // 2 - bar_width // 2
        y = 18
        pygame.draw.rect(SCREEN, (30, 30, 40), (x, y, bar_width, 18), border_radius=9)
        hp_width = max(0, int(bar_width * self.boss.hp / 180))
        pygame.draw.rect(SCREEN, (220, 80, 100), (x + 2, y + 2, max(0, hp_width - 4), 14), border_radius=6)
        self.draw_centered_text("BOSS", SMALL_FONT, (255, 220, 220), y + 22)

    def spawn_enemy(self):
        if self.stage == 4:
            return
        self.enemy_count += 1
        if self.stage == 1:
            if self.enemy_count % 8 == 0:
                kind = "fast"
            else:
                kind = "normal"
        elif self.stage == 2:
            if self.enemy_count % 6 == 0:
                kind = "tank"
            elif self.enemy_count % 3 == 0:
                kind = "fast"
            else:
                kind = "normal"
        elif self.stage == 3:
            if self.enemy_count % 5 == 0:
                kind = "tank"
            elif self.enemy_count % 2 == 0:
                kind = "fast"
            else:
                kind = "normal"
        else:
            if self.enemy_count % 4 == 0:
                kind = "tank"
            elif self.enemy_count % 2 == 0:
                kind = "fast"
            else:
                kind = "normal"
        self.enemies.append(Enemy(kind))

    def spawn_powerup(self):
        self.powerups.append(PowerUp(random.randint(40, WIDTH - 40), -20))

    def spawn_boss(self):
        if self.boss is not None or self.bosses_defeated >= 3:
            return
        if self.stage == 4 and self.boss is None and self.bosses_defeated == 0:
            self.boss = Boss(hp=220 + self.stage * 20, speed=80)
            self.set_message("BOSS RUSH!")
            return
        if self.boss is None and self.score >= 80 + self.bosses_defeated * 70:
            self.boss = Boss(hp=180 + self.bosses_defeated * 30, speed=70)
            self.set_message("BOSS INCOMING!")

    def set_message(self, text):
        self.message = text
        self.message_timer = 2.0

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if self.state == "menu" and event.key == pygame.K_SPACE:
                    self.state = "playing"
                elif self.state == "playing" and event.key == pygame.K_p:
                    self.state = "paused"
                elif self.state == "paused" and event.key == pygame.K_p:
                    self.state = "playing"
                elif self.state in ["gameover", "victory"] and event.key == pygame.K_r:
                    self.reset()
                elif event.key == pygame.K_1:
                    self.player.weapon_type = "single"
                    self.set_message("Weapon: Single")
                elif event.key == pygame.K_2:
                    self.player.weapon_type = "spread"
                    self.set_message("Weapon: Spread")
                elif event.key == pygame.K_3:
                    self.player.weapon_type = "cannon"
                    self.set_message("Weapon: Cannon")
                elif event.key == pygame.K_4:
                    self.player.weapon_type = "laser"
                    self.set_message("Weapon: Laser")
                elif event.key == pygame.K_5:
                    self.player.weapon_type = "pierce"
                    self.set_message("Weapon: Piercing")
                elif event.key == pygame.K_6:
                    self.player.weapon_type = "missile"
                    self.set_message("Weapon: Missile")
                elif event.key == pygame.K_ESCAPE:
                    return False
        return True

    def update_powerups(self, dt):
        alive = []
        for powerup in self.powerups:
            powerup.update(dt)
            if powerup.y > HEIGHT + 20:
                continue
            if (powerup.x - (self.player.x + self.player.width / 2)) ** 2 + (powerup.y - (self.player.y + self.player.height / 2)) ** 2 < (powerup.radius + 18) ** 2:
                if powerup.kind == "health":
                    self.player.lives = min(5, self.player.lives + 1)
                    self.set_message("+1 Life")
                elif powerup.kind == "rapid":
                    self.player.rapid_fire = 5.0
                    self.set_message("Rapid Fire Buff")
                elif powerup.kind == "shield":
                    self.player.shield = 6.0
                    self.set_message("Shield Activated")
                else:
                    self.player.weapon_type = random.choice(list(self.player.weapon_settings.keys()))
                    self.set_message(f"Weapon: {self.player.weapon_type.title()}")
                continue
            alive.append(powerup)
        self.powerups = alive

    def update_boss_bullets(self, dt):
        alive = []
        for bullet in self.boss_bullets:
            bullet.update(dt)
            if not bullet.active:
                continue
            if (bullet.x - (self.player.x + self.player.width / 2)) ** 2 + (bullet.y - (self.player.y + self.player.height / 2)) ** 2 < (bullet.radius + 18) ** 2:
                if self.player.shield <= 0.0:
                    self.player.lives -= 1
                else:
                    self.player.shield = 0.0
                bullet.active = False
                continue
            alive.append(bullet)
        self.boss_bullets = alive

    def update_enemies(self, dt):
        alive = []
        for enemy in self.enemies:
            enemy.update(dt)
            if enemy.y - enemy.radius > HEIGHT:
                self.player.lives -= 1
                continue
            hit = False
            for bullet in self.bullets:
                if (enemy.x - bullet.x) ** 2 + (enemy.y - bullet.y) ** 2 < (enemy.radius + bullet.radius) ** 2:
                    enemy.hp -= bullet.damage
                    if bullet.pierce > 0:
                        bullet.pierce -= 1
                        if bullet.pierce <= 0:
                            bullet.active = False
                    else:
                        bullet.active = False
                    if enemy.hp <= 0:
                        self.score += enemy.points
                        self.stage_kills += 1
                        self.explosions.append(Explosion(enemy.x, enemy.y))
                        if random.random() < 0.18:
                            self.powerups.append(PowerUp(enemy.x, enemy.y))
                        hit = True
                    break
            if not hit:
                alive.append(enemy)
        self.bullets = [bullet for bullet in self.bullets if bullet.active]
        self.enemies = alive

    def update_boss(self, dt):
        if self.boss is None:
            return
        for bullet in self.bullets:
            if (self.boss.x - bullet.x) ** 2 + (self.boss.y - bullet.y) ** 2 < (self.boss.radius + bullet.radius) ** 2:
                self.boss.hp -= bullet.damage
                if bullet.pierce > 0:
                    bullet.pierce -= 1
                    if bullet.pierce <= 0:
                        bullet.active = False
                else:
                    bullet.active = False
                if self.boss.hp <= 0:
                    self.score += 80
                    self.bosses_defeated += 1
                    self.explosions.append(Explosion(self.boss.x, self.boss.y))
                    self.boss = None
                    self.boss_bullets = []
                    self.set_message("Boss defeated!")
                    break

    def update_explosions(self, dt):
        self.explosions = [explosion for explosion in self.explosions if explosion.update(dt)]

    def update_game(self, dt):
        keys = pygame.key.get_pressed()
        self.player.move(dt, keys)
        self.player.update(dt)

        if keys[pygame.K_SPACE] and self.player.can_shoot():
            self.bullets.extend(self.player.shoot())

        for bullet in self.bullets:
            bullet.update(dt)
        self.bullets = [bullet for bullet in self.bullets if bullet.active]

        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0 and self.boss is None:
            self.spawn_timer = max(0.20, 1.2 - (self.stage - 1) * 0.13)
            self.spawn_enemy()

        self.powerup_timer -= dt
        if self.powerup_timer <= 0.0:
            self.powerup_timer = random.uniform(5.0, 8.0)
            self.spawn_powerup()

        self.update_powerups(dt)
        self.update_enemies(dt)
        self.update_explosions(dt)
        self.update_boss_bullets(dt)
        self.spawn_boss()
        if self.boss is not None:
            self.boss.update(dt, self.player, self.boss_bullets)
            self.update_boss(dt)

        if self.stage < 4 and self.stage_kills >= self.stage_target:
            self.stage += 1
            self.stage_kills = 0
            self.stage_target += 6
            self.set_message(f"Stage {self.stage}: {self.get_stage_name()}")
            if self.stage == 4 and self.boss is None:
                self.spawn_boss()
        elif self.stage == 4 and self.boss is None and self.bosses_defeated >= 1:
            self.stage = 5
            self.set_message("Endless Mode Activated")

        if self.score > self.best_score:
            self.best_score = self.score

        if self.player.lives <= 0:
            save_best_score(self.best_score)
            self.state = "gameover"

        if self.bosses_defeated >= 3:
            save_best_score(self.best_score)
            self.state = "victory"

        new_level = 1 + self.score // 40
        if new_level > self.level:
            self.level = new_level
            self.level_up_timer = 1.6
        else:
            self.level = new_level

        self.level_up_timer = max(0.0, self.level_up_timer - dt)
        self.message_timer = max(0.0, self.message_timer - dt)

    def draw(self, dt=0.0):
        self.draw_background()
        for bullet in self.bullets:
            bullet.draw(SCREEN)
        for enemy in self.enemies:
            enemy.draw(SCREEN)
        for powerup in self.powerups:
            powerup.draw(SCREEN)
        for explosion in self.explosions:
            explosion.draw(SCREEN)
        for boss_bullet in self.boss_bullets:
            boss_bullet.draw(SCREEN)
        if self.boss is not None:
            self.boss.draw(SCREEN)
        self.player.draw(SCREEN)
        self.draw_hud()
        self.draw_boss_bar()

        if self.level_up_timer > 0.0:
            self.draw_centered_text(f"LEVEL {self.level} REACHED!", FONT, (160, 240, 255), HEIGHT - 100)

        if self.state == "paused":
            self.pause_flash += dt
            if self.pause_flash > 0.6:
                self.pause_flash = 0.0
            color = (255, 255, 255) if self.pause_flash < 0.3 else (180, 180, 220)
            self.draw_centered_text("PAUSED", BIG_FONT, color, HEIGHT // 2 - 40)

    def update(self):
        dt = CLOCK.tick(60) / 1000.0
        if not self.handle_events():
            return False

        if self.state == "menu":
            self.draw_menu()
        elif self.state == "playing":
            self.update_game(dt)
            self.draw(dt)
        elif self.state == "paused":
            self.draw(dt)
        elif self.state == "gameover":
            self.draw_game_over()
        elif self.state == "victory":
            self.draw_victory()

        pygame.display.flip()
        return True


def main():
    game = ShooterGame()
    running = True
    while running:
        running = game.update()
    pygame.quit()


if __name__ == "__main__":
    main()
