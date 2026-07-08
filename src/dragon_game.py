import math
import os
import random
import pygame

pygame.init()

WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dragon Defender")
clock = pygame.time.Clock()

# Fonts
font = pygame.font.SysFont("consolas", 24)
big_font = pygame.font.SysFont("consolas", 48)
small_font = pygame.font.SysFont("consolas", 18)

# Background stars
stars = [(random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3)) for _ in range(180)]

# High score file
SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dragon_scores.txt")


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


class Dragon:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.health = 100
        self.invuln = 0.0
        self.rapid_fire = 0.0
        self.shield = 0.0
        self.skin = "fire"

    def set_skin(self, skin):
        self.skin = skin
        if skin == "ice":
            self.shield = 4.0
        elif skin == "storm":
            self.rapid_fire = 3.0

    def move_towards(self, tx, ty, dt, speed):
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist > 5:
            move = min(speed * dt, dist)
            self.x += dx / dist * move
            self.y += dy / dist * move

    def update_effects(self, dt):
        self.rapid_fire = max(0.0, self.rapid_fire - dt)
        self.shield = max(0.0, self.shield - dt)
        self.invuln = max(0.0, self.invuln - dt)

    def mouth(self):
        return self.x + 78, self.y - 2

    def get_colors(self):
        if self.skin == "ice":
            return (80, 140, 220), (110, 180, 255)
        elif self.skin == "storm":
            return (220, 220, 80), (255, 240, 150)
        else:
            return (90, 160, 70), (110, 190, 90)

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        body, head = self.get_colors()

        pygame.draw.ellipse(surf, body, (x - 70, y - 25, 140, 50))
        pygame.draw.ellipse(surf, head, (x + 22, y - 22, 50, 35))
        pygame.draw.polygon(surf, body, [
            (x - 70, y), (x - 110, y - 20), (x - 95, y + 12)
        ])
        pygame.draw.polygon(surf, (70, 130, 60), [
            (x - 10, y - 20), (x - 48, y - 70), (x - 22, y - 42)
        ])
        pygame.draw.polygon(surf, (70, 130, 60), [
            (x + 20, y - 20), (x + 60, y - 70), (x + 35, y - 42)
        ])
        pygame.draw.circle(surf, (255, 255, 255), (x + 50, y - 8), 4)
        pygame.draw.circle(surf, (0, 0, 0), (x + 50, y - 8), 2)

        if self.shield > 0:
            pygame.draw.circle(surf, (80, 160, 255), (x, y), 34, 2)


class FireBall:
    def __init__(self, x, y, vx, vy, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.alive = True

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.alive and -50 < self.x < WIDTH + 50 and -50 < self.y < HEIGHT + 50

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), 8)
        pygame.draw.circle(surf, (255, 120, 20), (int(self.x), int(self.y)), 4)


class Enemy:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind
        if kind == "normal":
            self.radius = 18
            self.speed = random.uniform(140, 190)
            self.hp = 1
            self.color = (220, 80, 80)
            self.points = 1
        elif kind == "fast":
            self.radius = 13
            self.speed = random.uniform(260, 320)
            self.hp = 1
            self.color = (255, 170, 80)
            self.points = 2
        else:  # tank
            self.radius = 24
            self.speed = random.uniform(90, 130)
            self.hp = 3
            self.color = (90, 140, 220)
            self.points = 5

        self.wobble = random.uniform(0, 6.28)

    def update(self, dt):
        self.x += math.sin(self.y * 0.015 + self.wobble) * 70 * dt
        self.y += self.speed * dt

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        if self.kind == "tank":
            pygame.draw.rect(surf, (40, 70, 140), (x - 20, y - 20, 40, 40))
            pygame.draw.rect(surf, (100, 160, 240), (x - 14, y - 14, 28, 28))
        else:
            pygame.draw.circle(surf, self.color, (x, y), self.radius)
            pygame.draw.circle(surf, (255, 255, 255), (x - 5, y - 5), 4)


