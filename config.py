"""
config.py - shared settings for the whole game.

Every other file imports its constants from here, so there is one place to
change window size, speeds, scene names, characters, etc.
This file must NOT import anything from your other game files
(otherwise you can get circular import errors).
"""

import os

# ----------------------------------------------------------------------------
# WINDOW + TIMING
# ----------------------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720                   # window size in pixels
FPS = 60                                    # target frames per second
TITLE = "My Game"                           # window title + title on the main menu

# ----------------------------------------------------------------------------
# ASSETS
# ----------------------------------------------------------------------------
# Build the assets path from this file's location instead of the current
# working directory, so the game finds its images even if you launch it
# from a different folder.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")

SPRITE_HEIGHT = 600                         # every character sprite is scaled to this height

# ----------------------------------------------------------------------------
# VISUAL NOVEL + TRANSITIONS
# ----------------------------------------------------------------------------
TEXT_SPEED = 45                             # typewriter speed (characters per second)
FADE_SPEED = 700                            # how fast the screen fades between scenes

# ----------------------------------------------------------------------------
# SCENE NAMES
# ----------------------------------------------------------------------------
# Labels used to say "go to this scene". Constants avoid typos in strings.
MENU = "menu"
INTRO = "intro"
GAMEPLAY = "gameplay"
GOOD_END = "good_end"        # player identified everything correctly
GAME_OVER = "game_over"      # player missed a parasite (the nurse gets infected)
FIRED_END = "fired_end"      # no parasites missed, but a safe organism was flagged

# ----------------------------------------------------------------------------
# CHARACTERS
# ----------------------------------------------------------------------------
# The key (like "eve") is what you use in Say("eve", ...). The value holds the
# name shown in the name box plus the color of that name (red, green, blue).
# Use None as the speaker for narration (no name box).
CHARACTERS = {
    "Nurse":  {"name": "Nurse",  "color": (255, 170, 200)},
    "Player": {"name": "Player", "color": (150, 200, 255)},
    "Unknown": {"name": "???", "color": (255,170,200)},
    "DW": {"name": "Dr. Warren", "color": (150, 200, 255)}
}

# Where sprites stand horizontally, as a fraction of the screen width.
# 0.2 means 20% of the way across. Same idea as Ren'Py's left/center/right.
POSITIONS = {"left": 0.2, "center": 0.5, "right": 0.8}