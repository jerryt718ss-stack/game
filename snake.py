import pygame
import random
import sys
import math

# --- 初始化 ---
pygame.init()
WIDTH, HEIGHT = 600, 700
FPS = 30

# --- 顏色設定 ---
BLACK = (20, 20, 20); WHITE = (255, 255, 255); YELLOW = (255, 255, 0)
GRAY = (100, 100, 100); STEEL = (44, 62, 80); GREEN = (50, 200, 50)
GOLD = (255, 215, 0); RED = (255, 50, 50); PURPLE = (160, 32, 240)
CYAN = (0, 255, 255); GHOST_COLOR = (30, 30, 30)

ENEMY_TYPES = {
    "normal": {"color": (200, 50, 50), "speed": 3, "fire_rate": 3, "hp": 1, "size": 28, "score": 100},
    "scout":  {"color": (50, 150, 255), "speed": 5, "fire_rate": 2, "hp": 1, "size": 28, "score": 150},
    "heavy":  {"color": (150, 50, 200), "speed": 2, "fire_rate": 7, "hp": 3, "size": 28, "score": 300},
    "boss_heavy": {"color": RED, "speed": 2, "fire_rate": 15, "hp": 20, "size": 60, "score": 2000},
    "boss_fast": {"color": PURPLE, "speed": 6, "fire_rate": 45, "hp": 4, "size": 45, "score": 3000},
    "boss_splitter": {"color": CYAN, "speed": 2, "fire_rate": 20, "hp": 15, "size": 55, "score": 4000},
    "minion": {"color": CYAN, "speed": 7, "fire_rate": 12, "hp": 2, "size": 22, "score": 200}
}

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("坦克大戰：散射分裂版")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Microsoft JhengHei", 22)

class Item:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 20, 20)
    def draw(self):
        pygame.draw.rect(screen, (0, 255, 127), self.rect)
        pygame.draw.rect(screen, WHITE, (self.rect.x+8, self.rect.y+2, 4, 16))
        pygame.draw.rect(screen, WHITE, (self.rect.x+2, self.rect.y+8, 16, 4))

