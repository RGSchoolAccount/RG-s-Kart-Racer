import math
import random
import pygame
import tracks
import track_maker

pygame.init()
tracks.make_default_tracks()

# ---------- screen and fonts ----------
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("RG's Kart Racer!")
clock = pygame.time.Clock()
hud_font = pygame.font.SysFont("Arial", 22, bold=True)
title_font = pygame.font.SysFont("Arial", 44, bold=True)
menu_font = pygame.font.SysFont("Arial", 24)
small_font = pygame.font.SysFont("Arial", 17)
big_font = pygame.font.SysFont("Arial", 110, bold=True)

# ---------- settings ----------
TOTAL_LAPS = 3

NORMAL_MAX_SPEED = 8.0
GRASS_MAX_SPEED = 3.0
WATER_MAX_SPEED = 5.5         # shallow (light blue) water slows you down a little
BOOST_SPEED = 11.5
MAX_REVERSE_SPEED = -3.0
MIN_DRIFT_SPEED = 1.5
ACCELERATION = 0.2
FRICTION = 0.95

BOOST_PAD_TIME = 0.25
SMALL_BOOST_TIME = 0.4        # mini-turbo from a short drift
BIG_BOOST_TIME = 0.75         # mini-turbo from a long drift
SMALL_DRIFT_CHARGE = 0.8      # seconds of drifting needed
BIG_DRIFT_CHARGE = 1.8

NORMAL_STEER = 0.022
AUTO_STEER = 0.062
DRIFT_TURN = 0.045
DRIFT_STEER = 0.025

# Power-ups and mystery boxes
ITEMS = ["MUSHROOM", "BANANA", "GREEN SHELL", "RED SHELL"]
BOX_RESPAWN_TIME = 5.0
MUSHROOM_BOOST_TIME = 1.1
SPIN_OUT_TIME = 0.85
SHELL_SPEED = 13.5

# Falling in deep (dark blue) water: the screen fizzles to black, then you reappear on the road
FIZZLE_OUT_TIME = 0.7         # seconds to fizzle out
FIZZLE_IN_TIME = 0.5          # seconds to fizzle back in
FIZZLE_BLOCK = 16             # size of the little black squares
FIZZLE_RANDOM = [random.random() for i in range(2500)]    # when each square turns black

PLAYER_1_KEYS = {"up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT,
                 "right": pygame.K_RIGHT, "drift": pygame.K_SPACE, "item": pygame.K_RETURN}
PLAYER_2_KEYS = {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a,
                 "right": pygame.K_d, "drift": pygame.K_LSHIFT, "item": pygame.K_e}

MENU_ITEMS = ["PLAY", "PLAYERS", "DRIFT", "TRACK MAKER", "QUIT"]


# ---------- game variables ----------
state = "MENU"          # MENU, SELECT, SIZE, COUNTDOWN, PLAYING, PAUSED, WIN
running = True
menu_choice = 0
players = 1
mode = "MANUAL"         # drifting: MANUAL or AUTOMATIC
select_mode = "play"    # on the track screen we are either choosing a track to "play" or to "edit"
track_number = 1
preview = None
preview_size = 1000       # how big the arena of the previewed track is
size_choice = 0           # which arena size is highlighted when making a new track
message = ""
message_timer = 0.0
confirm_reset = False
confirm_delete = False

track = None
karts = []
item_boxes = []
bananas = []
shells = []
timer = 0.0
countdown = 0.0
go_timer = 0.0
winner = None
paused_from = "PLAYING"


# ---------- karts ----------
def make_kart_picture(body_colour):
    """Draws a small race kart facing right."""
    picture = pygame.Surface((56, 40), pygame.SRCALPHA)
    black = (25, 25, 30)
    for wheel in [(8, 3, 15, 9), (8, 28, 15, 9), (36, 4, 11, 8), (36, 28, 11, 8)]:
        pygame.draw.rect(picture, black, wheel, border_radius=3)         # four wheels
    pygame.draw.rect(picture, black, (2, 9, 6, 22))                      # rear wing
    pygame.draw.rect(picture, black, (50, 11, 5, 18))                    # front wing
    body = [(8, 13), (30, 12), (44, 15), (52, 18), (52, 22), (44, 25), (30, 28), (8, 27)]
    pygame.draw.polygon(picture, body_colour, body)
    pygame.draw.polygon(picture, black, body, 2)
    pygame.draw.line(picture, (255, 255, 255), (10, 20), (51, 20), 2)    # racing stripe
    pygame.draw.circle(picture, (245, 245, 245), (24, 20), 5)            # driver's helmet
    pygame.draw.rect(picture, black, (25, 18, 3, 4))                     # visor
    return picture


def make_kart(name, colour, keys):
    kart = {"name": name, "colour": colour, "keys": keys, "picture": make_kart_picture(colour)}
    return kart


