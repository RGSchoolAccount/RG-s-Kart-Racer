import pygame
import math

pygame.init()

# Screen and clock setup
WIDTH = 640
HEIGHT = 480
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("RG's Kart Racer!")
clock = pygame.time.Clock()

# Fonts
hud_font = pygame.font.SysFont("Arial", 22, bold=True)
title_font = pygame.font.SysFont("Arial", 44, bold=True)
menu_font = pygame.font.SysFont("Arial", 24)

# Load track and set up hitboxes
track = pygame.image.load("track.png").convert()
track_w, track_h = track.get_size()
checkpoint = pygame.Rect(400, 200, 140, 40)
finish_line = pygame.Rect(150, 440, 140, 20)

# Game settings
state = "START"
mode = "MANUAL"
TOTAL_LAPS = 3

def reset_game():
    global kart_x, kart_y, angle, drift_angle, speed, max_speed
    global drifting, drift_dir, drift_charge, boost_timer
    global lap, passed_checkpoint, timer, final_time
    kart_x = 220.0
    kart_y = 560.0
    angle = -math.pi / 2
    drift_angle = 0.0
    speed = 0.0
    max_speed = 8.0
    drifting = False
    drift_dir = 0
    drift_charge = 0.0
    boost_timer = 0.0
    lap = 1
    passed_checkpoint = False
    timer = 0.0
    final_time = 0.0

reset_game()
running = True

