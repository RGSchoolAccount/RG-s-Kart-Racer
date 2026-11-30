import pygame
import json
import math

pygame.init()

# Screen and fonts
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("RG's Kart Racer - Track Maker")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 18, bold=True)
big_font = pygame.font.SysFont("Arial", 28, bold=True)


TRACK_W, TRACK_H = 1000, 1000
track = pygame.Surface((TRACK_W, TRACK_H))


RED = (255, 0, 0)         # Wall
GREEN = (34, 139, 34)     # Grass
GREY = (100, 100, 100)    # Road
YELLOW = (255, 255, 0)    # Boost pad
WHITE = (255, 255, 255)   # Start/Finish line

def clear_track():
    track.fill(RED)
    pygame.draw.rect(track, GREEN, (40, 40, TRACK_W - 80, TRACK_H - 80))

clear_track()


cam_x, cam_y = 0, 0
tool = "ROAD"          # ROAD, GRASS, WALL, BOOST, FINISH, CHECKPOINT
brush_radius = 65
start_angle_deg = -90  # -90 = Up, 0 = Right, 90 = Down, 180 = Left

# Track metadata 
finish_rect = pygame.Rect(150, 500, 140, 30)
checkpoint_rect = pygame.Rect(700, 450, 160, 100)
kart_start = [220.0, 560.0]

status_msg = "Draw your track! Place Start Line (5) & Checkpoint (6), then press S to Save."
status_timer = 0.0

def draw_smooth_line(surface, color, start, end, radius):
    """Draws connected circles so fast mouse drags don't leave gaps."""
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    dist = max(1, int(math.hypot(dx, dy)))
    for i in range(dist + 1):
        x = int(start[0] + dx * (i / dist))
        y = int(start[1] + dy * (i / dist))
        pygame.draw.circle(surface, color, (x, y), radius)

last_mouse_world = None
running = True

