import os
import pygame

from config import WIDTH, HEIGHT, ASSET_DIR, SPRITE_HEIGHT

# Loading an image from disk is slow, so we store every image we load in this
# dictionary. The next time we need it, we grab it from here instead of reloading.
_cache = {}


def _placeholder(size, color, label):
    """Builds a solid-colored box with a white border and a text label.
    Used whenever a real image file can't be found."""
    surf = pygame.Surface(size, pygame.SRCALPHA)      # SRCALPHA = supports transparency
    surf.fill((*color, 255))                          # fill with the color (255 = fully opaque)
    pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 3)   # white border, 3px thick
    font = pygame.font.Font(None, 36)                 # None = pygame's built-in default font
    text = font.render(label, True, (255, 255, 255))  # turn the label text into an image
    # Draw the label in the center of the box
    surf.blit(text, text.get_rect(center=(size[0] // 2, size[1] // 2)))
    return surf


def load_background(name):
    """Returns the background image called `name` (or a placeholder if missing)."""
    key = ("bg", name)                                # unique cache key for this image
    if key not in _cache:                             # only load if we haven't already
        path = os.path.join(ASSET_DIR, "backgrounds", f"{name}.png")
        if os.path.exists(path):
            img = pygame.image.load(path).convert()   # convert() makes drawing faster
            img = pygame.transform.smoothscale(img, (WIDTH, HEIGHT))  # resize to fill the window
        else:
            print("Missing background:", path)
            img = _placeholder((WIDTH, HEIGHT), (40, 50, 80), f"BACKGROUND: {name}")
        _cache[key] = img                             # save it for next time
    return _cache[key]


# Folders (inside assets/) where character sprites can live. Add more here
# if you make another folder, e.g. os.path.join("Character Sprites", "doctor").
SPRITE_FOLDERS = [
    os.path.join("Character Sprites", "nurse"),
    "Character Sprites",
]


def load_sprite(name):
    """Returns the character sprite called `name` (or a placeholder if missing)."""
    key = ("sprite", name)
    if key not in _cache:
        path = None
        for folder in SPRITE_FOLDERS:                 # look in each folder until we find the file
            candidate = os.path.join(ASSET_DIR, folder, f"{name}.png")
            if os.path.exists(candidate):
                path = candidate
                break
        if path:
            img = pygame.image.load(path).convert_alpha()   # convert_alpha keeps transparency
            # Scale the sprite to SPRITE_HEIGHT while keeping its proportions
            scale = SPRITE_HEIGHT / img.get_height()
            img = pygame.transform.smoothscale(
                img, (int(img.get_width() * scale), SPRITE_HEIGHT))
        else:
            print("Missing sprite:", name)
            img = _placeholder((300, SPRITE_HEIGHT), (120, 80, 140), f"SPRITE: {name}")
        _cache[key] = img
    return _cache[key]


def load_cg(name):
    """Returns a full-screen ending image ("CG") called `name` (or a placeholder)."""
    key = ("cg", name)
    if key not in _cache:
        path = os.path.join(ASSET_DIR, "CG", f"{name}.png")
        if os.path.exists(path):
            img = pygame.image.load(path).convert()
            img = pygame.transform.smoothscale(img, (WIDTH, HEIGHT))
        else:
            print("Missing CG:", path)
            img = _placeholder((WIDTH, HEIGHT), (150, 90, 60), f"ENDING IMAGE: {name}")
        _cache[key] = img
    return _cache[key]


def wrap_text(text, font, max_width):
    """Pygame doesn't wrap text automatically, so this does it by hand.
    It adds words to a line until the line would be too wide, then starts a
    new line. Returns a list of lines."""
    lines, line = [], ""
    for word in text.split(" "):                      # go through the text word by word
        test = f"{line} {word}".strip()               # try adding this word to the current line
        if font.size(test)[0] <= max_width:           # font.size gives (width, height) in pixels
            line = test                               # it fits, so keep it
        else:
            lines.append(line)                        # it doesn't fit: finish this line...
            line = word                               # ...and start a new one with this word
    lines.append(line)                                # don't forget the last line
    return lines