def reset_kart(kart, x, y, angle):
    kart["x"] = x
    kart["y"] = y
    kart["angle"] = angle
    kart["speed"] = 0.0
    kart["drifting"] = False
    kart["drift_dir"] = 0
    kart["drift_charge"] = 0.0
    kart["boost_timer"] = 0.0
    kart["lap"] = 1
    kart["passed_checkpoint"] = False
    kart["was_on_finish"] = False
    kart["finished"] = False
    kart["finish_time"] = 0.0
    kart["wall_timer"] = 0.0         # after hitting a wall, boost pads are ignored for a moment
    kart["fizzle"] = "none"          # "none", "out" (going black) or "in" (coming back)
    kart["fizzle_timer"] = 0.0
    kart["safe_x"] = x               # the last safe bit of road we drove on
    kart["safe_y"] = y
    kart["safe_angle"] = angle
    kart["item"] = None
    kart["item_prev"] = False
    kart["spin_timer"] = 0.0


def get_colour(x, y):
    """The colour of the track at a point. Off the edge counts as a wall."""
    x = int(x)
    y = int(y)
    if x < 0 or y < 0 or x >= track["picture"].get_width() or y >= track["picture"].get_height():
        return tracks.RED
    return track["picture"].get_at((x, y))[:3]


def touching_wall(x, y):
    """Checks the middle of the kart and four points around it."""
    for dx, dy in [(0, 0), (10, 0), (-10, 0), (0, 10), (0, -10)]:
        if get_colour(x + dx, y + dy) == tracks.RED:
            return True
    return False


def get_out_of_wall(kart):
    """Safety net: if a kart ever ends up inside a wall, move it to the nearest free spot."""
    if not touching_wall(kart["x"], kart["y"]):
        return
    for distance in range(2, 100, 2):
        for i in range(16):
            angle = i * math.pi / 8
            x = kart["x"] + math.cos(angle) * distance
            y = kart["y"] + math.sin(angle) * distance
            if not touching_wall(x, y):
                kart["x"] = x
                kart["y"] = y
                kart["speed"] = 0.0
                return


def nudge(kart, dx, dy):
    """Moves a kart a little, but never into a wall (it slides along the wall if it can)."""
    if not touching_wall(kart["x"] + dx, kart["y"] + dy):
        kart["x"] += dx
        kart["y"] += dy
    elif not touching_wall(kart["x"] + dx, kart["y"]):
        kart["x"] += dx
    elif not touching_wall(kart["x"], kart["y"] + dy):
        kart["y"] += dy


def near_deep_water(x, y):
    """True if there is deep water within 30 pixels (checks 8 points in a circle)."""
    for i in range(8):
        angle = i * math.pi / 4
        if get_colour(x + math.cos(angle) * 30, y + math.sin(angle) * 30) == tracks.DEEP_WATER:
            return True
    return False


def update_fizzle(kart, dt):
    """Runs while the kart is sinking or reappearing. The kart can't be driven during this."""
    kart["fizzle_timer"] += dt
    if kart["fizzle"] == "out" and kart["fizzle_timer"] >= FIZZLE_OUT_TIME:
        # Screen is black: put the kart back on the last safe bit of road
        kart["x"] = kart["safe_x"]
        kart["y"] = kart["safe_y"]
        kart["angle"] = kart["safe_angle"]
        kart["speed"] = 0.0
        kart["boost_timer"] = 0.0
        stop_drift(kart)
        kart["fizzle"] = "in"
        kart["fizzle_timer"] = 0.0
    elif kart["fizzle"] == "in" and kart["fizzle_timer"] >= FIZZLE_IN_TIME:
        kart["fizzle"] = "none"


def stop_drift(kart):
    kart["drifting"] = False
    kart["drift_dir"] = 0
    kart["drift_charge"] = 0.0


def spin_out_kart(kart):
    if kart["spin_timer"] <= 0:
        kart["spin_timer"] = SPIN_OUT_TIME
        kart["boost_timer"] = 0.0
        stop_drift(kart)


def use_item(kart):
    item = kart["item"]
    if item is None:
        return
    kart["item"] = None
    if item == "MUSHROOM":
        kart["boost_timer"] = max(kart["boost_timer"], MUSHROOM_BOOST_TIME)
    elif item == "BANANA":
        bx = kart["x"] - math.cos(kart["angle"]) * 34
        by = kart["y"] - math.sin(kart["angle"]) * 34
        if get_colour(bx, by) == tracks.RED:
            bx, by = kart["x"], kart["y"]
        bananas.append({"x": bx, "y": by, "owner": kart, "grace": 0.35})
    elif item == "GREEN SHELL":
        sx = kart["x"] + math.cos(kart["angle"]) * 32
        sy = kart["y"] + math.sin(kart["angle"]) * 32
        shells.append({"type": "GREEN", "x": sx, "y": sy, "angle": kart["angle"],
                       "bounces": 4, "owner": kart, "grace": 0.25})
    elif item == "RED SHELL":
        sx = kart["x"] + math.cos(kart["angle"]) * 32
        sy = kart["y"] + math.sin(kart["angle"]) * 32
        target = None
        for other in karts:
            if other is not kart:
                target = other
        shells.append({"type": "RED", "x": sx, "y": sy, "angle": kart["angle"],
                       "target": target, "owner": kart, "grace": 0.25, "life": 6.0})


