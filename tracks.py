"""
tracks.py - loads, saves and builds the tracks.

Each track is two files:   track1.png (the picture)   and   track1.json (start, finish, checkpoint).
The ORIGINAL tracks are also kept in the "default_tracks" folder so they can be restored.
"""
import os
import json
import math
import shutil
import pygame

FOLDER = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FOLDER = os.path.join(FOLDER, "default_tracks")

# The game reads the track picture by colour, so these colours matter!
RED = (255, 0, 0)         # wall
GREEN = (34, 139, 34)     # grass (slow)
GREY = (100, 100, 100)    # road
YELLOW = (255, 255, 0)    # boost pad
WHITE = (255, 255, 255)   # finish line (drawn by the game, not saved in the picture)

SIZE = 1000

NAMES = {1: "Classic Loop", 2: "Speedway Oval", 3: "Long Stadium", 4: "Hexagon", 5: "L-Shape"}


# ---------- file names ----------
def picture_path(number, folder=FOLDER):
    return os.path.join(folder, "track" + str(number) + ".png")


def data_path(number, folder=FOLDER):
    return os.path.join(folder, "track" + str(number) + ".json")


def count_tracks():
    """How many tracks there are (track1.png, track2.png, ... with no gaps)."""
    number = 0
    while os.path.exists(picture_path(number + 1)):
        number += 1
    return number


def track_name(number):
    return NAMES.get(number, "Custom Track")


# ---------- start line ----------
def make_start(centre_x, centre_y, direction):
    """Works out the finish line and where the kart starts.
    direction is the way you drive: -90 = up, 0 = right, 90 = down, 180 = left."""
    if direction == -90 or direction == 90:
        finish = pygame.Rect(centre_x - 70, centre_y - 12, 140, 24)   # a flat line across the road
    else:
        finish = pygame.Rect(centre_x - 12, centre_y - 70, 24, 140)   # an upright line across the road
    radians = math.radians(direction)
    kart_x = centre_x - math.cos(radians) * 55    # start 55 pixels behind the line
    kart_y = centre_y - math.sin(radians) * 55
    return finish, kart_x, kart_y


# ---------- loading and saving ----------
def load_track(number, draw_finish=True):
    """Returns a dictionary with the picture and the start / finish / checkpoint."""
    picture = pygame.image.load(picture_path(number))
    if pygame.display.get_surface() is not None:
        picture = picture.convert()
    with open(data_path(number)) as file:
        data = json.load(file)
    track = {
        "picture": picture,
        "start_x": data["kart_x"],
        "start_y": data["kart_y"],
        "angle": data["angle"],
        "finish": pygame.Rect(data["finish_line"]),
        "checkpoint": pygame.Rect(data["checkpoint"]),
    }
    if draw_finish:
        pygame.draw.rect(picture, WHITE, track["finish"])
    return track


def save_track(number, picture, data, folder=FOLDER):
    pygame.image.save(picture, picture_path(number, folder))
    with open(data_path(number, folder), "w") as file:
        json.dump(data, file, indent=4)


# ---------- original tracks and reset ----------
def has_original(number):
    return os.path.exists(picture_path(number, DEFAULT_FOLDER))


def reset_track(number):
    """Copies the original version of a track back over the current one."""
    if not has_original(number):
        return False
    shutil.copyfile(picture_path(number, DEFAULT_FOLDER), picture_path(number))
    shutil.copyfile(data_path(number, DEFAULT_FOLDER), data_path(number))
    return True


def blank_picture():
    picture = pygame.Surface((SIZE, SIZE))
    picture.fill(RED)
    pygame.draw.rect(picture, GREEN, (40, 40, SIZE - 80, SIZE - 80))
    return picture


def new_track():
    """Makes an empty track with a small patch of road to start on. Returns its number."""
    number = count_tracks() + 1
    picture = blank_picture()
    pygame.draw.circle(picture, GREY, (220, 480), 110)
    save_built_track(number, FOLDER, (picture, 220, 512, -90, 700, 450))
    return number