while running:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if state == "START":
                if event.key == pygame.K_TAB:
                    if mode == "MANUAL":
                        mode = "AUTOMATIC"
                    else:
                        mode = "MANUAL"
                elif event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                    reset_game()
                    state = "PLAYING"

            elif state == "PLAYING":
                if event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                    state = "PAUSED"

            elif state == "PAUSED":
                if event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                    state = "PLAYING"
                elif event.key == pygame.K_r:
                    reset_game()
                    state = "PLAYING"
                elif event.key == pygame.K_m:
                    state = "START"

            elif state == "WIN":
                if event.key == pygame.K_SPACE or event.key == pygame.K_r:
                    reset_game()
                    state = "PLAYING"
                elif event.key == pygame.K_m:
                    state = "START"

    # Start menu screen
    if state == "START":
        screen.fill((30, 30, 40))
        title = title_font.render("RG's KART RACER", True, (255, 215, 0))
        mode_msg = menu_font.render("Drift Setting: " + mode + "  (Press TAB to switch)", True, (0, 220, 255))
        if mode == "MANUAL":
            help_msg = menu_font.render("Arrows to Drive  |  Hold SPACE to Drift & Mini-Turbo", True, (220, 220, 220))
        else:
            help_msg = menu_font.render("Arrows to Drive  |  Tight Handling", True, (220, 220, 220))
        start_msg = menu_font.render("Press SPACE to Start Race", True, (255, 255, 255))

        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 110))
        screen.blit(mode_msg, (WIDTH // 2 - mode_msg.get_width() // 2, 200))
        screen.blit(help_msg, (WIDTH // 2 - help_msg.get_width() // 2, 250))
        screen.blit(start_msg, (WIDTH // 2 - start_msg.get_width() // 2, 330))

    else:
        if state == "PLAYING":
            timer += dt
            keys = pygame.key.get_pressed()

            # Check track surface colour under the kart
            px = int(kart_x)
            py = int(kart_y)
            if px >= 0 and px < track_w and py >= 0 and py < track_h:
                colour = track.get_at((px, py))[:3]
            else:
                colour = (0, 0, 0)

            if colour == (34, 139, 34):
                max_speed = 3.0
            elif colour == (255, 255, 0):
                boost_timer = 0.6
                max_speed = 13.0
                speed = 13.0
            elif colour == (255, 0, 0):
                speed = -speed * 0.5
                drifting = False
                drift_charge = 0.0
            else:
                max_speed = 8.0

            # Boost timer countdown
            if boost_timer > 0:
                boost_timer -= dt
                max_speed = 12.5
                if speed < 12.5:
                    speed = 12.5

            # Acceleration and braking
            if keys[pygame.K_UP]:
                speed += 0.2
            elif keys[pygame.K_DOWN]:
                speed -= 0.2
            else:
                speed *= 0.95

            if speed > max_speed:
                speed = max_speed
            if speed < -3.0:
                speed = -3.0

            # Steering and drifting
            left = keys[pygame.K_LEFT]
            right = keys[pygame.K_RIGHT]

            if mode == "MANUAL":
                if keys[pygame.K_SPACE] and speed > 4.5:
                    if drifting == False:
                        if left:
                            drifting = True
                            drift_dir = -1
                        elif right:
                            drifting = True
                            drift_dir = 1
                else:
                    if drifting == True:
                        if drift_charge >= 1.8:
                            boost_timer = 1.0
                        elif drift_charge >= 0.8:
                            boost_timer = 0.55
                    drifting = False
                    drift_dir = 0
                    drift_charge = 0.0

                if drifting == True:
                    if (drift_dir == -1 and left) or (drift_dir == 1 and right):
                        drift_charge += dt * 1.6
                    else:
                        drift_charge += dt

                    angle += 0.045 * drift_dir
                    if left:
                        angle -= 0.025
                    if right:
                        angle += 0.025
                    drift_angle = 0.35 * drift_dir
                else:
                    drift_angle = 0.0
                    if abs(speed) > 0.1:
                        if speed > 0:
                            steer_dir = 1
                        else:
                            steer_dir = -1
                        if left:
                            angle -= 0.038 * steer_dir
                        if right:
                            angle += 0.038 * steer_dir
            else:
                drifting = False
                drift_angle = 0.0
                if abs(speed) > 0.1:
                    if speed > 0:
                        steer_dir = 1
                    else:
                        steer_dir = -1
                    if left:
                        angle -= 0.062 * steer_dir
                    if right:
                        angle += 0.062 * steer_dir

            # Move kart and keep inside track borders
            kart_x += math.cos(angle) * speed
            kart_y += math.sin(angle) * speed

            if kart_x < 5:
                kart_x = 5
            elif kart_x > track_w - 5:
                kart_x = track_w - 5

            if kart_y < 5:
                kart_y = 5
            elif kart_y > track_h - 5:
                kart_y = track_h - 5

            # Checkpoints and laps
            if checkpoint.collidepoint(kart_x, kart_y):
                passed_checkpoint = True

            if finish_line.collidepoint(kart_x, kart_y) and passed_checkpoint == True:
                passed_checkpoint = False
                if lap < TOTAL_LAPS:
                    lap += 1
                else:
                    final_time = timer
                    state = "WIN"

        # Draw track and kart
        screen.fill((255, 0, 0))
        screen.blit(track, (-kart_x + WIDTH // 2, -kart_y + HEIGHT // 2))

        cx = WIDTH // 2
        cy = HEIGHT // 2
        visual_angle = angle + drift_angle

        if drifting == True and mode == "MANUAL":
            sx = int(cx - math.cos(visual_angle) * 18)
            sy = int(cy - math.sin(visual_angle) * 18)
            if drift_charge >= 1.8:
                pygame.draw.circle(screen, (255, 140, 0), (sx, sy), 9)
            elif drift_charge >= 0.8:
                pygame.draw.circle(screen, (0, 200, 255), (sx, sy), 7)
            else:
                pygame.draw.circle(screen, (255, 255, 255), (sx, sy), 5)

        pygame.draw.circle(screen, (0, 100, 255), (cx, cy), 14)
        front_x = cx + math.cos(visual_angle) * 22
        front_y = cy + math.sin(visual_angle) * 22
        pygame.draw.line(screen, (255, 255, 255), (cx, cy), (front_x, front_y), 3)

        # Draw HUD
        screen.blit(hud_font.render("Lap: " + str(lap) + " / " + str(TOTAL_LAPS), True, (255, 255, 255)), (20, 20))
        screen.blit(hud_font.render("Time: " + str(round(timer, 2)) + "s", True, (255, 255, 255)), (20, 50))
        screen.blit(hud_font.render("Drift: " + mode, True, (0, 220, 255)), (20, 80))

        # Pause and Win overlays
        if state == "PAUSED" or state == "WIN":
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(170)
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))

            if state == "PAUSED":
                t1 = title_font.render("GAME PAUSED", True, (255, 255, 255))
                t2 = menu_font.render("P - Resume   |   R - Restart   |   M - Main Menu", True, (220, 220, 220))
                screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, 160))
                screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, 250))
            else:
                t1 = title_font.render("RACE COMPLETE!", True, (255, 215, 0))
                t2 = menu_font.render("Final Time: " + str(round(final_time, 2)) + " seconds", True, (255, 255, 255))
                t3 = menu_font.render("SPACE - Play Again   |   M - Main Menu", True, (220, 220, 220))
                screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, 140))
                screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, 220))
                screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, 290))

    pygame.display.flip()

pygame.quit()