def update_kart(kart, keys, dt, timer):
    up = keys[kart["keys"]["up"]]
    down = keys[kart["keys"]["down"]]
    left = keys[kart["keys"]["left"]]
    right = keys[kart["keys"]["right"]]
    drift_key = keys[kart["keys"]["drift"]]
    item_key = keys[kart["keys"]["item"]] or (kart is karts[0] and keys[pygame.K_RSHIFT])
    item_pressed = item_key and not kart["item_prev"]
    kart["item_prev"] = item_key

    # Busy sinking or reappearing? Then we can't drive.
    if kart["fizzle"] != "none":
        update_fizzle(kart, dt)
        return

    # Spinning out from a banana or shell
    if kart["spin_timer"] > 0:
        kart["spin_timer"] -= dt
        kart["angle"] += 15 * dt
        kart["speed"] *= 0.92
        new_x = kart["x"] + math.cos(kart["angle"]) * kart["speed"]
        new_y = kart["y"] + math.sin(kart["angle"]) * kart["speed"]
        if not touching_wall(new_x, kart["y"]):
            kart["x"] = new_x
        if not touching_wall(kart["x"], new_y):
            kart["y"] = new_y
        return

    if item_pressed and kart["item"] is not None:
        use_item(kart)

    # Never stay stuck inside a wall
    get_out_of_wall(kart)
    if kart["wall_timer"] > 0:
        kart["wall_timer"] -= dt

    # What are we driving on?
    max_speed = NORMAL_MAX_SPEED
    colour = get_colour(kart["x"], kart["y"])
    if colour == tracks.DEEP_WATER:
        kart["fizzle"] = "out"          # splash! start the fizzle
        kart["fizzle_timer"] = 0.0
        return
    elif colour == tracks.LIGHT_WATER:
        max_speed = WATER_MAX_SPEED
    elif colour == tracks.GREEN:
        max_speed = GRASS_MAX_SPEED
    elif colour == tracks.YELLOW and kart["wall_timer"] <= 0:
        kart["boost_timer"] = BOOST_PAD_TIME

    # Remember the last safe bit of road (not too close to deep water)
    if colour in (tracks.GREY, tracks.YELLOW, tracks.WHITE) and not near_deep_water(kart["x"], kart["y"]):
        kart["safe_x"] = kart["x"]
        kart["safe_y"] = kart["y"]
        kart["safe_angle"] = kart["angle"]

    if kart["boost_timer"] > 0:
        kart["boost_timer"] -= dt
        max_speed = BOOST_SPEED
        kart["speed"] = BOOST_SPEED

    # Speed up, brake, or slow down by itself
    if up:
        kart["speed"] += ACCELERATION
    elif down:
        kart["speed"] -= ACCELERATION
    else:
        kart["speed"] *= FRICTION
    kart["speed"] = max(MAX_REVERSE_SPEED, min(max_speed, kart["speed"]))

    # turn is -1 for left, 1 for right, 0 for straight (and flips when reversing)
    turn = int(right) - int(left)
    if kart["speed"] < 0:
        turn = -turn

    # Steering and drifting
    if mode == "AUTOMATIC":
        stop_drift(kart)
        if abs(kart["speed"]) > 0.1:
            kart["angle"] += turn * AUTO_STEER
    else:
        if drift_key and not kart["drifting"] and kart["speed"] > MIN_DRIFT_SPEED and turn != 0:
            kart["drifting"] = True
            kart["drift_dir"] = turn

        if kart["drifting"] and not drift_key:
            # Let go of the drift button: get a mini-turbo if we drifted for long enough
            if kart["drift_charge"] >= BIG_DRIFT_CHARGE:
                kart["boost_timer"] = BIG_BOOST_TIME
            elif kart["drift_charge"] >= SMALL_DRIFT_CHARGE:
                kart["boost_timer"] = SMALL_BOOST_TIME
            stop_drift(kart)
        elif kart["drifting"] and kart["speed"] <= MIN_DRIFT_SPEED:
            stop_drift(kart)

        if kart["drifting"]:
            if turn == kart["drift_dir"]:
                kart["drift_charge"] += dt * 1.6      # steering into the drift charges faster
            else:
                kart["drift_charge"] += dt
            kart["angle"] += DRIFT_TURN * kart["drift_dir"] + DRIFT_STEER * turn
        elif abs(kart["speed"]) > 0.1:
            kart["angle"] += turn * NORMAL_STEER

    # Move the kart. Try sideways first then up/down, so we can slide along walls.
    new_x = kart["x"] + math.cos(kart["angle"]) * kart["speed"]
    new_y = kart["y"] + math.sin(kart["angle"]) * kart["speed"]
    hit_x = touching_wall(new_x, kart["y"])
    if not hit_x:
        kart["x"] = new_x
    hit_y = touching_wall(kart["x"], new_y)
    if not hit_y:
        kart["y"] = new_y

    if hit_x and hit_y:
        kart["speed"] = -kart["speed"] * 0.5      # head-on crash: bounce back
    elif hit_x or hit_y:
        kart["speed"] *= 0.9                      # scraping a wall

    if hit_x or hit_y:
        kart["boost_timer"] = 0.0
        kart["wall_timer"] = 0.4          # a boost pad can't keep pushing us into the wall
        stop_drift(kart)

    # Checkpoint and laps. A lap only counts if you went through the checkpoint first.
    if track["checkpoint"].collidepoint(kart["x"], kart["y"]):
        kart["passed_checkpoint"] = True

    on_finish = track["finish"].collidepoint(kart["x"], kart["y"])
    if on_finish and not kart["was_on_finish"] and kart["passed_checkpoint"] and kart["speed"] > 0:
        kart["passed_checkpoint"] = False
        if kart["lap"] < TOTAL_LAPS:
            kart["lap"] += 1
        else:
            kart["finished"] = True
            kart["finish_time"] = timer
    kart["was_on_finish"] = on_finish