def save_built_track(number, folder, built):
    picture, start_x, start_y, direction, checkpoint_x, checkpoint_y = built
    finish, kart_x, kart_y = make_start(start_x, start_y, direction)
    data = {
        "kart_x": round(kart_x, 1),
        "kart_y": round(kart_y, 1),
        "angle": math.radians(direction),
        "finish_line": [finish.x, finish.y, finish.w, finish.h],
        "checkpoint": [checkpoint_x - 80, checkpoint_y - 80, 160, 160],
    }
    save_track(number, picture, data, folder)


# Each function below draws one track and returns:
#   (picture, start line x, start line y, driving direction, checkpoint x, checkpoint y)

def build_track_1():
    """Your original track."""
    picture = blank_picture()
    pygame.draw.rect(picture, GREY, (150, 150, 700, 700), border_radius=250)
    pygame.draw.rect(picture, GREEN, (290, 290, 420, 420), border_radius=130)
    pygame.draw.rect(picture, YELLOW, (480, 170, 60, 100))
    return picture, 220, 512, -90, 780, 500


def build_track_2():
    """A big oval."""
    picture = blank_picture()
    pygame.draw.ellipse(picture, GREY, (100, 200, 800, 600))
    pygame.draw.ellipse(picture, GREEN, (260, 340, 480, 320))
    pygame.draw.rect(picture, YELLOW, (470, 220, 60, 100))
    pygame.draw.rect(picture, YELLOW, (470, 680, 60, 100))
    return picture, 180, 500, -90, 820, 500


def build_track_3():
    """A long stadium shape with two big straights."""
    picture = blank_picture()
    pygame.draw.rect(picture, GREY, (100, 250, 800, 500), border_radius=250)
    pygame.draw.rect(picture, GREEN, (240, 390, 520, 220), border_radius=110)
    pygame.draw.rect(picture, YELLOW, (370, 270, 60, 100))
    pygame.draw.rect(picture, YELLOW, (620, 630, 60, 100))
    return picture, 580, 320, 0, 500, 680


def build_track_4():
    """A hexagon made from thick lines."""
    picture = blank_picture()
    corners = [(500, 170), (786, 335), (786, 665), (500, 830), (214, 665), (214, 335)]
    for i in range(6):
        pygame.draw.line(picture, GREY, corners[i], corners[(i + 1) % 6], 140)
        pygame.draw.circle(picture, GREY, corners[i], 70)       # round off each corner
    pygame.draw.rect(picture, YELLOW, (164, 370, 100, 60))
    pygame.draw.rect(picture, YELLOW, (736, 560, 100, 60))
    return picture, 214, 500, -90, 786, 500


def build_track_5():
    """An L-shaped track with sharp corners."""
    picture = blank_picture()
    pygame.draw.rect(picture, GREY, (150, 150, 350, 700), border_radius=40)
    pygame.draw.rect(picture, GREY, (150, 500, 700, 350), border_radius=40)
    pygame.draw.rect(picture, GREEN, (290, 290, 70, 420), border_radius=15)     # the grass island is an L too
    pygame.draw.rect(picture, GREEN, (290, 640, 420, 70), border_radius=15)
    pygame.draw.rect(picture, YELLOW, (170, 220, 100, 60))
    pygame.draw.rect(picture, YELLOW, (350, 170, 60, 100))
    pygame.draw.rect(picture, YELLOW, (450, 730, 60, 100))
    return picture, 220, 400, -90, 780, 600


BUILDERS = [build_track_1, build_track_2, build_track_3, build_track_4, build_track_5]


def make_default_tracks():
    """Called when the game starts. Makes any missing original tracks and copies them in."""
    os.makedirs(DEFAULT_FOLDER, exist_ok=True)
    for number, build in enumerate(BUILDERS, 1):
        if not has_original(number):
            save_built_track(number, DEFAULT_FOLDER, build())
        if not os.path.exists(picture_path(number)):
            reset_track(number)