
import pygame

from config import WIDTH, HEIGHT, FADE_SPEED


class Scene:
    """The blueprint every scene follows. Each scene can do three things:
    react to input, update its logic each frame, and draw itself."""

    def __init__(self, manager):
        self.manager = manager          # lets a scene say "switch to another scene"

    def handle_event(self, event):      # called for each mouse click / key press
        pass

    def update(self, dt):               # called every frame; dt = seconds since last frame
        pass

    def draw(self, screen):             # called every frame to paint the scene
        pass


class SceneManager:
    """Keeps track of which scene is active and handles switching between them.
    Each time you switch, it builds a brand-new instance of the scene (so it
    starts fresh) and fades the screen to black and back."""

    def __init__(self, registry, start):
        self.registry = registry                      # dict of scene name -> scene class
        self.running = True                           # the main loop runs while this is True
        self.current = registry[start](self)          # create the first scene
        self.next_name = None                         # the scene we're fading toward
        self.fade_state = "in"                        # "in", "out", or None (no fade happening)
        self.fade_alpha = 255.0                       # 255 = fully black, 0 = fully clear
        self.fade_surf = pygame.Surface((WIDTH, HEIGHT))   # black overlay used for the fade
        self.fade_surf.fill((0, 0, 0))

    def change(self, name):
        """Request a switch to another scene. Starts the fade-out."""
        if self.fade_state != "out":                  # ignore if we're already fading out
            self.next_name = name
            self.fade_state = "out"

    def quit(self):
        """Ends the main loop, which closes the game."""
        self.running = False

    def handle_event(self, event):
        # Only pass input to the scene when no fade is happening,
        # so players can't click through a transition.
        if self.fade_state is None:
            self.current.handle_event(event)

    def update(self, dt):
        if self.fade_state == "out":
            # Getting darker. Once fully black, swap to the new scene.
            self.fade_alpha = min(255, self.fade_alpha + FADE_SPEED * dt)
            if self.fade_alpha >= 255:
                self.current = self.registry[self.next_name](self)   # build the new scene
                self.fade_state = "in"
        elif self.fade_state == "in":
            # Getting lighter. Once fully clear, the transition is done.
            self.fade_alpha = max(0, self.fade_alpha - FADE_SPEED * dt)
            if self.fade_alpha <= 0:
                self.fade_state = None
        self.current.update(dt)                       # let the active scene run its own logic

    def draw(self, screen):
        self.current.draw(screen)                     # scene paints itself first
        if self.fade_state is not None:               # then the black overlay goes on top
            self.fade_surf.set_alpha(int(self.fade_alpha))
            screen.blit(self.fade_surf, (0, 0))