def update_items(dt):
    # Mystery boxes
    for box in item_boxes:
        if box["timer"] > 0:
            box["timer"] -= dt
        else:
            for kart in karts:
                if kart["fizzle"] == "none" and math.hypot(kart["x"] - box["x"], kart["y"] - box["y"]) < 28:
                    box["timer"] = BOX_RESPAWN_TIME
                    if kart["item"] is None:
                        kart["item"] = random.choice(ITEMS)
                    break

    # Bananas on the track
    for banana in list(bananas):
        if banana["grace"] > 0:
            banana["grace"] -= dt
        for kart in karts:
            if kart["fizzle"] != "none":
                continue
            if kart is banana["owner"] and banana["grace"] > 0:
                continue
            if math.hypot(kart["x"] - banana["x"], kart["y"] - banana["y"]) < 24:
                spin_out_kart(kart)
                bananas.remove(banana)
                break

    # Green and Red Shells
    for shell in list(shells):
        if shell["grace"] > 0:
            shell["grace"] -= dt
        if shell["type"] == "RED":
            shell["life"] -= dt
            if shell["life"] <= 0:
                shells.remove(shell)
                continue
            target = shell["target"]
            if target is not None and target["fizzle"] == "none":
                desired = math.atan2(target["y"] - shell["y"], target["x"] - shell["x"])
                diff = (desired - shell["angle"] + math.pi) % (2 * math.pi) - math.pi
                turn_step = 4.2 * dt
                shell["angle"] += max(-turn_step, min(turn_step, diff))

        vx = math.cos(shell["angle"]) * SHELL_SPEED
        vy = math.sin(shell["angle"]) * SHELL_SPEED
        hit_x = get_colour(shell["x"] + vx, shell["y"]) == tracks.RED
        hit_y = get_colour(shell["x"], shell["y"] + vy) == tracks.RED

        if hit_x or hit_y:
            if shell["type"] == "RED":
                shells.remove(shell)
                continue
            if hit_x:
                vx = -vx
            if hit_y:
                vy = -vy
            shell["angle"] = math.atan2(vy, vx)
            shell["bounces"] -= 1
            if shell["bounces"] < 0:
                shells.remove(shell)
                continue

        shell["x"] += vx
        shell["y"] += vy

        # Shell hits a kart
        hit_kart = False
        for kart in karts:
            if kart["fizzle"] != "none":
                continue
            if kart is shell["owner"] and shell["grace"] > 0:
                continue
            if math.hypot(kart["x"] - shell["x"], kart["y"] - shell["y"]) < 26:
                spin_out_kart(kart)
                shells.remove(shell)
                hit_kart = True
                break
        if hit_kart:
            continue

        # Shell destroys a banana on impact
        for banana in list(bananas):
            if math.hypot(banana["x"] - shell["x"], banana["y"] - shell["y"]) < 18:
                bananas.remove(banana)
                shells.remove(shell)
                break


def draw_kart(surface, kart, camera_x, camera_y):
    x = kart["x"] - camera_x
    y = kart["y"] - camera_y
    drift_lean = 0.35 * kart["drift_dir"]          # the kart points a bit sideways when drifting
    angle = kart["angle"] + drift_lean
    behind_x = int(x - math.cos(angle) * 28)
    behind_y = int(y - math.sin(angle) * 28)

    if kart["boost_timer"] > 0:
        pygame.draw.circle(surface, (255, 140, 0), (behind_x, behind_y), 9)       # boost flame

    if kart["drifting"]:
        if kart["drift_charge"] >= BIG_DRIFT_CHARGE:
            pygame.draw.circle(surface, (255, 140, 0), (behind_x, behind_y), 9)   # orange = big turbo ready
        elif kart["drift_charge"] >= SMALL_DRIFT_CHARGE:
            pygame.draw.circle(surface, (0, 200, 255), (behind_x, behind_y), 7)   # blue = small turbo ready
    else:
        pygame.draw.circle(surface, (255, 255, 255), (behind_x, behind_y), 5)

    picture = pygame.transform.rotate(kart["picture"], -math.degrees(angle))
    surface.blit(picture, picture.get_rect(center=(int(x), int(y))))


