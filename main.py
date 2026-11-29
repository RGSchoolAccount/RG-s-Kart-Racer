import pygame
import math

pygame.init()

# Screen setup
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
game_window = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("RG's Kart Racer!")
fps_clock = pygame.time.Clock()

# Fonts for HUD and menus
hud_font = pygame.font.SysFont("Arial", 24, bold=True)
title_font = pygame.font.SysFont("Arial", 44, bold=True)
menu_font = pygame.font.SysFont("Arial", 26)

# Load track image
track_image = pygame.image.load("track.png").convert()
track_width, track_height = track_image.get_size()

# Hitboxes for the checkpoint and finish line
checkpoint_zone = pygame.Rect(710, 480, 140, 40)
finish_line_zone = pygame.Rect(150, 500, 140, 20)

# Game state ("START", "PLAYING", "PAUSED", or "WIN")
game_state = "START"
TOTAL_LAPS = 3

# Function to reset all kart and race values for a new race
def reset_race():
    global kart_x, kart_y, kart_angle, kart_speed, current_max_speed
    global current_lap, halfway_checkpoint_passed, elapsed_seconds, final_race_time
    kart_x = 220.0
    kart_y = 560.0
    kart_angle = -math.pi / 2
    kart_speed = 0.0
    current_max_speed = 8.0
    current_lap = 1
    halfway_checkpoint_passed = False
    elapsed_seconds = 0.0
    final_race_time = 0.0

reset_race()

