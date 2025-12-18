import pygame
import sys
import random

# =========================
# CONFIGURAÇÕES
# =========================
WIDTH, HEIGHT = 1366, 768
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY  = (180, 180, 180)
RED_LIGHT   = (255, 50, 50)
RED_DARK    = (150, 0, 0)
BLUE_LIGHT  = (50, 50, 255)
BLUE_DARK   = (0, 0, 150)

SPEED_INCREASE = 1.05

MENU = 0
GAME = 1
GAME_OVER = 2

# =========================
# INICIALIZAÇÃO
# =========================
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SRCALPHA)
pygame.display.set_caption(".Pyng Pong")
clock = pygame.time.Clock()

font_title = pygame.font.SysFont(None, 100)
font_text  = pygame.font.SysFont(None, 48)

particles = []
ball_trail = []

shake_duration = 0
shake_magnitude = 5
offset_x = 0
offset_y = 0

# =========================
# FUNÇÕES GRÁFICAS BÁSICAS
# =========================
def lerp_color(c1, c2, t):
    t = max(0, min(1, t))
    r = int(c1[0] + (c2[0] - c1[0]) * t)
    g = int(c1[1] + (c2[1] - c1[1]) * t)
    b = int(c1[2] + (c2[2] - c1[2]) * t)
    return (r, g, b)

def trigger_shake(duration=15):
    global shake_duration
    shake_duration = duration

def draw_pixel(surface, x, y, color=WHITE):
    x, y = int(x + offset_x), int(y + offset_y)
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        if len(color) == 3: color = color + (255,)
        surface.set_at((x, y), color)

# =========================
# ANTI-ALIASING
# =========================
def plot_wu(surface, x, y, c, brightness):
    c = list(c)
    if len(c) == 3: c.append(255)
    c[3] = int(brightness * 255)
    draw_pixel(surface, x, y, tuple(c))

def draw_line_wu(x1, y1, x2, y2, color=WHITE):
    x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
    steep = abs(y2 - y1) > abs(x2 - x1)
    if steep:
        x1, y1 = y1, x1; x2, y2 = y2, x2
    if x1 > x2:
        x1, x2 = x2, x1; y1, y2 = y2, y1

    dx = x2 - x1
    dy = y2 - y1
    gradient = dy / dx if dx != 0 else 1.0

    xend = round(x1)
    yend = y1 + gradient * (xend - x1)
    xgap = 1 - (x1 + 0.5) % 1
    xpxl1, ypxl1 = int(xend), int(yend)
    
    if steep:
        plot_wu(screen, ypxl1, xpxl1, color, (1 - (yend % 1)) * xgap)
        plot_wu(screen, ypxl1 + 1, xpxl1, color, (yend % 1) * xgap)
    else:
        plot_wu(screen, xpxl1, ypxl1, color, (1 - (yend % 1)) * xgap)
        plot_wu(screen, xpxl1, ypxl1 + 1, color, (yend % 1) * xgap)

    intery = yend + gradient
    xend = round(x2)
    yend = y2 + gradient * (xend - x2)
    xgap = (x2 + 0.5) % 1
    xpxl2, ypxl2 = int(xend), int(yend)

    if steep:
        plot_wu(screen, ypxl2, xpxl2, color, (1 - (yend % 1)) * xgap)
        plot_wu(screen, ypxl2 + 1, xpxl2, color, (yend % 1) * xgap)
    else:
        plot_wu(screen, xpxl2, ypxl2, color, (1 - (yend % 1)) * xgap)
        plot_wu(screen, xpxl2, ypxl2 + 1, color, (yend % 1) * xgap)

    if steep:
        for x in range(xpxl1 + 1, xpxl2):
            plot_wu(screen, int(intery), x, color, 1 - (intery % 1))
            plot_wu(screen, int(intery) + 1, x, color, intery % 1)
            intery += gradient
    else:
        for x in range(xpxl1 + 1, xpxl2):
            plot_wu(screen, x, int(intery), color, 1 - (intery % 1))
            plot_wu(screen, x, int(intery) + 1, color, intery % 1)
            intery += gradient

# =========================
# BRESENHAM & SCANLINE
# =========================
def draw_line(x1, y1, x2, y2, color=WHITE):
    x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    x, y = x1, y1
    sx = 1 if x2 > x1 else -1
    sy = 1 if y2 > y1 else -1

    if dx > dy:
        err = dx / 2
        while x != x2:
            draw_pixel(screen, x, y, color)
            err -= dy
            if err < 0: y += sy; err += dx
            x += sx
    else:
        err = dy / 2
        while y != y2:
            draw_pixel(screen, x, y, color)
            err -= dx
            if err < 0: x += sx; err += dy
            y += sy
    draw_pixel(screen, x, y, color)

