import math
import pygame
import tracks

TOOLBAR_HEIGHT = 92
PAINT_COLOURS = {"ROAD": tracks.GREY, "GRASS": tracks.GREEN, "WALL": tracks.RED, "BOOST": tracks.YELLOW}


def paint_line(picture, colour, start, end, radius):
    """Draws circles along a line so fast mouse movements don't leave gaps."""
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    distance = max(1, int(math.hypot(dx, dy)))
    for i in range(0, distance + 1, 5):
        x = int(start[0] + dx * i / distance)
        y = int(start[1] + dy * i / distance)
        pygame.draw.circle(picture, colour, (x, y), radius)


def run(screen, clock, number):
    """Edits track number 'number'. Returns True if the window was closed."""
    screen_w, screen_h = screen.get_size()
    font = pygame.font.SysFont("Arial", 18, bold=True)
    pygame.display.set_caption("RG's Kart Racer - Track Maker")

    # Load the track (without the white finish line, so we can move it)
    track = tracks.load_track(number, draw_finish=False)
    picture = track["picture"]
    finish = track["finish"]
    checkpoint = track["checkpoint"]
    kart_x = track["start_x"]
    kart_y = track["start_y"]
    direction = round(math.degrees(track["angle"]) / 90) * 90      # -90 up, 0 right, 90 down, 180 left
    if direction == -180:
        direction = 180

    camera_x = 0
    camera_y = 0
    tool = "ROAD"
    brush = 65
    last_point = None
    message = "Draw your track, then press ENTER to save."
    message_colour = (0, 255, 140)
    message_timer = 4.0
    confirm_reset = False
    confirm_clear = False

    while True:
        dt = clock.tick(60) / 1000
        message_timer -= dt
        keys = pygame.key.get_pressed()
        mouse_x, mouse_y = pygame.mouse.get_pos()
        world_x = int(mouse_x + camera_x)
        world_y = int(mouse_y + camera_y)

        # Move the camera
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            camera_x -= 500 * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            camera_x += 500 * dt
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            camera_y -= 500 * dt
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            camera_y += 500 * dt
        camera_x = max(0, min(tracks.SIZE - screen_w, camera_x))
        camera_y = max(0, min(tracks.SIZE - screen_h, camera_y))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True

            if event.type == pygame.MOUSEWHEEL:
                brush = max(15, min(120, brush + event.y * 5))

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and mouse_y > TOOLBAR_HEIGHT:
                if tool == "FINISH":
                    finish, kart_x, kart_y = tracks.make_start(world_x, world_y, direction)
                elif tool == "CHECKPOINT":
                    checkpoint = pygame.Rect(world_x - 80, world_y - 80, 160, 160)

            if event.type == pygame.KEYDOWN:
                # Pressing any other key cancels a "press again to confirm"
                if event.key != pygame.K_o:
                    confirm_reset = False
                if event.key != pygame.K_c:
                    confirm_clear = False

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
                    # Turn the start line a quarter turn
                    direction += 90
                    if direction > 180:
                        direction -= 360
                    finish, kart_x, kart_y = tracks.make_start(finish.centerx, finish.centery, direction)

                elif event.key == pygame.K_c:
                    if confirm_clear:
                        picture.fill(tracks.RED)
                        pygame.draw.rect(picture, tracks.GREEN, (40, 40, tracks.SIZE - 80, tracks.SIZE - 80))
                        confirm_clear = False
                        message, message_colour, message_timer = "Canvas cleared!", (0, 255, 140), 3
                    else:
                        confirm_clear = True
                        message, message_colour, message_timer = "Press C again to CLEAR everything!", (255, 190, 60), 4

                elif event.key == pygame.K_o:
                    if not tracks.has_original(number):
                        message, message_colour, message_timer = "This is a custom track - no original to restore.", (255, 190, 60), 4
                    elif confirm_reset:
                        tracks.reset_track(number)
                        return run(screen, clock, number)       # reopen the editor with the original track
                    else:
                        confirm_reset = True
                        message, message_colour, message_timer = "Press O again to RESET to the ORIGINAL (edits lost)!", (255, 190, 60), 5

                elif event.key == pygame.K_RETURN:
                    # Check the track makes sense, then save it
                    if checkpoint.colliderect(finish) or checkpoint.collidepoint(kart_x, kart_y):
                        message, message_colour, message_timer = "The checkpoint is touching the start line - move it (tool 6)!", (255, 90, 90), 5
                    elif picture.get_at((int(kart_x), int(kart_y)))[:3] == tracks.RED:
                        message, message_colour, message_timer = "The kart starts inside a wall - move the start line (tool 5)!", (255, 90, 90), 5
                    else:
                        data = {
                            "kart_x": round(kart_x, 1),
                            "kart_y": round(kart_y, 1),
                            "angle": math.radians(direction),
                            "finish_line": [finish.x, finish.y, finish.w, finish.h],
                            "checkpoint": [checkpoint.x, checkpoint.y, checkpoint.w, checkpoint.h],
                        }
                        tracks.save_track(number, picture, data)
                        message, message_colour, message_timer = "SAVED track" + str(number) + "!", (0, 255, 140), 3

                elif event.key == pygame.K_ESCAPE:
                    pygame.display.set_caption("RG's Kart Racer!")
                    return False

        # Paint while the left mouse button is held down
        if pygame.mouse.get_pressed()[0] and mouse_y > TOOLBAR_HEIGHT and tool in PAINT_COLOURS:
            if last_point is None:
                last_point = (world_x, world_y)
            paint_line(picture, PAINT_COLOURS[tool], last_point, (world_x, world_y), brush)
            pygame.draw.rect(picture, tracks.RED, (0, 0, tracks.SIZE, tracks.SIZE), 40)   # keep the red border
            last_point = (world_x, world_y)
        else:
            last_point = None

        # ---------- drawing ----------
        screen.fill((20, 20, 25))
        screen.blit(picture, (-camera_x, -camera_y))

        # finish line
        finish_on_screen = finish.move(-camera_x, -camera_y)
        pygame.draw.rect(screen, tracks.WHITE, finish_on_screen)
        pygame.draw.rect(screen, (0, 0, 0), finish_on_screen, 2)

        # kart start with an arrow showing which way it faces
        arrow = math.radians(direction)
        screen_kart_x = int(kart_x - camera_x)
        screen_kart_y = int(kart_y - camera_y)
        pygame.draw.circle(screen, (0, 100, 255), (screen_kart_x, screen_kart_y), 14)
        pygame.draw.line(screen, tracks.WHITE, (screen_kart_x, screen_kart_y),
                         (screen_kart_x + math.cos(arrow) * 26, screen_kart_y + math.sin(arrow) * 26), 3)

        # checkpoint (see-through blue box)
        box = pygame.Surface((checkpoint.w, checkpoint.h), pygame.SRCALPHA)
        box.fill((0, 220, 255, 80))
        screen.blit(box, (checkpoint.x - camera_x, checkpoint.y - camera_y))
        pygame.draw.rect(screen, (0, 220, 255), checkpoint.move(-camera_x, -camera_y), 2)

        # brush outline
        if mouse_y > TOOLBAR_HEIGHT and tool in PAINT_COLOURS:
            pygame.draw.circle(screen, tracks.WHITE, (mouse_x, mouse_y), brush, 2)

        # toolbar
        pygame.draw.rect(screen, (30, 30, 40), (0, 0, screen_w, TOOLBAR_HEIGHT))
        lines = [
            ("Editing Track " + str(number) + ": " + tracks.track_name(number), (0, 220, 255)),
            ("[1] Road  [2] Grass  [3] Wall  [4] Boost  [5] Start Line  [6] Checkpoint", (255, 215, 0)),
            ("Tool: " + tool + " | Brush: " + str(brush) + " (Scroll) | [R] Rotate Start | [C] Clear", (220, 220, 220)),
            ("[ENTER] Save | [O] Reset to ORIGINAL | [ESC] Back | Move: WASD / Arrows", (220, 220, 220)),
        ]
        for i, (text, colour) in enumerate(lines):
            screen.blit(font.render(text, True, colour), (15, 6 + i * 21))

        if message_timer > 0:
            words = font.render(message, True, message_colour)
            pygame.draw.rect(screen, (0, 0, 0), (10, screen_h - 35, words.get_width() + 20, 28))
            screen.blit(words, (20, screen_h - 32))

        pygame.display.flip()
