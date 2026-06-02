import pygame
import sys
import random
import os
from pygame import mixer

# Setup 
pygame.init()
mixer.init()

# Retry State 
retry_count = 0
last_failed_level = 1

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Level Time Challenge Game")

WHITE, RED, GREEN, BLUE, BLACK = (255,255,255), (255,0,0), (0,255,0), (0,0,255), (0,0,0)

clock = pygame.time.Clock()
FPS = 60

# Load Assets 
background = pygame.image.load('assets/images/background.jpg')
background = pygame.transform.scale(background, (WIDTH, HEIGHT))

start_bg = pygame.image.load('assets/images/start_bg.jpg')
start_bg = pygame.transform.scale(start_bg, (WIDTH, HEIGHT))

player_image = pygame.transform.scale(pygame.image.load('assets/images/player_sprite.png'), (50, 50))
enemy_image = pygame.transform.scale(pygame.image.load('assets/images/enemy_sprite.jpg'), (40, 40))

mixer.music.load('assets/sounds/background_music.mp3')
collision_sound = mixer.Sound('assets/sounds/collision_wav.mp3')
start_sound = mixer.Sound('assets/sounds/game_wav.mp3')
win_sound = mixer.Sound('assets/sounds/win_wav.mp3')
lose_sound = mixer.Sound('assets/sounds/lose_wav.mp3')

mixer.music.play(-1)

# Fonts 
score_font = pygame.font.SysFont("Arial", 30, bold=True)
level_font = pygame.font.SysFont("Arial", 30)
win_font = pygame.font.SysFont("Arial", 48, bold=True)
input_font = pygame.font.SysFont("Arial", 36)
button_font = pygame.font.SysFont("Arial", 32)

# Game Constants 
TARGET_SCORES = {1: 15, 2: 25, 3: 35}
TIME_LIMITS = {1: 30000, 2: 40000, 3: 50000}
MAX_LEVEL = 3

# Score Storage 
SCORES_DIR = "data"
SCORES_FILE = os.path.join(SCORES_DIR, "scores.txt")

if not os.path.exists(SCORES_DIR):
    os.makedirs(SCORES_DIR)

def load_scores():
    scores = {}
    if os.path.exists(SCORES_FILE):
        with open(SCORES_FILE, "r") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 4:
                    name, level, score, time_used = parts
                    level_num = int(level.replace("Level ", ""))
                    scores[level_num] = {
                        "name": name,
                        "score": int(score.replace("Score: ", "")),
                        "time": int(time_used.replace("Time: ", ""))
                    }
    return scores

def save_score(name, level, score, time_used):
    with open(SCORES_FILE, "a") as f:
        f.write(f"{name},Level {level},Score: {score},Time: {time_used}\n")

def player_passed(level, time_used, scores):
    if level not in scores:
        return True
    return time_used < scores[level]["time"]

# Sprites 
class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = player_image
        self.rect = self.image.get_rect(center=(WIDTH//2, HEIGHT//2))
        self.speed = 5

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] and self.rect.right < WIDTH:
            self.rect.x += self.speed
        if keys[pygame.K_UP] and self.rect.top > 0:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN] and self.rect.bottom < HEIGHT:
            self.rect.y += self.speed

class Enemy(pygame.sprite.Sprite):
    def __init__(self, level, player_rect):
        super().__init__()
        self.image = enemy_image
        self.rect = self.image.get_rect()
        self.speed = level + 2
        self.spawn_away(player_rect)

    def spawn_away(self, player_rect):
        while True:
            self.rect.x = random.randint(0, WIDTH - self.rect.width)
            self.rect.y = random.randint(0, HEIGHT - self.rect.height)
            if not self.rect.colliderect(player_rect.inflate(100, 100)):
                break

    def update(self):
        self.rect.x += self.speed
        if self.rect.left > WIDTH:
            self.rect.right = 0
            self.rect.y = random.randint(0, HEIGHT - self.rect.height)

#  UI Helpers 
def draw_button(rect, text,color=BLUE):
    pygame.draw.rect(screen, color, rect)
    pygame.draw.rect(screen, WHITE, rect, 2)
    label = button_font.render(text, True, BLACK)
    screen.blit(label, label.get_rect(center=rect.center))

def level_complete_screen(level, score, time_used, best_record, is_final):
    mixer.music.stop()
    win_sound.play()
    next_btn = pygame.Rect(300, 420, 120, 50)
    quit_btn = pygame.Rect(450, 420, 120, 50)

    while True:
        screen.blit(background, (0, 0))
        screen.blit(win_font.render(f"Level {level} Complete!", True, GREEN), (180, 100))
        screen.blit(score_font.render(f"Your Score: {score}", True, WHITE), (280, 200))
        screen.blit(score_font.render(f"Time Used: {time_used}s", True, WHITE), (280, 240))

        if best_record:
            screen.blit(score_font.render(f"Best: {best_record['name']} - {best_record['time']}s", True, RED), (200, 300))

        if not is_final:
            draw_button(next_btn, "Next")
        draw_button(quit_btn, "Quit")
        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if quit_btn.collidepoint(e.pos):
                    pygame.quit(); sys.exit()
                if not is_final and next_btn.collidepoint(e.pos):
                    win_sound.stop()
                    mixer.music.play(-1)
                    return

