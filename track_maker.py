import math
import pygame
import tracks

TOOLBAR_HEIGHT = 88
HINT_BAR_HEIGHT = 26

# Each tool: its name, the label on its button, and the colour of the little square on the button
TOOLS = [
    ("ROAD", "Road", tracks.GREY),
    ("GRASS", "Grass", tracks.GREEN),
    ("WALL", "Wall", tracks.RED),
    ("BOOST", "Boost", tracks.YELLOW),
    ("FINISH", "Start Line", tracks.WHITE),
    ("CHECKPOINT", "Checkpoint", (0, 220, 255)),
    ("SHALLOW", "Shallow", tracks.LIGHT_WATER),
    ("DEEP", "Deep", tracks.DEEP_WATER),
    ("BOX", "Item Box", (255, 130, 220)),
]
PAINT_COLOURS = {"ROAD": tracks.GREY, "GRASS": tracks.GREEN, "WALL": tracks.RED, "BOOST": tracks.YELLOW,
                 "SHALLOW": tracks.LIGHT_WATER, "DEEP": tracks.DEEP_WATER}

# Colours used by the editor screen
PANEL = (30, 30, 40)
LINE = (80, 80, 100)
GOLD = (255, 215, 0)
CYAN = (0, 220, 255)
LIGHT = (220, 220, 220)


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
    button_font = pygame.font.SysFont("Arial", 14, bold=True)
    hint_font = pygame.font.SysFont("Arial", 15)
    pygame.display.set_caption("RG's Kart Racer - Track Maker")

    # Load the track (without the white finish line, so we can move it)
    track = tracks.load_track(number, draw_finish=False)
    picture = track["picture"]
    finish = track["finish"]
    checkpoint = track["checkpoint"]
    item_boxes = track["item_boxes"]
    kart_x = track["start_x"]
    kart_y = track["start_y"]
    direction = round(math.degrees(track["angle"]) / 90) * 90      # -90 up, 0 right, 90 down, 180 left
    if direction == -180:
        direction = 180

    # The tool buttons along the top (one rectangle each)
    button_rects = [pygame.Rect(8 + i * 87, 38, 83, 44) for i in range(len(TOOLS))]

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
    confirm_shrink = False

    while True:
        dt = clock.tick(60) / 1000
        message_timer -= dt
        keys = pygame.key.get_pressed()
        mouse_x, mouse_y = pygame.mouse.get_pos()
        world_x = int(mouse_x + camera_x)
        world_y = int(mouse_y + camera_y)
        on_canvas = TOOLBAR_HEIGHT < mouse_y < screen_h - HINT_BAR_HEIGHT      # mouse is over the drawing area

        # Move the camera
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            camera_x -= 600 * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            camera_x += 600 * dt
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            camera_y -= 600 * dt
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            camera_y += 600 * dt
        camera_x = max(0, min(picture.get_width() - screen_w, camera_x))
        camera_y = max(0, min(picture.get_height() - screen_h, camera_y))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True

            if event.type == pygame.MOUSEWHEEL:
                brush = max(15, min(120, brush + event.y * 5))

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if event.pos[1] < TOOLBAR_HEIGHT:
                    # clicked the toolbar: did we click a tool button?
                    for i, rect in enumerate(button_rects):
                        if rect.collidepoint(event.pos):
                            tool = TOOLS[i][0]
                elif on_canvas:
                    if tool == "FINISH":
                        finish, kart_x, kart_y = tracks.make_start(world_x, world_y, direction)
                    elif tool == "CHECKPOINT":
                        checkpoint = pygame.Rect(world_x - 80, world_y - 80, 160, 160)
                    elif tool == "BOX":
                        # Click an existing box to remove it, or click empty space to add one
                        removed = False
                        for pos in list(item_boxes):
                            if math.hypot(pos[0] - world_x, pos[1] - world_y) < 22:
                                item_boxes.remove(pos)
                                removed = True
                                break
                        if not removed:
                            item_boxes.append([world_x, world_y])

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and on_canvas:
                # Right-click also removes a nearby item box
                for pos in list(item_boxes):
                    if math.hypot(pos[0] - world_x, pos[1] - world_y) < 22:
                        item_boxes.remove(pos)
                        break

            if event.type == pygame.KEYDOWN:
                # Pressing any other key cancels a "press again to confirm"
                if event.key != pygame.K_o:
                    confirm_reset = False
                if event.key != pygame.K_c:
                    confirm_clear = False
                if event.key != pygame.K_z:
                    confirm_shrink = False

                if pygame.K_1 <= event.key <= pygame.K_9:
                    tool = TOOLS[event.key - pygame.K_1][0]

                elif event.key == pygame.K_r:
                    # Turn the start line a quarter turn
                    direction += 90
                    if direction > 180:
                        direction -= 360
                    finish, kart_x, kart_y = tracks.make_start(finish.centerx, finish.centery, direction)

                elif event.key == pygame.K_z:
                    # Change the arena size: Small -> Medium -> Large -> Small ...
                    sizes = [size for name, size in tracks.ARENA_SIZES]
                    current = picture.get_width()
                    if current in sizes:
                        new_size = sizes[(sizes.index(current) + 1) % len(sizes)]
                    else:
                        new_size = sizes[0]
                    inside = pygame.Rect(tracks.BORDER, tracks.BORDER, new_size - 2 * tracks.BORDER, new_size - 2 * tracks.BORDER)
                    if new_size < current and not (inside.contains(finish) and inside.contains(checkpoint)
                                                   and inside.collidepoint(kart_x, kart_y)):
                        message, message_colour, message_timer = "The start line and checkpoint must be inside the smaller arena first!", (255, 90, 90), 5
                    elif new_size < current and not confirm_shrink:
                        confirm_shrink = True
                        message, message_colour, message_timer = "Press Z again to SHRINK the arena (anything outside is cut off)!", (255, 190, 60), 5
                    else:
                        picture = tracks.resize_picture(picture, new_size)
                        item_boxes = [pos for pos in item_boxes if inside.collidepoint(pos[0], pos[1])]
                        confirm_shrink = False
                        message, message_colour, message_timer = "Arena size: " + tracks.arena_name(new_size), (0, 255, 140), 3

                elif event.key == pygame.K_c:
                    if confirm_clear:
                        picture = tracks.blank_picture(picture.get_width())
                        item_boxes = []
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
                            "item_boxes": item_boxes,
                        }
                        tracks.save_track(number, picture, data)
                        message, message_colour, message_timer = "SAVED track" + str(number) + "!", (0, 255, 140), 3

                elif event.key == pygame.K_ESCAPE:
                    pygame.display.set_caption("RG's Kart Racer!")
                    return False

        # Paint while the left mouse button is held down
        if pygame.mouse.get_pressed()[0] and on_canvas and tool in PAINT_COLOURS:
            if last_point is None:
                last_point = (world_x, world_y)
            paint_line(picture, PAINT_COLOURS[tool], last_point, (world_x, world_y), brush)
            pygame.draw.rect(picture, tracks.RED, (0, 0, picture.get_width(), picture.get_height()), tracks.BORDER)   # keep the wall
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
        pygame.draw.rect(screen, CYAN, checkpoint.move(-camera_x, -camera_y), 2)

        # mystery boxes
        for bx, by in item_boxes:
            sx, sy = int(bx - camera_x), int(by - camera_y)
            rect = pygame.Rect(sx - 14, sy - 14, 28, 28)
            pygame.draw.rect(screen, (255, 130, 220), rect, border_radius=6)
            pygame.draw.rect(screen, GOLD, rect, 2, border_radius=6)
            q = button_font.render("?", True, (255, 255, 255))
            screen.blit(q, q.get_rect(center=(sx, sy)))

        # brush outline
        if on_canvas and tool in PAINT_COLOURS:
            pygame.draw.circle(screen, tracks.WHITE, (mouse_x, mouse_y), brush, 2)
        elif on_canvas and tool == "BOX":
            pygame.draw.rect(screen, GOLD, (mouse_x - 14, mouse_y - 14, 28, 28), 2, border_radius=6)

        # ----- top toolbar -----
        pygame.draw.rect(screen, PANEL, (0, 0, screen_w, TOOLBAR_HEIGHT))
        pygame.draw.line(screen, LINE, (0, TOOLBAR_HEIGHT), (screen_w, TOOLBAR_HEIGHT), 2)
        title = font.render("Editing Track " + str(number) + ": " + tracks.track_name(number), True, CYAN)
        screen.blit(title, (15, 8))
        info = font.render("Brush: " + str(brush) + "   |   Arena: " + tracks.arena_name(picture.get_width()), True, LIGHT)
        screen.blit(info, (screen_w - 15 - info.get_width(), 8))

        for i, (name, label, colour) in enumerate(TOOLS):
            rect = button_rects[i]
            selected = name == tool
            pygame.draw.rect(screen, (55, 55, 80) if selected else (40, 40, 52), rect, border_radius=8)
            pygame.draw.rect(screen, GOLD if selected else LINE, rect, 2 if selected else 1, border_radius=8)
            swatch = pygame.Rect(rect.x + 6, rect.y + 7, 14, 14)
            pygame.draw.rect(screen, colour, swatch, border_radius=3)
            pygame.draw.rect(screen, (0, 0, 0), swatch, 1, border_radius=3)
            screen.blit(button_font.render(str(i + 1), True, GOLD if selected else LIGHT), (rect.x + 26, rect.y + 6))
            words = button_font.render(label, True, GOLD if selected else LIGHT)
            screen.blit(words, words.get_rect(center=(rect.centerx, rect.y + 32)))

        # ----- bottom hint bar -----
        bar = pygame.Rect(0, screen_h - HINT_BAR_HEIGHT, screen_w, HINT_BAR_HEIGHT)
        pygame.draw.rect(screen, PANEL, bar)
        pygame.draw.line(screen, LINE, bar.topleft, bar.topright, 2)
        hints = "ENTER Save  |  R Rotate  |  Z Size  |  C Clear  |  O Original  |  ESC Back  |  Right-Click Del Box  |  WASD Move"
        words = hint_font.render(hints, True, (170, 170, 185))
        screen.blit(words, words.get_rect(center=bar.center))

        if message_timer > 0:
            words = font.render(message, True, message_colour)
            pygame.draw.rect(screen, (0, 0, 0), (10, bar.y - 38, words.get_width() + 20, 30), border_radius=6)
            screen.blit(words, (20, bar.y - 34))

        pygame.display.flip()