class Bullet:
    def __init__(self, x, y, dx, dy, owner, is_boss=False, is_homing=False):
        size = 10 if is_boss else 6
        self.rect = pygame.Rect(x - size//2, y - size//2, size, size)
        self.dx, self.dy = dx, dy
        self.owner = owner
        self.speed = 7 if is_homing else (10 if is_boss else 14)
        self.is_boss = is_boss
        self.is_homing = is_homing
        self.life = 100 

    def update(self, target_pos=None):
        self.life -= 1
        if self.is_homing and target_pos and self.life > 20:
            tx, ty = target_pos
            dx, dy = tx - self.rect.centerx, ty - self.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 1:
                self.dx += (dx/dist - self.dx) * 0.04
                self.dy += (dy/dist - self.dy) * 0.04
                norm = math.hypot(self.dx, self.dy)
                if norm > 0: self.dx, self.dy = self.dx/norm, self.dy/norm
        self.rect.x += self.dx * self.speed
        self.rect.y += self.dy * self.speed

class Tank:
    def __init__(self, x, y, t_type="player"):
        self.type = t_type
        # 玩家速度 8
        spd = 8 if t_type == "player" else ENEMY_TYPES.get(t_type, {"speed": 3})["speed"]
        conf = ENEMY_TYPES.get(t_type, {"color": GREEN, "speed": spd, "hp": 20, "size": 28})
        self.rect = pygame.Rect(x, y, conf["size"], conf["size"])
        self.dir = (0, -1); self.cooldown = 0
        self.color, self.speed, self.hp = conf["color"], conf["speed"], conf["hp"]
        self.max_hp = self.hp
        self.fire_rate = conf.get("fire_rate", 0)
        self.phase2 = False
        self.invinc_timer = 0

    def draw(self):
        if self.invinc_timer > 0 and (pygame.time.get_ticks() // 100) % 2 == 0: return
        c = self.color
        if self.type == "boss_fast" and self.hp <= self.max_hp / 2:
            c = GHOST_COLOR; self.phase2 = True
        elif self.type == "boss_heavy" and self.hp <= self.max_hp / 2:
            c = (255, 100, 100) if pygame.time.get_ticks() % 400 < 200 else RED; self.phase2 = True
        pygame.draw.rect(screen, c, self.rect)
        if not (self.type == "boss_fast" and self.phase2):
            p_len = self.rect.width // 2 + 10
            end = (self.rect.centerx + self.dir[0]*p_len, self.rect.centery + self.dir[1]*p_len)
            pygame.draw.line(screen, WHITE, self.rect.center, end, 5)
        if "boss" in self.type or self.type in ["player", "minion"]:
            pygame.draw.rect(screen, WHITE, self.rect, 1)
            ratio = max(0, self.hp / self.max_hp)
            pygame.draw.rect(screen, RED, (self.rect.x, self.rect.y-10, self.rect.width, 5))
            pygame.draw.rect(screen, GREEN, (self.rect.x, self.rect.y-10, self.rect.width*ratio, 5))

def main():
    player = Tank(WIDTH//2, HEIGHT-80, "player")
    enemies, bullets, items = [], [], []
    walls = [pygame.Rect(random.randint(0, 19)*30, random.randint(5, 18)*30, 30, 30) for _ in range(15)]
    hard_walls = [pygame.Rect(random.randint(0, 19)*30, random.randint(5, 18)*30, 30, 30) for _ in range(8)]
    score, kills, boss_active, state = 0, 0, False, "PLAY"

    def spawn_boss():
        nonlocal boss_active, kills
        boss_active = True; enemies.clear(); bullets.clear()
        enemies.append(Tank(WIDTH//2 - 30, 80, random.choice(["boss_heavy", "boss_fast", "boss_splitter"])))

    def spawn_enemy():
        if boss_active: return
        for _ in range(50):
            x, y = random.randint(30, WIDTH-30), random.randint(50, 150)
            r = pygame.Rect(x, y, 28, 28)
            if r.collidelist(walls + hard_walls) == -1 and all(not r.colliderect(e.rect) for e in enemies):
                enemies.append(Tank(x, y, random.choice(["normal", "scout", "heavy"])))
                break

    for _ in range(4): spawn_enemy()

    while True:
        clock.tick(FPS)
        screen.fill(BLACK)
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r: main()

        if state == "PLAY":
            if player.invinc_timer > 0: player.invinc_timer -= 1
            keys = pygame.key.get_pressed()
            np = player.rect.copy()
            if keys[pygame.K_LEFT]: player.dir=(-1,0); np.x-=player.speed
            elif keys[pygame.K_RIGHT]: player.dir=(1,0); np.x+=player.speed
            elif keys[pygame.K_UP]: player.dir=(0,-1); np.y-=player.speed
            elif keys[pygame.K_DOWN]: player.dir=(0,1); np.y+=player.speed
            
            if (np.collidelist(walls + hard_walls) == -1 and screen.get_rect().contains(np) and all(not np.colliderect(e.rect) for e in enemies)):
                player.rect = np
            if (keys[pygame.K_SPACE] or keys[pygame.K_LCTRL]) and player.cooldown <= 0:
                bullets.append(Bullet(player.rect.centerx, player.rect.centery, player.dir[0], player.dir[1], "player"))
                player.cooldown = 6 

            for i in items[:]:
                if player.rect.colliderect(i.rect):
                    player.hp = min(player.max_hp, player.hp + 5); items.remove(i)

            for e in enemies[:]:
                reaction = 0.25 if (e.type == "boss_fast" and e.phase2) or e.type == "minion" else 0.05
                if random.random() < reaction:
                    dx, dy = player.rect.x - e.rect.x, player.rect.y - e.rect.y
                    dist = math.hypot(dx, dy)
                    if dist > 0: e.dir = (dx/dist, dy/dist)
                mv_speed = e.speed + 3 if (e.type == "boss_fast" and e.phase2) else e.speed
                ne = e.rect.move(e.dir[0]*mv_speed, e.dir[1]*mv_speed)
                if (ne.collidelist(walls + hard_walls) == -1 and screen.get_rect().contains(ne) and not ne.colliderect(player.rect) and all(not ne.colliderect(o.rect) for o in enemies if o != e)):
                    e.rect = ne
                else: e.dir = (random.choice([1,-1,0]), random.choice([1,-1,0]))
                
                if not (e.type == "boss_fast" and e.phase2):
                    if random.randint(1, 100) <= ENEMY_TYPES.get(e.type, {"fire_rate":5})["fire_rate"]:
                        if e.type == "boss_heavy" and e.phase2:
                            for ang in [-0.4, 0, 0.4]:
                                nx = e.dir[0]*math.cos(ang) - e.dir[1]*math.sin(ang)
                                ny = e.dir[0]*math.sin(ang) + e.dir[1]*math.cos(ang)
                                bullets.append(Bullet(e.rect.centerx, e.rect.centery, nx, ny, "enemy", True))
                        elif e.type == "boss_splitter":
                            bullets.append(Bullet(e.rect.centerx, e.rect.centery, e.dir[0], e.dir[1], "enemy", True, True))
                        else:
                            bullets.append(Bullet(e.rect.centerx, e.rect.centery, e.dir[0], e.dir[1], "enemy", "boss" in e.type))

            for b in bullets[:]:
                b.update(player.rect.center if b.is_homing else None)
                if b.life <= 0 or not screen.get_rect().contains(b.rect) or b.rect.collidelist(hard_walls) != -1:
                    if b in bullets: bullets.remove(b); continue
                wi = b.rect.collidelist(walls)
                if wi != -1: walls.pop(wi); bullets.remove(b); continue
                
                if b.owner == "player":
                    for e in enemies[:]:
                        if b.rect.colliderect(e.rect):
                            e.hp -= 1
                            if b in bullets: bullets.remove(b)
                            if e.hp <= 0:
                                score += ENEMY_TYPES.get(e.type, {"score": 0})["score"]
                                if random.random() < 0.2: items.append(Item(e.rect.x, e.rect.y))
                                
                                # --- 核心修復：分裂不黏在一起 ---
                                if e.type == "boss_splitter":
                                    # 散射坐標與方向
                                    dirs = [(-1,-1), (1,-1), (-1,1), (1,1)]
                                    for dx, dy in dirs:
                                        m = Tank(e.rect.x + dx*30, e.rect.y + dy*30, "minion")
                                        m.dir = (dx, dy) # 讓它們朝四角彈開
                                        enemies.append(m)
                                    enemies.remove(e)
                                else:
                                    is_boss_part = "boss" in e.type or e.type == "minion"
                                    enemies.remove(e)
                                    if not is_boss_part:
                                        kills += 1
                                        if kills >= 10 and not boss_active: spawn_boss()
                                        else: spawn_enemy()
                                    else:
                                        if not any("boss" in en.type or en.type == "minion" for en in enemies):
                                            boss_active = False; kills = 0
                                            for _ in range(4): spawn_enemy()
                            break
                elif b.rect.colliderect(player.rect):
                    if player.invinc_timer <= 0:
                        player.hp -= (2 if b.is_boss else 1); player.invinc_timer = 45 
                        if player.hp <= 0: state = "OVER"
                    if b in bullets: bullets.remove(b)
            player.cooldown -= 1

        # 繪製畫面 (同前) ...
        for w in walls: pygame.draw.rect(screen, GRAY, w)
        for hw in hard_walls: pygame.draw.rect(screen, STEEL, hw); pygame.draw.rect(screen, WHITE, hw, 1)
        for i in items: i.draw()
        for b in bullets:
            bc = GOLD if b.is_boss else (YELLOW if b.owner == "player" else WHITE)
            pygame.draw.rect(screen, bc, b.rect)
        for e in enemies: e.draw()
        player.draw()
        info = f"HP: {int(player.hp)}  " + (f"BOSS ALERT!" if boss_active else f"KILLS: {kills}/10") + f"  Score: {score}"
        screen.blit(font.render(info, True, WHITE), (20, 20))
        if state == "OVER": screen.blit(font.render("戰鬥結束! 按 R 重玩", True, WHITE), (WIDTH//2-100, HEIGHT//2))
        pygame.display.flip()

if __name__ == "__main__":
    main()