def game_over_screen(message="You Lost!", attempts_left=None):
    mixer.music.stop()
    lose_sound.play()
    restart_b = pygame.Rect(325, 400, 150, 50)
    quit_b = pygame.Rect(500, 400, 100, 50)
    waiting = True

    while waiting:
        screen.blit(background, (0, 0))

        text_surface = win_font.render(message, True, RED)
        text_rect = text_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 100))
        screen.blit(text_surface, text_rect)

        if attempts_left is not None:
            attempts_text = score_font.render(f"Attempts Left: {attempts_left}", True, WHITE)
            screen.blit(attempts_text, (WIDTH // 2 - attempts_text.get_width() // 2, HEIGHT // 2))

        draw_button(restart_b, "Retry")
        draw_button(quit_b, "Quit")
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if restart_b.collidepoint(event.pos):
                    waiting = False
                if quit_b.collidepoint(event.pos):
                    pygame.quit(); sys.exit()

    lose_sound.stop()
    mixer.music.play(-1)
    return True



#  Screens 
def start_screen():
    name = ""
    entering = True
    input_box = pygame.Rect(250, 250, 300, 50)
    start_btn = pygame.Rect(350, 330, 120, 50)

    mixer.music.stop()
    start_sound.play(-1)  # Play looped start screen music

    while entering:
        screen.blit(start_bg, (0, 0))
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN and name.strip():
                    start_sound.stop()
                    mixer.music.play(-1)
                    return name.strip()
                elif e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif len(name) < 12:
                    name += e.unicode
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if start_btn.collidepoint(e.pos) and name.strip():
                    start_sound.stop()
                    mixer.music.play(-1)
                    return name.strip()

        pygame.draw.rect(screen, BLACK, input_box, 2)
        name_surface = input_font.render(name, True, BLACK)
        screen.blit(input_font.render("Enter your name:", True, BLACK), (250, 200))
        screen.blit(name_surface, (input_box.x + 10, input_box.y + 5))
        draw_button(start_btn, "Start",color=GREEN) 
        pygame.display.flip()


# Game Logic
def game_loop(player_name, start_from_level=1):
    global retry_count  # Needed to track across game loops
    current_level = start_from_level
    scores = load_scores()

    while current_level <= MAX_LEVEL:
        score = 0
        start_ticks = pygame.time.get_ticks()
        player = Player()
        enemy = Enemy(current_level, player.rect)
        all_sprites = pygame.sprite.Group(player, enemy)

        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit()

            if pygame.sprite.collide_rect(player, enemy):
                collision_sound.play()
                score += 1
                enemy.spawn_away(player.rect)

            if score >= TARGET_SCORES[current_level]:
                break

            time_used_ms = pygame.time.get_ticks() - start_ticks
            if time_used_ms >= TIME_LIMITS[current_level]:
                # Show how many attempts will be left AFTER this failure
                attempts_left = max(0, 2 - (retry_count + 1))
                if game_over_screen("Time's up!", attempts_left=attempts_left):
                    return True, current_level  # Retry same level
                else:
                    return False, None  # User quit

            all_sprites.update()
            screen.blit(background, (0, 0))
            all_sprites.draw(screen)

            time_left = max(0, (TIME_LIMITS[current_level] - (pygame.time.get_ticks() - start_ticks)) // 1000)
            screen.blit(score_font.render(f"{player_name} Score: {score}", True, RED), (10, 10))
            screen.blit(score_font.render(f"Level: {current_level}", True, GREEN), (350, 10))
            screen.blit(score_font.render(f"Target: {TARGET_SCORES[current_level]}", True, WHITE), (10, 50))
            screen.blit(score_font.render(f"Time Left: {time_left}s", True, RED), (600, 10))
            pygame.display.flip()
            clock.tick(FPS)

        time_used = (pygame.time.get_ticks() - start_ticks) // 1000
        best_record = scores.get(current_level)

        if player_passed(current_level, time_used, scores):
            # Successful completion of level
            save_score(player_name, current_level, TARGET_SCORES[current_level], time_used)
            scores[current_level] = {
                "name": player_name,
                "score": TARGET_SCORES[current_level],
                "time": time_used
            }
            is_final = (current_level == MAX_LEVEL)
            level_complete_screen(current_level, TARGET_SCORES[current_level], time_used, best_record, is_final)
            current_level += 1
            retry_count = 0  #  Reset retry count after passing a level
        else:
            # Failed to beat best time
            attempts_left = max(0, 2 - (retry_count + 1))
            if game_over_screen("Didn't beat best time!", attempts_left=attempts_left):
                return True, current_level
            else:
                return False, None

    return False, None  # Finished all levels successfully




#  Main 
def main():
    global retry_count, last_failed_level

    player_name = start_screen()

    while True:
        restart, failed_level = game_loop(player_name, start_from_level=last_failed_level)

        if restart:
            # Player failed the level
            if failed_level == last_failed_level:
                retry_count += 1
            else:
                retry_count = 1  # New failure at new level
                last_failed_level = failed_level

            if retry_count < 2:
                continue  # Retry the same level
            else:
                # Out of retries
                retry_count = 0
                last_failed_level = 1
                player_name = start_screen()  # Re-enter name
        else:
            # Player completed all levels or quit voluntarily
            retry_count = 0
            last_failed_level = 1
            break


if __name__ == "__main__":
    main()
