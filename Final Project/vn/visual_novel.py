
"""
vn/visual_novel.py - the Ren'Py-style visual novel engine.
Subclass VisualNovelScene and override build_script() and on_finish().
"""

import pygame

from config import WIDTH, HEIGHT, TEXT_SPEED, CHARACTERS, POSITIONS
from engine.scene import Scene
from vn.commands import Say, Bg, Show, Hide, Cg
from helpers.assets import load_background, load_sprite, load_cg, wrap_text

# ----------------------------------------------------------------------------
# VISUAL NOVEL ENGINE (used by the intro and both endings)
# ----------------------------------------------------------------------------
class VisualNovelScene(Scene):
    """
    The Ren'Py-style engine. Subclass this and override `build_script()` and
    `on_finish()`. The script is a list of Say / Bg / Show / Hide / Cg commands.
    Non-dialogue commands run instantly; the scene then waits on each Say.
    """

    def __init__(self, manager):
        super().__init__(manager)
        self.font = pygame.font.Font(None, 34)        # font for dialogue text
        self.name_font = pygame.font.Font(None, 40)   # font for the speaker's name
        self.script = self.build_script()             # get the list of commands from the subclass
        self.index = 0                                # which command we're on

        # ---- What's currently on screen ----
        self.bg = None                                # name of the current background
        self.sprites = {}                             # sprite name -> position ("left", etc)
        self.cg = None                                # name of the current ending image
        self.cg_t = 0.0                               # ending image pop-in progress (0 to 1)

        # ---- Current line of dialogue ----
        self.who = None                               # who is speaking
        self.full_text = ""                           # the entire line
        self.chars_shown = 0.0                        # how many characters are revealed so far
        self.finished = False                         # True once the script has ended
        self.blink = 0.0                              # timer for the blinking arrow

        # ---- Textbox visuals ----
        # The textbox is a rectangle at the bottom of the screen
        self.textbox_rect = pygame.Rect(60, HEIGHT - 220, WIDTH - 120, 190)
        # We pre-draw it onto its own transparent surface so we can make it semi-transparent
        self.textbox = pygame.Surface(self.textbox_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(self.textbox, (10, 10, 25, 200),     # last number = transparency
                         self.textbox.get_rect(), border_radius=14)

        self._advance()                               # run the script up to the first Say

    # ---- Override these in your own scenes -----------------------------
    def build_script(self):
        """Return a list of commands. Subclasses replace this."""
        return []

    def on_finish(self):
        """Called once when the script ends. Subclasses replace this
        (usually to switch to another scene)."""
        pass

    # ---- Script runner --------------------------------------------------
    def _advance(self):
        """Runs commands one by one. Stops as soon as it hits a Say (so the
        player can read it), or when the script runs out."""
        while self.index < len(self.script):
            cmd = self.script[self.index]             # grab the next command
            self.index += 1
            if isinstance(cmd, Say):
                # Start showing a new line: remember who's talking, reset the typewriter
                self.who = cmd.who
                self.full_text = cmd.text
                self.chars_shown = 0.0
                return                                # stop and wait for the player
            elif isinstance(cmd, Bg):
                self.bg = cmd.name                    # swap the background
            elif isinstance(cmd, Show):
                self.sprites[cmd.name] = cmd.pos      # add (or move) a sprite
            elif isinstance(cmd, Hide):
                self.sprites.pop(cmd.name, None)      # remove a sprite (None = no error if absent)
            elif isinstance(cmd, Cg):
                self.cg = cmd.name                    # show an ending image...
                self.cg_t = 0.0                       # ...and restart its pop-in animation
        # If we get here, there are no commands left
        if not self.finished:
            self.finished = True
            self.on_finish()                          # tell the subclass the script is done

    def _line_done(self):
        """True when the typewriter has revealed the whole line."""
        return int(self.chars_shown) >= len(self.full_text)

    def _click(self):
        """What happens when the player clicks / presses Space / Enter."""
        if self.finished:
            return                                    # script is over; ignore input
        if not self._line_done():
            self.chars_shown = len(self.full_text)    # first click: reveal the whole line instantly
        else:
            self._advance()                           # second click: go to the next line

    # ---- Events / update / draw ----------------------------------------
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._click()
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
            self._click()

    def update(self, dt):
        self.blink += dt                              # keeps the arrow blink timer running
        speed = TEXT_SPEED
        if pygame.key.get_mods() & pygame.KMOD_CTRL:  # holding Ctrl = skip mode
            speed = 2000
        if not self._line_done():
            self.chars_shown += speed * dt            # reveal more characters this frame
        # Animate the ending image popping in (takes about 0.4 seconds)
        if self.cg is not None and self.cg_t < 1:
            self.cg_t = min(1.0, self.cg_t + dt * 2.5)

    def draw(self, screen):
        # 1) Background
        if self.bg:
            screen.blit(load_background(self.bg), (0, 0))
        else:
            screen.fill((0, 0, 0))                    # black if no background set yet

        # 2) Sprites (feet anchored to the bottom of the screen, behind the textbox)
        for name, pos in self.sprites.items():
            img = load_sprite(name)
            x = int(WIDTH * POSITIONS.get(pos, 0.5))  # convert "left" etc. into a pixel x
            screen.blit(img, img.get_rect(midbottom=(x, HEIGHT)))

        # 3) Ending image "pop up": fades in and grows slightly from 90% to 100% size
        if self.cg is not None:
            img = load_cg(self.cg)
            t = self.cg_t                             # animation progress, 0 to 1
            scale = 0.9 + 0.1 * t
            size = (int(WIDTH * scale), int(HEIGHT * scale))
            scaled = pygame.transform.scale(img, size)
            scaled.set_alpha(int(255 * t))            # fade in
            screen.blit(scaled, scaled.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        # 4) Textbox (hidden once the script is finished)
        if not self.finished:
            screen.blit(self.textbox, self.textbox_rect)

            # Name box above the textbox, only if a real character is speaking
            if self.who in CHARACTERS:
                info = CHARACTERS[self.who]
                name_surf = self.name_font.render(info["name"], True, info["color"])
                name_rect = pygame.Rect(0, 0, name_surf.get_width() + 40, 48)
                name_rect.bottomleft = (self.textbox_rect.x + 30, self.textbox_rect.y + 8)
                pygame.draw.rect(screen, (10, 10, 25), name_rect, border_radius=10)
                pygame.draw.rect(screen, info["color"], name_rect, 2, border_radius=10)
                screen.blit(name_surf, name_surf.get_rect(center=name_rect.center))

            # The dialogue text: only the characters revealed so far, word-wrapped
            shown = self.full_text[:int(self.chars_shown)]
            lines = wrap_text(shown, self.font, self.textbox_rect.w - 80)
            y = self.textbox_rect.y + 28
            for line in lines:
                screen.blit(self.font.render(line, True, (255, 255, 255)),
                            (self.textbox_rect.x + 40, y))
                y += 40                               # move down for the next line

            # Blinking "click to continue" triangle, shown once the line is fully revealed
            if self._line_done() and int(self.blink * 2) % 2 == 0:
                bx = self.textbox_rect.right - 40
                by = self.textbox_rect.bottom - 30
                pygame.draw.polygon(screen, (255, 255, 255),
                                    [(bx, by), (bx + 18, by), (bx + 9, by + 14)])