def fill_rect_gradient(x, y, w, h, color_top, color_bottom):
    for iy in range(int(y), int(y + h)):
        t = (iy - y) / h 
        current_color = lerp_color(color_top, color_bottom, t)
        draw_line(x, iy, x + w, iy, current_color)

def fill_rect_scanline(x, y, w, h, color=WHITE):
    for iy in range(int(y), int(y + h)):
        draw_line(x, iy, x + w, iy, color)

def fill_circle_scanline(cx, cy, r, color=WHITE):
    x = 0
    y = r
    d = 1 - r
    while x <= y:
        draw_line(cx - x, cy + y, cx + x, cy + y, color)
        draw_line(cx - x, cy - y, cx + x, cy - y, color)
        draw_line(cx - y, cy + x, cx + y, cy + x, color)
        draw_line(cx - y, cy - x, cx + y, cy - x, color)
        if d < 0: d += 2 * x + 3
        else: d += 2 * (x - y) + 5; y -= 1
        x += 1

# =========================
# SISTEMA DE PARTÍCULAS
# =========================
def create_particles(x, y, color, count=40):
    for _ in range(count):
        particles.append({
            'x': x, 'y': y,
            'dx': random.uniform(-6, 6), 
            'dy': random.uniform(-6, 6),
            'life': random.randint(20, 45),
            'max_life': 45,
            'color': color,
            'size': random.randint(3, 5)
        })

def update_and_draw_particles():
    for p in particles[:]:
        p['x'] += p['dx']
        p['y'] += p['dy']
        p['life'] -= 1
        
        t = p['life'] / p['max_life']
        faded_color = lerp_color(BLACK, p['color'], t)
        
        fill_rect_scanline(p['x'], p['y'], p['size'], p['size'], faded_color)
        
        if p['life'] <= 0:
            particles.remove(p)

# =========================
# LÓGICA DO JOGO
# =========================
paddle_height = 100 
paddle_width = 15

def reset_game():
    global left_paddle_y, right_paddle_y
    global ball_x, ball_y, ball_dx, ball_dy, loser
    global particles, ball_trail, shake_duration, offset_x, offset_y

    left_paddle_y = HEIGHT // 2 - paddle_height // 2
    right_paddle_y = left_paddle_y
    ball_x, ball_y = WIDTH // 2, HEIGHT // 2
    
    ball_dx, ball_dy = 9, 9 
    
    loser = None
    particles.clear()
    ball_trail.clear()
    shake_duration = 0
    offset_x, offset_y = 0, 0

reset_game()

def draw_paddle(x, y, color_light, color_dark):
    fill_rect_gradient(x + 1, y + 1, paddle_width - 1, paddle_height - 1, color_light, color_dark)
    draw_line(x, y, x, y + paddle_height, color_light)
    draw_line(x + paddle_width, y, x + paddle_width, y + paddle_height, color_light)
    draw_line(x, y, x + paddle_width, y, color_light)
    draw_line(x, y + paddle_height, x + paddle_width, y + paddle_height, color_light)

def draw_ball(x, y):
    for i, (tx, ty) in enumerate(ball_trail):
        fade = (i + 1) / len(ball_trail)
        trail_color = lerp_color(BLACK, WHITE, fade * 0.4)
        fill_circle_scanline(tx, ty, 6, trail_color)

    fill_circle_scanline(x, y, 10, WHITE)
    draw_line_wu(x-10, y, x+10, y, WHITE)