def draw_item_icon(surface, item, cx, cy):
    """Draws the held item icon inside the HUD box."""
    if item == "MUSHROOM":
        pygame.draw.rect(surface, (245, 235, 210), (cx - 6, cy + 2, 12, 12), border_radius=3)
        pygame.draw.ellipse(surface, (230, 35, 35), (cx - 15, cy - 13, 30, 18))
        pygame.draw.circle(surface, (255, 255, 255), (cx - 6, cy - 5), 3)
        pygame.draw.circle(surface, (255, 255, 255), (cx + 6, cy - 5), 3)
    elif item == "BANANA":
        pygame.draw.arc(surface, (255, 230, 20), (cx - 12, cy - 12, 24, 24), 0.3, 2.8, 6)
        pygame.draw.circle(surface, (110, 70, 20), (cx - 10, cy - 4), 2)
    elif item == "GREEN SHELL":
        pygame.draw.circle(surface, (30, 200, 60), (cx, cy), 12)
        pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 12, 2)
        pygame.draw.circle(surface, (15, 120, 35), (cx, cy), 6)
    elif item == "RED SHELL":
        pygame.draw.circle(surface, (235, 45, 45), (cx, cy), 12)
        pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 12, 2)
        pygame.draw.circle(surface, (140, 20, 20), (cx, cy), 6)