class Boss:
    def __init__(self, hp, speed):
        self.x = WIDTH // 2
        self.y = -100
        self.radius = 44
        self.hp = hp
        self.speed = speed
        self.phase = random.uniform(0, 6.28)
        self.shoot_timer = 1.2

    def update(self, dt, dragon, bullets, fire_speed):
        self.x += math.sin(self.y * 0.008 + self.phase) * 120 * dt
        self.y += self.speed * dt

        self.shoot_timer -= dt
        if self.shoot_timer <= 0:
            self.shoot_timer = max(0.6, 1.1 / fire_speed)
            for offset in (-12, 0, 12):
                angle = math.atan2(dragon.y - self.y, dragon.x + offset - self.x)
                speed = 280 * fire_speed
                bullets.append(BossBullet(self.x + offset, self.y + 10, math.cos(angle) * speed, math.sin(angle) * speed))

    def draw(self, surf):
        x, y = int(self.x), int(self.y)

        pygame.draw.ellipse(surf, (70, 70, 160), (x - 58, y - 28, 116, 56))
        pygame.draw.ellipse(surf, (100, 100, 240), (x - 44, y - 20, 88, 42))
        pygame.draw.rect(surf, (40, 40, 90), (x - 18, y - 70, 36, 42))
        pygame.draw.rect(surf, (255, 220, 80), (x - 26, y - 24, 52, 12))
        pygame.draw.circle(surf, (255, 255, 255), (x - 12, y - 8), 5)
        pygame.draw.circle(surf, (255, 255, 255), (x + 12, y - 8), 5)
        pygame.draw.circle(surf, (0, 0, 0), (x - 12, y - 8), 2)
        pygame.draw.circle(surf, (0, 0, 0), (x + 12, y - 8), 2)


class BossBullet:
    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = 7

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surf):
        pygame.draw.circle(surf, (255, 100, 100), (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255, 220, 220), (int(self.x), int(self.y)), 3)


class PowerUp:
    def __init__(self):
        self.x = random.randint(40, WIDTH - 40)
        self.y = -20
        self.speed = random.randint(100, 170)
        self.kind = random.choice(["heal", "rapid", "shield"])
        self.radius = 12

    def update(self, dt):
        self.y += self.speed * dt

    def draw(self, surf):
        if self.kind == "heal":
            color = (120, 255, 120)
        elif self.kind == "rapid":
            color = (255, 200, 80)
        else:
            color = (100, 180, 255)

        pygame.draw.circle(surf, color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255, 255, 255), (int(self.x), int(self.y)), 4)


class Explosion:
    def __init__(self, x, y):
        self.particles = []
        for _ in range(20):
            angle = random.uniform(0, 6.28)
            speed = random.uniform(80, 220)
            self.particles.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed, random.uniform(0.2, 0.65)])

    def update(self, dt):
        alive = []
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] > 0:
                alive.append(p)
        self.particles = alive
        return len(self.particles) > 0

    def draw(self, surf):
        for p in self.particles:
            size = max(1, int(3 + p[4] * 8))
            pygame.draw.circle(surf, (255, 180, 80), (int(p[0]), int(p[1])), size)