# Main game loop
game_running = True
while game_running:
    # dt is the time passed since the last frame in seconds (used for the timer)
    dt = fps_clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game_running = False

        # Keyboard shortcuts for switching menus
        if event.type == pygame.KEYDOWN:
            if game_state == "START":
                if event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                    reset_race()
                    game_state = "PLAYING"

            elif game_state == "PLAYING":
                if event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                    game_state = "PAUSED"

            elif game_state == "PAUSED":
                if event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                    game_state = "PLAYING"
                elif event.key == pygame.K_r:
                    reset_race()
                    game_state = "PLAYING"
                elif event.key == pygame.K_m:
                    game_state = "START"

            elif game_state == "WIN":
                if event.key == pygame.K_SPACE or event.key == pygame.K_r:
                    reset_race()
                    game_state = "PLAYING"
                elif event.key == pygame.K_m:
                    game_state = "START"

    # ---------------- START MENU ---------------- #
    if game_state == "START":
        game_window.fill((30, 30, 40))

        title_text = title_font.render("RG's KART RACER", True, (255, 215, 0))
        controls_text = menu_font.render("Arrow Keys to Drive  |  P to Pause", True, (220, 220, 220))
        start_text = menu_font.render("Press SPACE to Start Race", True, (255, 255, 255))

        game_window.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, 130))
        game_window.blit(controls_text, (SCREEN_WIDTH // 2 - controls_text.get_width() // 2, 230))
        game_window.blit(start_text, (SCREEN_WIDTH // 2 - start_text.get_width() // 2, 310))

    # ---------------- PLAYING / PAUSED / WIN ---------------- #
    else:
        # Only update physics and timer while actively playing
        if game_state == "PLAYING":
            elapsed_seconds += dt

            # Check the colour of the track under the kart
            pixel_x = int(kart_x)
            pixel_y = int(kart_y)
            surface_colour = track_image.get_at((pixel_x, pixel_y))[:3]

            if surface_colour == (34, 139, 34):
                current_max_speed = 3.0
            elif surface_colour == (255, 255, 0):
                current_max_speed = 13.0
                kart_speed = 13.0
            elif surface_colour == (255, 0, 0):
                kart_speed = -kart_speed * 0.5
            else:
                current_max_speed = 8.0

            # Controls for speeding up and braking
            pressed_keys = pygame.key.get_pressed()
            if pressed_keys[pygame.K_UP]:
                kart_speed += 0.2
            elif pressed_keys[pygame.K_DOWN]:
                kart_speed -= 0.2
            else:
                kart_speed *= 0.95

            if kart_speed > current_max_speed:
                kart_speed = current_max_speed
            if kart_speed < -3.0:
                kart_speed = -3.0

            # Steering left and right
            if abs(kart_speed) > 0.1:
                if kart_speed > 0:
                    steer_direction = 1
                else:
                    steer_direction = -1

                if pressed_keys[pygame.K_LEFT]:
                    kart_angle -= 0.05 * steer_direction
                if pressed_keys[pygame.K_RIGHT]:
                    kart_angle += 0.05 * steer_direction

            # Update kart position and keep inside track limits
            kart_x += math.cos(kart_angle) * kart_speed
            kart_y += math.sin(kart_angle) * kart_speed

            if kart_x < 5:
                kart_x = 5
            elif kart_x > track_width - 5:
                kart_x = track_width - 5

            if kart_y < 5:
                kart_y = 5
            elif kart_y > track_height - 5:
                kart_y = track_height - 5

            # Checkpoints and lap completion
            if checkpoint_zone.collidepoint(kart_x, kart_y):
                halfway_checkpoint_passed = True

            if finish_line_zone.collidepoint(kart_x, kart_y) and halfway_checkpoint_passed == True:
                halfway_checkpoint_passed = False
                if current_lap < TOTAL_LAPS:
                    current_lap += 1
                else:
                    final_race_time = elapsed_seconds
                    game_state = "WIN"

        # Draw the track and kart in the background (even when paused or won)
        game_window.fill((255, 0, 0))
        offset_x = -kart_x + (SCREEN_WIDTH // 2)
        offset_y = -kart_y + (SCREEN_HEIGHT // 2)
        game_window.blit(track_image, (offset_x, offset_y))

        screen_center_x = SCREEN_WIDTH // 2
        screen_center_y = SCREEN_HEIGHT // 2
        pygame.draw.circle(game_window, (0, 100, 255), (screen_center_x, screen_center_y), 14)

        kart_front_x = screen_center_x + math.cos(kart_angle) * 22
        kart_front_y = screen_center_y + math.sin(kart_angle) * 22
        pygame.draw.line(game_window, (255, 255, 255), (screen_center_x, screen_center_y), (kart_front_x, kart_front_y), 3)

        # Draw HUD
        lap_label = hud_font.render("Lap: " + str(current_lap) + " / " + str(TOTAL_LAPS), True, (255, 255, 255))
        time_label = hud_font.render("Time: " + str(round(elapsed_seconds, 2)) + "s", True, (255, 255, 255))
        game_window.blit(lap_label, (20, 20))
        game_window.blit(time_label, (20, 50))

        # ---------------- PAUSE OVERLAY ---------------- #
        if game_state == "PAUSED":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(160)
            overlay.fill((0, 0, 0))
            game_window.blit(overlay, (0, 0))

            pause_title = title_font.render("GAME PAUSED", True, (255, 255, 255))
            resume_text = menu_font.render("P - Resume   |   R - Restart   |   M - Main Menu", True, (220, 220, 220))
            game_window.blit(pause_title, (SCREEN_WIDTH // 2 - pause_title.get_width() // 2, 160))
            game_window.blit(resume_text, (SCREEN_WIDTH // 2 - resume_text.get_width() // 2, 250))

        # ---------------- WIN SCREEN OVERLAY ---------------- #
        elif game_state == "WIN":
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            game_window.blit(overlay, (0, 0))

            win_title = title_font.render("RACE COMPLETE!", True, (255, 215, 0))
            final_time_text = menu_font.render("Final Time: " + str(round(final_race_time, 2)) + " seconds", True, (255, 255, 255))
            again_text = menu_font.render("SPACE - Play Again   |   M - Main Menu", True, (220, 220, 220))

            game_window.blit(win_title, (SCREEN_WIDTH // 2 - win_title.get_width() // 2, 140))
            game_window.blit(final_time_text, (SCREEN_WIDTH // 2 - final_time_text.get_width() // 2, 220))
            game_window.blit(again_text, (SCREEN_WIDTH // 2 - again_text.get_width() // 2, 290))

    pygame.display.flip()

pygame.quit()
