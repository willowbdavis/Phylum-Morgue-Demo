
from dataclasses import dataclass
from typing import Optional                 # lets us say "this can be a string OR None"


@dataclass
class Say:
    """A line of dialogue or narration. The player must click to continue."""
    who: Optional[str]      # key in CHARACTERS, or None for narration
    text: str               # what is said


@dataclass
class Bg:
    """Changes the background (like Ren'Py's `scene bg name`)."""
    name: str


@dataclass
class Show:
    """Puts a character sprite on screen (like Ren'Py's `show eve at left`)."""
    name: str
    pos: str = "center"     # "left", "center", or "right"


@dataclass
class Hide:
    """Removes a character sprite from the screen (like Ren'Py's `hide eve`)."""
    name: str


@dataclass
class Cg:
    """Pops up a full-screen image (used for the ending visuals).
    Cg(None) would remove it."""
    name: Optional[str]