def draw_net():
    for i in range(0, HEIGHT, 30):
        draw_line_wu(WIDTH // 2, i, WIDTH // 2, i + 15, GRAY)

# =========================
# UI
# =========================
def draw_button(rect, text):
    pygame.draw.rect(screen, GRAY, rect, 2)
    label = font_text.render(text, True, WHITE)
    screen.blit(label, label.get_rect(center=rect.center))

def menu_screen():
    title = font_title.render(".Pyng Pong", True, WHITE)
    subtitle = font_text.render("por Guilherme Miranda", True, GRAY)

    screen.blit(title, title.get_rect(center=(WIDTH//2 + offset_x, HEIGHT//4 + offset_y)))
    screen.blit(subtitle, subtitle.get_rect(center=(WIDTH//2 + offset_x, HEIGHT//4 + 80 + offset_y)))

    play_btn = pygame.Rect(WIDTH//2 - 100 + offset_x, HEIGHT//2 + offset_y, 200, 60)
    quit_btn = pygame.Rect(WIDTH//2 - 100 + offset_x, HEIGHT//2 + 80 + offset_y, 200, 60)

    draw_button(play_btn, "Jogar")
    draw_button(quit_btn, "Sair")
    return play_btn, quit_btn

def game_over_screen():
    if loser == 'left':
        color_word, color = 'Vermelho', RED_LIGHT
    else:
        color_word, color = 'Azul', BLUE_LIGHT

    prefix = font_title.render('Jogador ', True, WHITE)
    colored = font_title.render(color_word, True, color)
    suffix = font_title.render(' perdeu!', True, WHITE)

    total_w = prefix.get_width() + colored.get_width() + suffix.get_width()
    y_pos = HEIGHT // 3
    x_pos = WIDTH // 2 - total_w // 2

    screen.blit(prefix, (x_pos + offset_x, y_pos + offset_y))
    x_pos += prefix.get_width()
    screen.blit(colored, (x_pos + offset_x, y_pos + offset_y))
    x_pos += colored.get_width()
    screen.blit(suffix, (x_pos + offset_x, y_pos + offset_y))

    restart_btn = pygame.Rect(WIDTH//2 - 100 + offset_x, HEIGHT//2 + offset_y, 200, 60)
    quit_btn = pygame.Rect(WIDTH//2 - 100 + offset_x, HEIGHT//2 + 80 + offset_y, 200, 60)

    draw_button(restart_btn, "Reiniciar")
    draw_button(quit_btn, "Sair")
    return restart_btn, quit_btn

# =========================
# MAIN LOOP
# =========================
state = MENU
running = True

while running:
    clock.tick(FPS)
    screen.fill(BLACK)

    if shake_duration > 0:
        offset_x = random.randint(-shake_magnitude, shake_magnitude)
        offset_y = random.randint(-shake_magnitude, shake_magnitude)
        shake_duration -= 1
    else:
        offset_x, offset_y = 0, 0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            if state == MENU:
                if play_button.collidepoint(mouse_pos):
                    reset_game()
                    state = GAME
                if quit_button.collidepoint(mouse_pos):
                    running = False
            elif state == GAME_OVER:
                if restart_button.collidepoint(mouse_pos):
                    reset_game()
                    state = GAME
                if quit_button.collidepoint(mouse_pos):
                    running = False

    if state == MENU:
        play_button, quit_button = menu_screen()

    elif state == GAME:
        draw_net()
        keys = pygame.key.get_pressed()
        
        paddle_speed = 10
        if keys[pygame.K_w] and left_paddle_y > 10: left_paddle_y -= paddle_speed
        if keys[pygame.K_s] and left_paddle_y < HEIGHT - paddle_height - 10: left_paddle_y += paddle_speed
        if keys[pygame.K_UP] and right_paddle_y > 10: right_paddle_y -= paddle_speed
        if keys[pygame.K_DOWN] and right_paddle_y < HEIGHT - paddle_height - 10: right_paddle_y += paddle_speed

        ball_trail.append((int(ball_x), int(ball_y)))
        if len(ball_trail) > 10: ball_trail.pop(0)

        ball_x += ball_dx
        ball_y += ball_dy

        if ball_y <= 10 or ball_y >= HEIGHT - 10:
            ball_dy *= -1
            create_particles(ball_x, ball_y, WHITE, count=20)

        if ball_x <= 40 and left_paddle_y - 10 <= ball_y <= left_paddle_y + paddle_height + 10:
            ball_dx = -ball_dx * SPEED_INCREASE
            ball_dy *= SPEED_INCREASE
            ball_x = 41
            create_particles(ball_x, ball_y, RED_LIGHT, count=40)
            trigger_shake(5)

        if ball_x >= WIDTH - 40 and right_paddle_y - 10 <= ball_y <= right_paddle_y + paddle_height + 10:
            ball_dx = -ball_dx * SPEED_INCREASE
            ball_dy *= SPEED_INCREASE
            ball_x = WIDTH - 41
            create_particles(ball_x, ball_y, BLUE_LIGHT, count=40)
            trigger_shake(5)

        if ball_x < 0:
            loser = "left"
            state = GAME_OVER
            trigger_shake(40)
        if ball_x > WIDTH:
            loser = "right"
            state = GAME_OVER
            trigger_shake(40)

        draw_paddle(20, left_paddle_y, RED_LIGHT, RED_DARK)
        draw_paddle(WIDTH - 20 - paddle_width, right_paddle_y, BLUE_LIGHT, BLUE_DARK)
        draw_ball(int(ball_x), int(ball_y))
        
    elif state == GAME_OVER:
        restart_button, quit_button = game_over_screen()

    update_and_draw_particles()
    pygame.display.flip()

pygame.quit()
sys.exit()