def draw_world_items(view, camera_x, camera_y):
    """Draws mystery boxes, bananas, and shells on the track."""
    pulse = int(math.sin(timer * 6) * 2)
    for box in item_boxes:
        if box["timer"] <= 0:
            sx = int(box["x"] - camera_x)
            sy = int(box["y"] - camera_y)
            size = 26 + pulse
            rect = pygame.Rect(sx - size // 2, sy - size // 2, size, size)
            pygame.draw.rect(view, (255, 130, 220), rect, border_radius=6)
            pygame.draw.rect(view, (255, 215, 0), rect, 2, border_radius=6)
            q = small_font.render("?", True, (255, 255, 255))
            view.blit(q, q.get_rect(center=(sx, sy)))

    for banana in bananas:
        sx = int(banana["x"] - camera_x)
        sy = int(banana["y"] - camera_y)
        pygame.draw.circle(view, (255, 230, 20), (sx, sy), 9)
        pygame.draw.circle(view, (120, 90, 10), (sx, sy), 9, 2)

    for shell in shells:
        sx = int(shell["x"] - camera_x)
        sy = int(shell["y"] - camera_y)
        col = (30, 210, 60) if shell["type"] == "GREEN" else (235, 45, 45)
        pygame.draw.circle(view, col, (sx, sy), 10)
        pygame.draw.circle(view, (255, 255, 255), (sx, sy), 10, 2)


# ---------- drawing helpers ----------

def write(text, font, colour, x, y):
    """Writes text centred on (x, y) with a dark shadow."""
    shadow = font.render(text, True, (0, 0, 0))
    words = font.render(text, True, colour)
    rect = words.get_rect(center=(x, y))
    screen.blit(shadow, (rect.x + 2, rect.y + 2))
    screen.blit(words, rect)


def draw_fizzle(view, amount):
    """Covers the view in black squares. amount goes from 0 (nothing) to 1 (all black)."""
    if amount <= 0:
        return
    if amount >= 1:
        view.fill((0, 0, 0))
        return

    columns = view.get_width() // FIZZLE_BLOCK + 1
    rows = view.get_height() // FIZZLE_BLOCK + 1
    for row in range(rows):
        for column in range(columns):
            if FIZZLE_RANDOM[row * columns + column] < amount:
                pygame.draw.rect(view, (0, 0, 0),
                                 (column * FIZZLE_BLOCK, row * FIZZLE_BLOCK,
                                  FIZZLE_BLOCK, FIZZLE_BLOCK))


def draw_view(area, followed):
    """Draws what one player sees (a camera that follows their kart) inside the rectangle 'area'."""
    view = screen.subsurface(area)
    view.fill(tracks.RED)
    camera_x = int(followed["x"] - area.width / 2)
    camera_y = int(followed["y"] - area.height / 2)
    view.blit(track["picture"], (-camera_x, -camera_y))
    draw_world_items(view, camera_x, camera_y)

    for kart in karts:
        if kart is not followed:
            draw_kart(view, kart, camera_x, camera_y)
    draw_kart(view, followed, camera_x, camera_y)       # the player's own kart goes on top

    # HUD
    lap = min(followed["lap"], TOTAL_LAPS)
    texts = [("Lap: " + str(lap) + " / " + str(TOTAL_LAPS), (255, 255, 255)),
             ("Time: " + str(round(timer, 2)) + "s", (255, 255, 255))]
    if players == 1:
        texts.append(("Drift: " + mode, (0, 220, 255)))
    else:
        texts.append((followed["name"], followed["colour"]))

    for i, (text, colour) in enumerate(texts):
        view.blit(hud_font.render(text, True, (0, 0, 0)), (22, 16 + i * 30))
        view.blit(hud_font.render(text, True, colour), (20, 14 + i * 30))

    # Item slot box in top-right of the player's view
    slot = pygame.Rect(area.width - 74, 14, 56, 56)
    pygame.draw.rect(view, (30, 30, 40), slot, border_radius=10)
    pygame.draw.rect(view, (255, 215, 0), slot, 2, border_radius=10)
    if followed["item"] is not None:
        draw_item_icon(view, followed["item"], slot.centerx, slot.centery)

    # If this player fell in deep water, fizzle the view to black (and back again)
    if followed["fizzle"] == "out":
        draw_fizzle(view, followed["fizzle_timer"] / FIZZLE_OUT_TIME)
    elif followed["fizzle"] == "in":
        draw_fizzle(view, 1 - followed["fizzle_timer"] / FIZZLE_IN_TIME)


def controls_help():
    if players == 2:
        return ["P1: Arrows + SPACE (drift) + ENTER (item)",
                "P2: W A S D + LEFT SHIFT (drift) + E (item)"]
    if mode == "MANUAL":
        return ["Arrows Drive  |  Hold SPACE Drift  |  ENTER Use Item"]
    return ["Arrows Drive  |  ENTER Use Item  |  Tight Handling"]


def show_message(text, seconds=3.0):
    global message, message_timer
    message = text
    message_timer = seconds


# ---------- changing screens ----------

def load_preview():
    """Loads the small picture of the chosen track for the track screen."""
    global preview, preview_size
    picture = tracks.load_track(track_number)["picture"]
    preview_size = picture.get_width()
    preview = pygame.transform.smoothscale(picture, (320, 320))


def open_track_screen(what_for):
    global state, select_mode, confirm_reset, confirm_delete, message_timer
    state = "SELECT"
    select_mode = what_for
    confirm_reset = False
    confirm_delete = False
    message_timer = 0
    load_preview()


def start_race():
    global state, track, karts, item_boxes, bananas, shells, timer, countdown, winner
    track = tracks.load_track(track_number)
    item_boxes = [{"x": pos[0], "y": pos[1], "timer": 0.0} for pos in track.get("item_boxes", [])]
    bananas = []
    shells = []
    angle = track["angle"]
    # (side_x, side_y) points sideways from the way the karts face
    side_x = -math.sin(angle)
    side_y = math.cos(angle)

    if players == 1:
        karts = [make_kart("PLAYER 1", (0, 110, 255), PLAYER_1_KEYS)]
        reset_kart(karts[0], track["start_x"], track["start_y"], angle)
    else:
        karts = [make_kart("PLAYER 1", (0, 110, 255), PLAYER_1_KEYS),
                 make_kart("PLAYER 2", (255, 70, 170), PLAYER_2_KEYS)]
        reset_kart(karts[0], track["start_x"] - side_x * 18,
                   track["start_y"] - side_y * 18, angle)
        reset_kart(karts[1], track["start_x"] + side_x * 18 - math.cos(angle) * 14,
                   track["start_y"] + side_y * 18 - math.sin(angle) * 14, angle)

    timer = 0.0
    countdown = 3.0
    winner = None
    state = "COUNTDOWN"


def open_track_maker():
    global running
    if track_maker.run(screen, clock, track_number):
        running = False          # the window was closed inside the editor
    load_preview()


# ---------- keyboard for each screen ----------

def menu_keys(key):
    global menu_choice, players, mode, running
    item = MENU_ITEMS[menu_choice]

    if key == pygame.K_UP:
        menu_choice = (menu_choice - 1) % len(MENU_ITEMS)
    elif key == pygame.K_DOWN:
        menu_choice = (menu_choice + 1) % len(MENU_ITEMS)
    elif key == pygame.K_TAB:
        mode = "AUTOMATIC" if mode == "MANUAL" else "MANUAL"
    elif key in (pygame.K_LEFT, pygame.K_RIGHT):
        if item == "PLAYERS":
            players = 3 - players                 # swaps between 1 and 2
        elif item == "DRIFT":
            mode = "AUTOMATIC" if mode == "MANUAL" else "MANUAL"
    elif key in (pygame.K_RETURN, pygame.K_SPACE):
        if item == "PLAY":
            open_track_screen("play")
        elif item == "PLAYERS":
            players = 3 - players
        elif item == "DRIFT":
            mode = "AUTOMATIC" if mode == "MANUAL" else "MANUAL"
        elif item == "TRACK MAKER":
            open_track_screen("edit")
        elif item == "QUIT":
            running = False
    elif key == pygame.K_ESCAPE:
        running = False



def select_keys(key):
    global state, track_number, confirm_reset, confirm_delete, size_choice
    total = tracks.count_tracks()

    if key != pygame.K_r:
        confirm_reset = False
    if key != pygame.K_d:
        confirm_delete = False

    if key == pygame.K_ESCAPE:
        state = "MENU"
    elif key == pygame.K_LEFT:
        track_number = (track_number - 2) % total + 1
        load_preview()
    elif key == pygame.K_RIGHT:
        track_number = track_number % total + 1
        load_preview()
    elif key == pygame.K_r:
        # Reset this track to the original (press twice to be sure)
        if not tracks.has_original(track_number):
            show_message("This is a custom track - there is no original to restore.")
        elif confirm_reset:
            tracks.reset_track(track_number)
            confirm_reset = False
            load_preview()
            show_message("Track " + str(track_number) + " has been reset to the original!")
        else:
            confirm_reset = True
            show_message("Press R again to reset Track " + str(track_number) + " (your edits will be lost).", 5)
    elif key == pygame.K_d:
        # Delete a track I made (press twice to be sure). The built-in tracks can't be deleted.
        if not tracks.is_custom(track_number):
            show_message("The 6 original tracks can't be deleted (press R to reset one instead).")
        elif confirm_delete:
            tracks.delete_track(track_number)
            confirm_delete = False
            track_number = min(track_number, tracks.count_tracks())      # don't point past the last track
            load_preview()
            show_message("Track deleted.")
        else:
            confirm_delete = True
            show_message("Press D again to DELETE Track " + str(track_number) + " for good!", 5)
    elif key == pygame.K_n and select_mode == "edit":
        state = "SIZE"            # first choose how big the arena is
        size_choice = 0
    elif key == pygame.K_RETURN or key == pygame.K_SPACE:
        if select_mode == "play":
            start_race()
        else:
            open_track_maker()


def size_keys(key):
    """The screen where I choose Small, Medium or Large for a new track."""
    global state, size_choice, track_number
    sizes = tracks.ARENA_SIZES

    if key == pygame.K_LEFT:
        size_choice = (size_choice - 1) % len(sizes)
    elif key == pygame.K_RIGHT:
        size_choice = (size_choice + 1) % len(sizes)
    elif pygame.K_1 <= key <= pygame.K_3:
        size_choice = key - pygame.K_1
    elif key == pygame.K_ESCAPE:
        state = "SELECT"
    elif key == pygame.K_RETURN or key == pygame.K_SPACE:
        track_number = tracks.new_track(sizes[size_choice][1])
        state = "SELECT"
        load_preview()
        show_message("New " + sizes[size_choice][0].lower() + " track created!")


def race_keys(key):
    global state, paused_from

    if state == "PAUSED":
        if key == pygame.K_p or key == pygame.K_ESCAPE:
            state = paused_from
        elif key == pygame.K_r:
            start_race()
        elif key == pygame.K_c:
            open_track_screen("play")
        elif key == pygame.K_m:
            state = "MENU"
    elif state == "WIN":
        if key == pygame.K_RETURN or key == pygame.K_r:
            start_race()
        elif key == pygame.K_c:
            open_track_screen("play")
        elif key == pygame.K_m:
            state = "MENU"
    elif key == pygame.K_p or key == pygame.K_ESCAPE:      # COUNTDOWN or PLAYING
        paused_from = state
        state = "PAUSED"


# ---------- updating ----------

def update_race(dt):
    global state, timer, countdown, go_timer, winner

    if state == "COUNTDOWN":
        countdown -= dt
        if countdown <= 0:
            state = "PLAYING"
            go_timer = 0.8
    elif state == "PLAYING":
        timer += dt
        keys = pygame.key.get_pressed()
        for kart in karts:
            update_kart(kart, keys, dt, timer)
        update_items(dt)

        # Two karts can't drive through each other
        if len(karts) == 2:
            a, b = karts
            dx = b["x"] - a["x"]
            dy = b["y"] - a["y"]
            distance = math.hypot(dx, dy)
            if distance < 26:
                if distance == 0:
                    dx, distance = 1, 1
                push = (26 - distance) / 2
                nudge(a, -dx / distance * push, -dy / distance * push)
                nudge(b, dx / distance * push, dy / distance * push)

        for kart in karts:
            if kart["finished"]:
                winner = kart
                state = "WIN"
                break


# ---------- drawing each screen ----------

def draw_menu():
    screen.fill((30, 30, 40))
    write("RG's KART RACER", title_font, (255, 215, 0), WIDTH // 2, 80)

    for colour, x in [((0, 110, 255), 100), ((255, 70, 170), WIDTH - 100)]:
        big_kart = pygame.transform.rotozoom(make_kart_picture(colour), 0, 2.4)
        screen.blit(big_kart, big_kart.get_rect(center=(x, 80)))

    labels = {
        "PLAY": "PLAY",
        "PLAYERS": "Players:  < " + ("1 PLAYER" if players == 1 else "2 PLAYERS (split screen)") + " >",
        "DRIFT": "Drift Setting:  < " + mode + " >",
        "TRACK MAKER": "TRACK MAKER",
        "QUIT": "QUIT",
    }

    for i, item in enumerate(MENU_ITEMS):
        y = 190 + i * 52
        colour = (220, 220, 220)
        if i == menu_choice:
            colour = (255, 215, 0)
        box = pygame.Rect(140, y - 21, 520, 42)
        pygame.draw.rect(screen, (55, 55, 80), box, border_radius=10)
        pygame.draw.rect(screen, (255, 215, 0), box, 2, border_radius=10)
        write(labels[item], menu_font, colour, WIDTH // 2, y)

    for i, line in enumerate(controls_help()):
        write(line, small_font, (0, 220, 255), WIDTH // 2, 475 + i * 24)
    write("UP / DOWN choose  |  LEFT / RIGHT or TAB change  |  ENTER select",
          small_font, (150, 150, 165), WIDTH // 2, 560)


def draw_select():
    screen.fill((30, 30, 40))
    if select_mode == "play":
        write("SELECT YOUR TRACK", title_font, (255, 215, 0), WIDTH // 2, 45)
    else:
        write("TRACK MAKER - PICK A TRACK", title_font, (255, 215, 0), WIDTH // 2, 45)

    frame = pygame.Rect(WIDTH // 2 - 166, 100, 332, 332)
    pygame.draw.rect(screen, (255, 215, 0), frame, border_radius=6)
    screen.blit(preview, (frame.x + 6, frame.y + 6))
    pygame.draw.polygon(screen, (255, 215, 0), [(190, 266), (230, 240), (230, 292)])      # left arrow
    pygame.draw.polygon(screen, (255, 215, 0), [(610, 266), (570, 240), (570, 292)])      # right arrow
    write("Track " + str(track_number) + " of " + str(tracks.count_tracks()) + " - " + tracks.track_name(track_number),
          menu_font, (255, 255, 255), WIDTH // 2, 460)
    write("Players: " + str(players) + "   |   Drift: " + mode + "   |   Arena: " + tracks.arena_name(preview_size),
          small_font, (0, 220, 255), WIDTH // 2, 490)

    if tracks.is_custom(track_number):
        extra = "D delete this track"          # a track I made: it can be deleted but has no original
    else:
        extra = "R reset to original"

    if select_mode == "play":
        help_text = "LEFT / RIGHT browse  |  ENTER race  |  " + extra + "  |  ESC back"
    else:
        help_text = "LEFT / RIGHT browse  |  ENTER edit  |  N new track  |  " + extra + "  |  ESC back"
    write(help_text, small_font, (150, 150, 165), WIDTH // 2, 540)

    if message_timer > 0:
        write(message, small_font, (255, 190, 60), WIDTH // 2, 570)


def draw_size_screen():
    screen.fill((30, 30, 40))
    write("CHOOSE THE ARENA SIZE", title_font, (255, 215, 0), WIDTH // 2, 60)
    descriptions = ["Quick, tight tracks", "Room for long tracks", "Huge - plenty of space"]

    for i, (name, size) in enumerate(tracks.ARENA_SIZES):
        card = pygame.Rect(60 + i * 240, 130, 220, 330)
        selected = i == size_choice
        pygame.draw.rect(screen, (55, 55, 80) if selected else (40, 40, 52), card, border_radius=12)
        pygame.draw.rect(screen, (255, 215, 0) if selected else (80, 80, 100), card,
                         3 if selected else 1, border_radius=12)

        # a square showing how big this arena is compared to the others
        side = int(160 * size / 2000)
        square = pygame.Rect(0, 0, side, side)
        square.center = (card.centerx, card.y + 110)
        pygame.draw.rect(screen, tracks.GREEN, square)
        pygame.draw.rect(screen, tracks.RED, square, 4)

        write(str(i + 1) + "  " + name, menu_font,
              (255, 215, 0) if selected else (220, 220, 220), card.centerx, card.y + 230)
        write(str(size) + " x " + str(size), small_font, (0, 220, 255), card.centerx, card.y + 265)
        write(descriptions[i], small_font, (150, 150, 165), card.centerx, card.y + 295)

    write("LEFT / RIGHT or 1-3 choose  |  ENTER create track  |  ESC cancel",
          small_font, (150, 150, 165), WIDTH // 2, 540)


def draw_race():
    if players == 1:
        draw_view(pygame.Rect(0, 0, WIDTH, HEIGHT), karts[0])
    else:
        # Player 1 on the top half, Player 2 on the bottom half
        half = HEIGHT // 2 - 2
        screen.fill((10, 10, 14))
        draw_view(pygame.Rect(0, 0, WIDTH, half), karts[0])
        draw_view(pygame.Rect(0, HEIGHT - half, WIDTH, half), karts[1])

    if state == "COUNTDOWN":
        write(str(max(1, math.ceil(countdown))), big_font, (255, 215, 0), WIDTH // 2, HEIGHT // 2)
    elif go_timer > 0:
        write("GO!", big_font, (80, 255, 120), WIDTH // 2, HEIGHT // 2)

    if state == "PAUSED" or state == "WIN":
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(170)
        screen.blit(overlay, (0, 0))

        if state == "PAUSED":
            write("GAME PAUSED", title_font, (255, 255, 255), WIDTH // 2, 230)
            write("P - Resume   |   R - Restart", menu_font, (220, 220, 220), WIDTH // 2, 300)
            write("C - Change Track   |   M - Main Menu", menu_font, (220, 220, 220), WIDTH // 2, 335)
        elif state == "WIN":
            if players == 1:
                write("RACE COMPLETE!", title_font, (255, 215, 0), WIDTH // 2, 200)
            else:
                write(winner["name"] + " WINS!", title_font, winner["colour"], WIDTH // 2, 200)
            write("Final Time: " + str(round(winner["finish_time"], 2)) + " seconds",
                  menu_font, (255, 255, 255), WIDTH // 2, 270)
            write("ENTER - Race Again   |   C - Change Track", menu_font,
                  (220, 220, 220), WIDTH // 2, 340)
            write("M - Main Menu", menu_font, (220, 220, 220), WIDTH // 2, 375)


# ---------- main loop ----------

if __name__ == "__main__":
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)

        if message_timer > 0:
            message_timer -= dt
        if go_timer > 0:
            go_timer -= dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if state == "MENU":
                    menu_keys(event.key)
                elif state == "SELECT":
                    select_keys(event.key)
                elif state == "SIZE":
                    size_keys(event.key)
                else:
                    race_keys(event.key)

        update_race(dt)

        if state == "MENU":
            draw_menu()
        elif state == "SELECT":
            draw_select()
        elif state == "SIZE":
            draw_size_screen()
        else:
            draw_race()

        pygame.display.flip()

    pygame.quit()