class DragonDefenderGame:
    def __init__(self):
        self.state = "menu"
        self.difficulty = "normal"
        self.selected_skin = "fire"
        self.best_score = load_best_score()

        self.difficulty_settings = {
            "normal": {"enemy_speed": 1.0, "spawn": 1.0, "damage": 1.0, "boss_hp": 1.0, "boss_speed": 1.0, "boss_fire": 1.0},
            "hard": {"enemy_speed": 1.15, "spawn": 0.9, "damage": 1.2, "boss_hp": 1.3, "boss_speed": 1.05, "boss_fire": 1.1},
            "insane": {"enemy_speed": 1.35, "spawn": 0.75, "damage": 1.45, "boss_hp": 1.6, "boss_speed": 1.15, "boss_fire": 1.25},
        }

        self.reset_game()

    def reset_game(self):
        self.dragon = Dragon(WIDTH // 2, HEIGHT // 2)
        self.dragon.set_skin(self.selected_skin)

        self.enemies = []
        self.fireballs = []
        self.explosions = []
        self.boss = None
        self.boss_bullets = []
        self.powerups = []

        self.score = 0
        self.bosses_defeated = 0
        self.needed_bosses = 3

        self.fire_cool = 0.0
        self.spawn_timer = 0.8
        self.powerup_timer = 4.0

    def start_game(self):
        self.reset_game()
        self.state = "playing"

    def draw_background(self):
        screen.fill((8, 10, 22))
        for x, y, size in stars:
            pygame.draw.circle(screen, (255, 255, 255), (x, y), size)
        pygame.draw.rect(screen, (18, 25, 45), (0, HEIGHT - 120, WIDTH, 120))
        pygame.draw.rect(screen, (30, 40, 65), (0, HEIGHT - 100, WIDTH, 100))

    def draw_menu(self):
        self.draw_background()
        title = big_font.render("DRAGON DEFENDER", True, (255, 210, 90))
        subtitle = font.render("Nhấn SPACE để bắt đầu", True, (220, 220, 220))
        rule1 = font.render("Di chuột để rồng theo", True, (220, 220, 220))
        rule2 = font.render("Giữ chuột trái để bắn lửa", True, (220, 220, 220))
        rule3 = font.render("Nhấn P để tạm dừng", True, (220, 220, 220))
        diff_text = font.render(f"Độ khó: {self.difficulty.upper()}", True, (255, 220, 100))
        skin_text = font.render(f"Nhân vật: {self.selected_skin.upper()}", True, (120, 220, 255))
        hint_text = font.render("1/2/3 = độ khó   4/5/6 = nhân vật", True, (220, 220, 220))
        score_text = font.render(f"Điểm cao: {self.best_score}", True, (255, 255, 100))

        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 150))
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 250))
        screen.blit(rule1, (WIDTH // 2 - rule1.get_width() // 2, 310))
        screen.blit(rule2, (WIDTH // 2 - rule2.get_width() // 2, 350))
        screen.blit(rule3, (WIDTH // 2 - rule3.get_width() // 2, 390))
        screen.blit(diff_text, (WIDTH // 2 - diff_text.get_width() // 2, 440))
        screen.blit(skin_text, (WIDTH // 2 - skin_text.get_width() // 2, 480))
        screen.blit(hint_text, (WIDTH // 2 - hint_text.get_width() // 2, 520))
        screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 560))

    def draw_pause(self):
        self.draw_background()
        pause_text = big_font.render("PAUSED", True, (255, 255, 255))
        hint_text = font.render("Nhấn P để tiếp tục", True, (220, 220, 220))
        screen.blit(pause_text, (WIDTH // 2 - pause_text.get_width() // 2, 240))
        screen.blit(hint_text, (WIDTH // 2 - hint_text.get_width() // 2, 320))

    def draw_game_over(self):
        self.draw_background()
        over_text = big_font.render("GAME OVER", True, (255, 90, 90))
        score_text = font.render(f"Điểm của bạn: {self.score}", True, (255, 255, 255))
        best_text = font.render(f"Điểm cao: {self.best_score}", True, (255, 255, 100))
        restart_text = font.render("Nhấn R để chơi lại", True, (220, 220, 220))

        screen.blit(over_text, (WIDTH // 2 - over_text.get_width() // 2, 220))
        screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 300))
        screen.blit(best_text, (WIDTH // 2 - best_text.get_width() // 2, 340))
        screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, 390))

    def draw_victory(self):
        self.draw_background()
        win_text = big_font.render("YOU WIN!", True, (120, 255, 120))
        score_text = font.render(f"Điểm của bạn: {self.score}", True, (255, 255, 255))
        best_text = font.render(f"Điểm cao: {self.best_score}", True, (255, 255, 100))
        restart_text = font.render("Nhấn R để chơi lại", True, (220, 220, 220))

        screen.blit(win_text, (WIDTH // 2 - win_text.get_width() // 2, 220))
        screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 300))
        screen.blit(best_text, (WIDTH // 2 - best_text.get_width() // 2, 340))
        screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, 390))

    def draw_hud(self):
        pygame.draw.rect(screen, (70, 70, 70), (20, 20, 220, 18))
        pygame.draw.rect(screen, (255, 80, 80), (20, 20, int(220 * self.dragon.health / 100), 18))

        hp_text = small_font.render(f"HP: {self.dragon.health}", True, (255, 255, 255))
        score_text = small_font.render(f"Score: {self.score}", True, (255, 255, 255))
        status_text = small_font.render(f"Boss: {self.bosses_defeated}/{self.needed_bosses}", True, (255, 220, 100))
        screen.blit(hp_text, (20, 42))
        screen.blit(score_text, (20, 62))
        screen.blit(status_text, (20, 82))

        if self.dragon.rapid_fire > 0:
            rapid_text = small_font.render("Rapid Fire!", True, (255, 220, 90))
            screen.blit(rapid_text, (20, 102))
        if self.dragon.shield > 0:
            shield_text = small_font.render("Shield!", True, (100, 180, 255))
            screen.blit(shield_text, (20, 122))

        if self.boss is not None:
            boss_text = small_font.render(f"Boss HP: {self.boss.hp}", True, (255, 220, 100))
            screen.blit(boss_text, (20, 142))

    def fire_weapon(self, mouse_x, mouse_y):
        self.fire_cool -= 0.016
        if self.fire_cool <= 0 and pygame.mouse.get_pressed()[0]:
            self.fire_cool = 0.04 if self.dragon.rapid_fire > 0 else 0.08
            mx, my = self.dragon.mouth()

            count = 2 if self.dragon.rapid_fire > 0 else 1
            fire_color = (255, 120, 20)
            if self.dragon.skin == "ice":
                fire_color = (120, 220, 255)
            elif self.dragon.skin == "storm":
                fire_color = (255, 255, 180)

            for _ in range(count):
                angle = math.atan2(mouse_y - my, mouse_x - mx) + random.uniform(-0.12, 0.12)
                speed = random.uniform(650, 900)
                self.fireballs.append(FireBall(mx, my, math.cos(angle) * speed, math.sin(angle) * speed, fire_color))

    def update_fireballs(self, dt):
        alive = []
        for fb in self.fireballs:
            if fb.update(dt):
                alive.append(fb)
        self.fireballs = alive

    def spawn_enemy(self):
        cfg = self.difficulty_settings[self.difficulty]
        kinds = ["normal", "normal", "fast", "tank"]
        kind = random.choice(kinds)
        enemy = Enemy(random.randint(60, WIDTH - 60), -40, kind)
        enemy.speed *= cfg["enemy_speed"]
        self.enemies.append(enemy)

    def update_enemies(self, dt):
        cfg = self.difficulty_settings[self.difficulty]
        new_enemies = []

        for enemy in self.enemies:
            enemy.update(dt)

            if enemy.y - enemy.radius > HEIGHT:
                self.dragon.health -= int(10 * cfg["damage"])
                continue

            if math.hypot(enemy.x - self.dragon.x, enemy.y - self.dragon.y) < enemy.radius + 18:
                if self.dragon.invuln <= 0:
                    if self.dragon.shield > 0:
                        self.dragon.shield = 0.0
                    else:
                        self.dragon.health -= int(12 * cfg["damage"]) if enemy.kind != "tank" else int(22 * cfg["damage"])
                    self.dragon.invuln = 0.8
                continue

            hit = False
            for fb in self.fireballs:
                if math.hypot(enemy.x - fb.x, enemy.y - fb.y) < enemy.radius + 5:
                    enemy.hp -= 1
                    fb.alive = False
                    if enemy.hp <= 0:
                        self.score += enemy.points
                        self.explosions.append(Explosion(enemy.x, enemy.y))
                        hit = True
                        break

            if not hit:
                new_enemies.append(enemy)

        self.enemies = new_enemies
        self.fireballs = [fb for fb in self.fireballs if fb.alive]

    def spawn_powerups(self, dt):
        self.powerup_timer -= dt
        if self.powerup_timer <= 0:
            self.powerup_timer = random.uniform(4.5, 7.5)
            self.powerups.append(PowerUp())

    def update_powerups(self):
        new_powerups = []
        for p in self.powerups:
            p.update(1 / 60.0)
            if p.y > HEIGHT + 30:
                continue
            if math.hypot(p.x - self.dragon.x, p.y - self.dragon.y) < p.radius + 18:
                if p.kind == "heal":
                    self.dragon.health = min(100, self.dragon.health + 25)
                elif p.kind == "rapid":
                    self.dragon.rapid_fire = 5.0
                else:
                    self.dragon.shield = 6.0
                continue
            new_powerups.append(p)
        self.powerups = new_powerups

    def spawn_boss(self):
        cfg = self.difficulty_settings[self.difficulty]
        if self.boss is None and self.bosses_defeated < self.needed_bosses and self.score >= (self.bosses_defeated + 1) * 20:
            self.boss = Boss(hp=int(45 * cfg["boss_hp"]), speed=70 * cfg["boss_speed"])

    def update_boss(self, dt):
        if self.boss is None:
            return

        cfg = self.difficulty_settings[self.difficulty]
        self.boss.update(dt, self.dragon, self.boss_bullets, cfg["boss_fire"])

        if self.boss.y - self.boss.radius > HEIGHT:
            self.boss = None
            return

        if math.hypot(self.boss.x - self.dragon.x, self.boss.y - self.dragon.y) < self.boss.radius + 22:
            if self.dragon.invuln <= 0:
                if self.dragon.shield > 0:
                    self.dragon.shield = 0.0
                else:
                    self.dragon.health -= int(18 * cfg["damage"])
                self.dragon.invuln = 0.8

        for fb in self.fireballs:
            if math.hypot(self.boss.x - fb.x, self.boss.y - fb.y) < self.boss.radius + 8:
                self.boss.hp -= 1
                fb.alive = False
                if self.boss.hp <= 0:
                    self.score += 50
                    self.bosses_defeated += 1
                    self.explosions.append(Explosion(self.boss.x, self.boss.y))
                    self.boss = None
                    self.boss_bullets = []
                    if self.bosses_defeated >= self.needed_bosses:
                        self.state = "victory"
                    break

    def update_boss_bullets(self, dt):
        new_bullets = []
        cfg = self.difficulty_settings[self.difficulty]

        for bullet in self.boss_bullets:
            bullet.update(dt)
            if bullet.y < -30 or bullet.y > HEIGHT + 30 or bullet.x < -30 or bullet.x > WIDTH + 30:
                continue

            if math.hypot(bullet.x - self.dragon.x, bullet.y - self.dragon.y) < bullet.radius + 18:
                if self.dragon.invuln <= 0:
                    if self.dragon.shield > 0:
                        self.dragon.shield = 0.0
                    else:
                        self.dragon.health -= int(10 * cfg["damage"])
                    self.dragon.invuln = 0.8
                continue

            new_bullets.append(bullet)

        self.boss_bullets = new_bullets

    def update_explosions(self, dt):
        alive = []
        for ex in self.explosions:
            if ex.update(dt):
                alive.append(ex)
        self.explosions = alive

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "playing":
                        self.state = "paused"
                    elif self.state == "paused":
                        self.state = "playing"

                elif self.state == "menu":
                    if event.key == pygame.K_SPACE:
                        self.start_game()
                    elif event.key == pygame.K_1:
                        self.difficulty = "normal"
                    elif event.key == pygame.K_2:
                        self.difficulty = "hard"
                    elif event.key == pygame.K_3:
                        self.difficulty = "insane"
                    elif event.key == pygame.K_4:
                        self.selected_skin = "fire"
                        self.dragon.set_skin("fire")
                    elif event.key == pygame.K_5:
                        self.selected_skin = "ice"
                        self.dragon.set_skin("ice")
                    elif event.key == pygame.K_6:
                        self.selected_skin = "storm"
                        self.dragon.set_skin("storm")

                elif event.key == pygame.K_p and self.state == "playing":
                    self.state = "paused"
                elif event.key == pygame.K_p and self.state == "paused":
                    self.state = "playing"

                elif event.key == pygame.K_r and (self.state == "gameover" or self.state == "victory"):
                    self.start_game()

        return True

    def update(self):
        dt = clock.tick(60) / 1000.0

        if not self.handle_events():
            return False

        if self.state == "menu":
            self.draw_menu()

        elif self.state == "playing":
            mouse_x, mouse_y = pygame.mouse.get_pos()
            self.dragon.move_towards(mouse_x, mouse_y, dt, 300)
            self.dragon.update_effects(dt)

            # Shoot
            self.fire_weapon(mouse_x, mouse_y)

            # Update projectiles
            self.update_fireballs(dt)

            # Spawn enemies
            if self.boss is None:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    self.spawn_timer = max(0.24, (0.95 / self.difficulty_settings[self.difficulty]["spawn"]) - self.score * 0.01)
                    self.spawn_enemy()

            # Power-ups
            self.spawn_powerups(dt)
            self.update_powerups()

            # Enemy collisions
            self.update_enemies(dt)

            # Boss spawn/update
            self.spawn_boss()
            self.update_boss(dt)

            # Boss bullets
            self.update_boss_bullets(dt)

            # Explosions
            self.update_explosions(dt)

            # Update best score
            if self.score > self.best_score:
                self.best_score = self.score

            if self.dragon.health <= 0:
                save_best_score(self.best_score)
                self.state = "gameover"

            self.draw_background()
            for p in self.powerups:
                p.draw(screen)
            for enemy in self.enemies:
                enemy.draw(screen)
            for fb in self.fireballs:
                fb.draw(screen)
            for ex in self.explosions:
                ex.draw(screen)
            if self.boss is not None:
                self.boss.draw(screen)
            for bullet in self.boss_bullets:
                bullet.draw(screen)
            self.dragon.draw(screen)
            self.draw_hud()

        elif self.state == "paused":
            self.draw_pause()

        elif self.state == "gameover":
            save_best_score(self.best_score)
            self.draw_game_over()

        elif self.state == "victory":
            save_best_score(self.best_score)
            self.draw_victory()

        pygame.display.flip()
        return True


def main():
    game = DragonDefenderGame()
    while game.update():
        pass
    pygame.quit()


if __name__ == "__main__":
    main()