while running:
    dt = clock.tick(60) / 1000.0
    if status_timer > 0:
        status_timer -= dt

    # Camera panning with Arrow keys or WASD
    keys = pygame.key.get_pressed()
    pan_speed = 500 * dt
    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        cam_x -= pan_speed
    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        cam_x += pan_speed
    if keys[pygame.K_UP] or keys[pygame.K_w]:
        cam_y -= pan_speed
    if keys[pygame.K_DOWN] or keys[pygame.K_s] and not (keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]):
        cam_y += pan_speed

    cam_x = max(0, min(TRACK_W - WIDTH, cam_x))
    cam_y = max(0, min(TRACK_H - HEIGHT, cam_y))

    mx, my = pygame.mouse.get_pos()
    world_x = int(mx + cam_x)
    world_y = int(my + cam_y)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Scroll wheel adjusts brush size
        elif event.type == pygame.MOUSEWHEEL:
            brush_radius = max(15, min(120, brush_radius + event.y * 5))

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                tool = "ROAD"
            elif event.key == pygame.K_2:
                tool = "GRASS"
            elif event.key == pygame.K_3:
                tool = "WALL"
            elif event.key == pygame.K_4:
                tool = "BOOST"
            elif event.key == pygame.K_5:
                tool = "FINISH"
            elif event.key == pygame.K_6:
                tool = "CHECKPOINT"
            elif event.key == pygame.K_r:
                # Rotate start direction 90 degrees
                start_angle_deg = (start_angle_deg + 90) % 360
                if start_angle_deg > 180:
                    start_angle_deg -= 360
            elif event.key == pygame.K_c:
                clear_track()
                status_msg = "Canvas cleared!"
                status_timer = 2.5
            elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                # Bake the white finish line onto the track image before saving
                final_surface = track.copy()
                pygame.draw.rect(final_surface, WHITE, finish_rect)
                pygame.image.save(final_surface, "track.png")

                # Save spawn, angle, finish line, and checkpoint data
                track_data = {
                    "kart_x": kart_start[0],
                    "kart_y": kart_start[1],
                    "angle": math.radians(start_angle_deg),
                    "finish_line": [finish_rect.x, finish_rect.y, finish_rect.w, finish_rect.h],
                    "checkpoint": [checkpoint_rect.x, checkpoint_rect.y, checkpoint_rect.w, checkpoint_rect.h]
                }
                with open("track_data.json", "w") as f:
                    json.dump(track_data, f, indent=4)

                status_msg = "SAVED! track.png & track_data.json updated!"
                status_timer = 4.0

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if my > 75:  # Ignore clicks on top toolbar
                if tool == "FINISH":
                    if start_angle_deg in (-90, 90):
                        finish_rect = pygame.Rect(world_x - 70, world_y - 12, 140, 24)
                    else:
                        finish_rect = pygame.Rect(world_x - 12, world_y - 70, 24, 140)
                    # Place kart slightly behind the finish line based on facing angle
                    rad = math.radians(start_angle_deg)
                    kart_start = [world_x - math.cos(rad) * 55, world_y - math.sin(rad) * 55]
                elif tool == "CHECKPOINT":
                    checkpoint_rect = pygame.Rect(world_x - 80, world_y - 80, 160, 160)

    # Continuous painting while holding Left Mouse Button
    mouse_buttons = pygame.mouse.get_pressed()
    if mouse_buttons[0] and my > 75:
        if tool in ("ROAD", "GRASS", "WALL", "BOOST"):
            color_map = {"ROAD": GREY, "GRASS": GREEN, "WALL": RED, "BOOST": YELLOW}
            start_pt = last_mouse_world if last_mouse_world else (world_x, world_y)
            draw_smooth_line(track, color_map[tool], start_pt, (world_x, world_y), brush_radius)
            # Keep outer 40px red border intact
            pygame.draw.rect(track, RED, (0, 0, TRACK_W, TRACK_H), 40)
        last_mouse_world = (world_x, world_y)
    else:
        last_mouse_world = None

    # --- RENDER ---
    screen.fill((20, 20, 25))
    screen.blit(track, (-cam_x, -cam_y))

    # Draw Finish Line preview
    f_screen = finish_rect.move(-cam_x, -cam_y)
    pygame.draw.rect(screen, WHITE, f_screen)
    pygame.draw.rect(screen, (0, 0, 0), f_screen, 2)

    # Draw Kart Spawn & Facing Arrow preview
    kx, ky = int(kart_start[0] - cam_x), int(kart_start[1] - cam_y)
    rad = math.radians(start_angle_deg)
    pygame.draw.circle(screen, (0, 100, 255), (kx, ky), 14)
    pygame.draw.line(screen, WHITE, (kx, ky), (kx + math.cos(rad) * 26, ky + math.sin(rad) * 26), 3)

    # Draw Checkpoint preview (translucent cyan box)
    cp_surf = pygame.Surface((checkpoint_rect.w, checkpoint_rect.h), pygame.SRCALPHA)
    cp_surf.fill((0, 220, 255, 80))
    screen.blit(cp_surf, (checkpoint_rect.x - cam_x, checkpoint_rect.y - cam_y))
    pygame.draw.rect(screen, (0, 220, 255), checkpoint_rect.move(-cam_x, -cam_y), 2)

    # Draw Brush Cursor Preview
    if my > 75 and tool in ("ROAD", "GRASS", "WALL", "BOOST"):
        pygame.draw.circle(screen, WHITE, (mx, my), brush_radius, 2)

    # Top HUD Toolbar
    pygame.draw.rect(screen, (30, 30, 40), (0, 0, WIDTH, 75))
    pygame.draw.line(screen, (80, 80, 100), (0, 75), (WIDTH, 75), 2)

    tools_text = "[1] Road   [2] Grass   [3] Wall   [4] Boost   [5] Start Line   [6] Checkpoint"
    controls_text = f"Tool: {tool} | Brush: {brush_radius}px (Scroll) | [R] Rotate Start | [C] Clear | [ENTER] Save Track"
    screen.blit(font.render(tools_text, True, (255, 215, 0)), (15, 10))
    screen.blit(font.render(controls_text, True, (220, 220, 220)), (15, 38))

    if status_timer > 0:
        msg_surf = font.render(status_msg, True, (0, 255, 140))
        pygame.draw.rect(screen, (0, 0, 0), (10, HEIGHT - 35, msg_surf.get_width() + 20, 28))
        screen.blit(msg_surf, (20, HEIGHT - 32))

    pygame.display.flip()

pygame.quit()
