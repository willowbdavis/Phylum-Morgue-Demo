"""
Pygame Visual Novel + Clicker Template (split into multiple files)
==================================================================
Scene flow:
    MENU -> INTRO (visual novel) -> GAMEPLAY (you code this)
         -> GOOD_END, GAME_OVER, or FIRED_END -> MENU

Run from the my_game/ folder:   python main.py

Project layout:
    main.py              Button, scenes, and the main loop (this file)
    config.py            all constants (window size, speeds, scene names, characters)
    organisms.py         the Organism data
    engine/scene.py      Scene base class + SceneManager
    vn/commands.py       Say, Bg, Show, Hide, Cg
    vn/visual_novel.py   VisualNovelScene (the Ren'Py-style engine)
    helpers/assets.py    image loaders, placeholders, text wrapping

Visual novel controls (Ren'Py style):
    Left click / Space / Enter  -> finish the line, then advance
    Hold Ctrl                   -> skip text fast
"""

import sys                                  # used to exit the program cleanly

import os

import pygame                               # the game library

import random #this is for randomizing through the organism i got 


# ---- My files -----------------------------------------------------------
from config import (WIDTH, HEIGHT, FPS, TITLE, TEXT_SPEED, CHARACTERS, POSITIONS,
                    MENU, INTRO, GAMEPLAY, GOOD_END, GAME_OVER, FIRED_END, ASSET_DIR)
from engine.scene import Scene, SceneManager
from vn.commands import Say, Bg, Show, Hide, Cg
from helpers.assets import load_background, load_sprite, load_cg, wrap_text
from organisms import Organism, ORGANISMS   # ORGANISMSSSS :P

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

# ----------------------------------------------------------------------------
# UI: BUTTON
# ----------------------------------------------------------------------------
class Button:
    """A clickable rectangle with text. Highlights when the mouse hovers over it."""

    def __init__(self, text, center, callback, size=(320, 70)):
        self.text = text
        self.rect = pygame.Rect(0, 0, *size)          # the button's clickable area
        self.rect.center = center                     # position it by its center point
        self.callback = callback                      # function to run when clicked
        self.font = pygame.font.Font(None, 48)
        self.hovered = False                          # True while the mouse is over it

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            # Track whether the mouse is currently over the button
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:   # button 1 = left click
            if self.rect.collidepoint(event.pos):
                self.callback()                       # run whatever this button is supposed to do

    def draw(self, screen):
        color = (90, 110, 170) if self.hovered else (50, 60, 100)   # lighter when hovered
        pygame.draw.rect(screen, color, self.rect, border_radius=12)             # fill
        pygame.draw.rect(screen, (230, 230, 255), self.rect, 3, border_radius=12)  # outline
        label = self.font.render(self.text, True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=self.rect.center))   # text centered in button


# ----------------------------------------------------------------------------
# SCENE 1: MAIN MENU
# ----------------------------------------------------------------------------
class MainMenuScene(Scene):
    """The title screen. Only has Start Game and Quit."""

    def __init__(self, manager):
        super().__init__(manager)
        self.title_font = pygame.font.Font(None, 120)
        self.buttons = [
            # lambda wraps the call so it only runs when the button is clicked
            Button("Start Game", (WIDTH // 2, 380), lambda: manager.change(INTRO)),
            Button("Quit", (WIDTH // 2, 480), manager.quit),
        ]

    def handle_event(self, event):
        for b in self.buttons:                        # pass input to every button
            b.handle_event(event)

    def draw(self, screen):
        screen.blit(load_background("menu"), (0, 0))  # background image (assets/backgrounds/menu.png)
        title = self.title_font.render(TITLE, True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 200)))
        for b in self.buttons:
            b.draw(screen)


# ----------------------------------------------------------------------------
# SCENE 2: INTRO VISUAL NOVEL (edit the script!)
# ----------------------------------------------------------------------------
class IntroScene(VisualNovelScene):
    """The visual novel that plays after pressing Start Game."""

    def build_script(self):
        # Replace this with your own story. Commands run top to bottom.
        return [
            Bg("Hallway_BG"),
            Say(None, "You fell the humidity in the air stick to your skin as you walk down the halls of the morgue for your shift."),
            Say(None, "The astomphere usually feels this errie, given most rooms house the carcass and carrion of various animals."),
            Say(None, "But today...something is different."),

            Bg("nursecorner_bg"),

            Say(None, "You enter the Nurse's Corner to clock in for the day."),
            Say(None, "Sitting down at a desk you see Nurse Claire, the only nurse who works in the morgue."),
            
            Show("nurse_quiet_ec", "center"),
            
            Say(None, "It's hard to the thoughts on her mind, as she usually keeps an aloof expression"),
            Say("Player", "Good evening, Nurse Claire. How are you doing today?"),
            
            Hide("nurse_quiet_ec"),
            Show("nurse_quiet_eo", "center"),
            
            Say(None, "She looks up from the papers to meet your eyes."),
            
            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_eo", "center"),
            
            Say("Nurse", "Good evening to you aswell, Doctor. I'm doing fine. I hope the same for yourself?"),
           
            Say("Player", "Yes, I'm doing just fine. How are things with the recent intakes?"),
            
            Say("Nurse", "The intakes from yesterday have just been proccessed by Dr.Warner this morning. However we just recieved a few squid not to long ago."),
            
            Hide("nurse_speaking_eo"),
            Show("nurse_speaking_ec", "center"),

            Say("Nurse", "Typically this wouldn't be an issue, however these squids are well..."),
            Say(None, "She takes a moment to breath before continuing."),

            Hide("nurse_speaking_ec"),
            Show("nurse_speaking_eo", "center"),

            Say("Nurse", "Have you seen the news recently?"),

            Say("Player", "No, I haven't. Is it something we should be concerned about?"),

            Say("Nurse", "In a nearby ocean, law enforcement discovered various deceased squid that had washed up."),
            Say("Nurse", "While Dr.Warner was dissecting them, he noticed something was off about them..."),

            Hide("nurse_speaking_eo"),
            Show("nurse_quiet_ec", "center"),

            Hide("nurse_quiet_ec"),
            Show("nurse_speaking_ec", "center"),


            Say("Nurse", "The government believes there as been a parasitic virius infecting organisms."),
            Say("Nurse", "This parasite will take over an organism, and eat it alive until there's nothing left of it."),

            Say("Nurse", "Then move on to the next."),

            Hide("nurse_speaking_ec"),
            Show("nurse_quiet_eo", "center"),

            Say("Player", "Is there anything we need to do to stop this from spreading to other animals?"),

            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_eo", "center"),

            Say("Nurse", "At the moment the government is studying the infected organisms."),
            Say("Nurse", "They just need you to identify the infected organisms."),
            Say("Nurse", "Any of the infected ones you find will be sent for immediate testing done within the morgue."),

            Hide("nurse_speaking_eo"),
            Show("nurse_quiet_eo", "center"),

            Say("Player", "That shouldn't be to much of a challenge."),

            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_ec", "center"),

            Say("Nurse", "Hopefully not. Just make sure to give a correct verdict. Given the dire of the situation-"),

            Hide("nurse_speaking_ec"),
            Show("nurse_speaking_eo", "center"),

            Say("Nurse", "No lineacy will be shown for mistakes. Lives are on the line."),
            
            Hide("nurse_speaking_eo"),
            Show("nurse_quiet_eo", "center"),

            Say("Player", "Understood. I'll try my best to not fail."),
            
            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_eo", "center"),        

            Say("Nurse", "Whenever you are ready to make a decision or if there's anything you need, just call from the phone."),
            Say("Nurse", "I'll will transport the carcasses to the correct room. And today, I'll take care of safe squids for processing."),

            Hide("nurse_speaking_eo"),
            Show("nurse_quiet_eo", "center"),

            Say("Player", "Thank you, Nurse Claire."),


            Say(None, "Nurse Claire turns back to her desk, picking back up on the task she was doing prior"),


            Hide("nurse_quiet_eo"),

            Say(None, "You turn and head to your station to start your shift."),

            Bg("dissection_room"),

            Say("Player", "Alright, lets check this out.")
        
        ]

    def on_finish(self):
        # When the story ends, move on to the main gameplay
        self.manager.change(GAMEPLAY)


# ----------------------------------------------------------------------------
# SCENE 3: GAMEPLAY  <-- THIS IS YOURS TO PROGRAM
# ----------------------------------------------------------------------------
ROUNDS = 5 # This can change 
#dialog from nurse claire

NURSE_LINES = {
    "ready": "Have you made a decision?",
    "hangup": "That's alright...take your time.",
    "verdict": "What is your verdict on the corpse?"
}

class GameplayScene(Scene):
    """
    GAME PLAY SECTION AYYAYGySIDEUQ  Yippie! c:
    """

    def __init__(self, manager):
        super().__init__(manager)
        self.font = pygame.font.Font(None,36)
        self.big_font = pygame.font.Font(None,52)

        #loadying UI and visuals!!! if time replace placeholders with custom UI

        layout = [
            ("tables", "table_left", (40, 115)),
            ("tables", "table_center", (317, 65)),
            ("tables", "table_right", (965, 115)),
            ("items", "guidebook", (72, 150)),
            ("items", "phone", (79, 360)),
            ("items", "tools", (1018,159)),

        ]

        self.scenery = [] #loaded images go here!

        #makin clickin zones for interactive items
        
        self.rects = {}

        for folder, name, pos in layout:
            image = self.load_image(folder, name)
            self.scenery.append((image, pos))
            self.rects[name] = image.get_rect(topleft=pos)


        # guidebook chart, shrunk to fit inside the popup
        self.chart = self.load_image("items", "guidebook chart")
        cw, ch = self.chart.get_size()
        k = min(1, 720 / cw, 400 / ch)
        self.chart = pygame.transform.smoothscale(self.chart, (int(cw * k), int(ch * k)))

        # overlay clicking zone - this is for phone interactions
        self.panel = pygame.Rect(240, 60, 800, 600) #popup box
        self.close_rect = pygame.Rect(540, 570, 200, 60) #hanging up the phone

        #nurse dialog
        self.left_rect = pygame.Rect(440, 200, 400, 70) # YES AND SAFE OPTIONS GO HERE
        self.right_rect = pygame.Rect(440, 300, 400, 70) # NO AND INFECTED OPTIONS GO HERE
        self.textbox_rect = pygame.Rect(60, HEIGHT - 220, WIDTH - 120, 190)
        self.textbox = pygame.Surface(self.textbox_rect.size, pygame.SRCALPHA) #textbox is like a tad transparent
        pygame.draw.rect(self.textbox, (10,10,25,220),
                         self.textbox.get_rect(), border_radius=14)
        
        self.chars_shown = 0 #typing progress 


        # game state stuff :p (ps we are listening to the that one playlist...random but im just sleepy)

        self.queue = [random.choice(ORGANISMS) for i in range(ROUNDS)]
        self.index = 0
        self.missed_parasites = 0
        self.false_positives = 0 #because you can just toss away every corspe and call urself a pro
        self.reset_round()

        # stuff for step up

    def load_image(self, folder, name):
        path = os.path.join(ASSET_DIR, folder, name + ".png")
        #JUST IN CASE ISSUES
        try:
            return pygame.image.load(path).convert_alpha()
        except (FileNotFoundError, pygame.error):
            print("Theres a missing image", path)
            #gotta build replacement so we can stillplay !
            box = pygame.Surface((150, 150), pygame.SRCALPHA)
            box.fill((255, 0, 255))
            return box 


    def load_organism(self, name):
        image = self.load_image("organisms", name)
        w, h = image.get_size()
        scale = min(1, 500 / w, 500 / h)
        return pygame.transform.smoothscale(image, (int(w * scale), int(h * scale)))
    

    def reset_round(self):
        """Gets everything ready for the current organism."""
        organism = self.queue[self.index]
        self.external = self.load_organism(organism.external_image)
        self.internal = self.load_organism(organism.internal_image)
        self.organism_rect = self.external.get_rect(center=(640, 360))
        self.tools_selected = False
        self.cut_open = False
        self.overlay = None          # None, "phone" or "guidebook"
        self.phone_step = "ready"    # "ready", "hangup" or "verdict"
        

        # ending stuff

    def win(self):
        self.manager.change(GOOD_END)
    
    def lose(self):
        self.manager.change(GAME_OVER)

    def fired(self):
        self.manager.change(FIRED_END)

    #input stuff
    def handle_event(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos

        #overlay get clickable

        #phone stuff
        if self.overlay == "phone":
            self.click_phone(pos)
        #for the guidebook  while im doing phone stuff
        elif self.overlay is not None:
            if self.close_rect.collidepoint(pos):
                #close this pop up
                self.overlay = None
        elif self.rects["tools"].collidepoint(pos):
            self.tools_selected = True
        elif self.organism_rect.collidepoint(pos):
            if self.tools_selected:
                self.cut_open = True #CUT IT OPEN BABY
        elif self.rects["guidebook"].collidepoint(pos):
            self.overlay = "guidebook"
        elif self.rects["phone"].collidepoint(pos):
            self.overlay = "phone"
            self.say("ready")

    def say(self, step):
        #the nurse will speak here
        self.phone_step = step
        self.chars_shown = 0

    def line_done(self):
        return self.chars_shown >= len(NURSE_LINES[self.phone_step])
    
    def click_phone(self, pos): # PHONE INTERACT TIME!!!

        if not self.line_done():
            self.chars_shown = len(NURSE_LINES[self.phone_step])
        elif self.phone_step == "ready":
            if self.left_rect.collidepoint(pos): #if the user selects YES
                self.say("verdict") #player will give their verdict
            elif self.right_rect.collidepoint(pos): # if player is not ready
                self.say("hangup") #GET MY DARN PHONE

        elif self.phone_step == "hangup":
            self.overlay = None
        elif self.phone_step == "verdict":
            if self.left_rect.collidepoint(pos): #safe
                self.submit_decision(said_infected = False)
            elif self.right_rect.collidepoint(pos):
                self.submit_decision(said_infected = True)

    def update(self, dt):
        if self.overlay == "phone" and not self.line_done():
            self.chars_shown += TEXT_SPEED * dt


    # GAME RULES

    def submit_decision(self, said_infected):
        organism = self.queue[self.index]
        if organism.is_parasite and not said_infected:
            #CHECK TIME !!!
            self.missed_parasites += 1
        elif said_infected and not organism.is_parasite:
            self.false_positives += 1
        
        if self.index + 1 < len(self.queue):
            self.index += 1
            self.reset_round()

        else:
            self.overlay = None
            self.finish()

    def finish(self):
        #this priotizes missed parasites over false positives
        if self.missed_parasites > 0:
            self.lose()
        elif self.false_positives > 0:
            self.fired()

        else:
            self.win()

    def draw(self, screen):
        screen.blit(load_background("gameplay"), (0,0))
        for image, pos in self.scenery:
            screen.blit(image, pos)

        organism_image = self.internal if self.cut_open else self.external
        screen.blit(organism_image, organism_image.get_rect(center=(640, 360)))

        if self.tools_selected:
            pygame.draw.rect(screen, (255, 220, 90), self.rects["tools"], 3)

        counter = f"Specimen {self.index + 1} of {len(self.queue)}"
        self.draw_text(screen, counter, (640, 32))

        if self.overlay is None:
            return

        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0,0,0,180))
        screen.blit(shade, (0,0))
        #if there no pop up for dialog
        if self.overlay == "phone":
            self.draw_phone(screen)
            return
        pygame.draw.rect(screen, (35, 42,40), self.panel, border_radius=16)
        self.draw_guidebook(screen)

    def draw_text(self, screen, text, center, font = None):
        surf = (font or self.font).render(text, True, (255, 255, 255))
        screen.blit(surf, surf.get_rect(center=center))

    def draw_button(self, screen, rect, label):
        pygame.draw.rect(screen, (70, 90, 85), rect, border_radius = 10)
        pygame.draw.rect(screen, (220, 230, 220), rect, 2, border_radius = 10)
        self.draw_text(screen, label, rect.center)

    def draw_guidebook(self, screen):
        self.draw_text(screen, "Guidebook", (640, 110), self.big_font)
        screen.blit(self.chart, self.chart.get_rect(center=(640, 340)))
        self.draw_button(screen, self.close_rect, "Close")

    def draw_phone(self, screen):
        screen.blit(self.textbox, self.textbox_rect)
        name_rect = pygame.Rect(90, self.textbox_rect.y - 40, 150, 48)
        pygame.draw.rect(screen, (10, 10, 25), name_rect, border_radius = 10)
        pygame.draw.rect(screen, (150, 230,190), name_rect, 2, border_radius = 10)
        self.draw_text(screen, "Nurse", name_rect.center)
        
        #Her dialog and the text
        shown = NURSE_LINES[self.phone_step][:int(self.chars_shown)]
        y = self.textbox_rect.y + 36
        for line in wrap_text(shown, self.font, self.textbox_rect.w - 80):
            surf = self.font.render(line, True, (255, 255, 255))
            screen.blit(surf, (self.textbox_rect.x + 40, y))
            y += 40

        if not self.line_done():
            return
        if self.phone_step == "ready":
            self.draw_button(screen, self.left_rect, "Yes")
            self.draw_button(screen, self.right_rect, "No")
        elif self.phone_step == "verdict":
            self.draw_button(screen, self.left_rect, "Safe")
            self.draw_button(screen, self.right_rect, "Infected")
        else:                              # arrow: click to hang up
            x, y = self.textbox_rect.right - 40, self.textbox_rect.bottom - 30
            pygame.draw.polygon(screen, (255, 255, 255),
                                [(x, y), (x + 18, y), (x + 9, y + 14)])



# ----------------------------------------------------------------------------
# SCENE 4: GOOD ENDING (visual novel + ending image)
# ----------------------------------------------------------------------------
class GoodEndingScene(VisualNovelScene):
    """Plays when the player wins. Same engine as the intro, plus an ending image."""

    def build_script(self):
          return [
            Bg("dissection_room"),
            
            Say("Player", "That looks like that's all for today."),
            Say(None, "You head back to the Nurse's Corner to clock out for the night."),

            Bg("nursecorner_bg"),

            Show("nurse_quiet_eo", "center"),

            Say(None, "You watch as the nurse finishes off the rest of the documents"),

            Hide("nurse_quiet_eo"),
            Show("nurse_quiet_ec", "center"),

            Say(None, "She grabs a paperclip from one of her draws and place the papers on top of the desk"),

            Hide("nurse_quiet_ec"),
            Show("nurse_speaking_eo", "center"),

            Say("Nurse", "I believe that should be all the squids we'll have today."),

            Hide("nurse_speaking_eo"),
            Show("nurse_speaking_ec", "center"),

            Say("Nurse", "Thank you, Doctor."),

            Hide("nurse_speaking_ec"),
            Show("nurse_quiet_ec", "center"),

            Say("Player", "It wasn't that difficult. Thank you for your support, Claire"),

            Hide("nurse_quiet_ec"),
            Show("nurse_quiet_eo", "center"),

            Say(None, "Nurse Claire goes quiet for a moment. Her face is hard to read...but she seems troubled."),

            Say("Nurse", "..."),
            Say("Player", "Is everything alright?"),

            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_eo", "center"),

            Say("Nurse", "It's just that..."),
            Say("Nurse", "Currently, it's not just deceased squid that's been infected by this parasite..."),
            Say("Nurse", "The government is worried that the parasite is spreading from sea to the land."),

            Say("Nurse", "They have found a few more dead animals that may need to be processed in the next coming days"),

            Say("Nurse", "That being said, while the government try to find a cure for this, we will need to keep our guards up"),

            Say("Player", "Oh boy! I sure wonder what will happen next??!!"),

            
            Hide("nurse_speaking_eo"),
            Show("nurse_speaking_ec", "center"),

            Say("Nurse", "But that will have to wait for the next update to the game."),

            Say("Player", "Wait what-"),

            Cg("TBD"),

            Say(None, "Yes you heard that!"),

            Say(None, "This game will be continued in the near future with more content and updates!"),

            Say(None, "Stay tuned!! Thank you for playing this demo!")          
        ]



    def on_finish(self):
        # After the ending, send the player back to the main menu
        self.manager.change(MENU)


# ----------------------------------------------------------------------------
# SCENE 5: GAME OVER (visual novel + ending image)
# ---------------------------------------------------------------------------
class GameOverScene(VisualNovelScene):
    """Plays when the player loses. Same engine, different script and image."""

    def build_script(self):
        return [            
            Bg("dissection_room"),
            
            Say("Player", "That looks like that's all for today."),
            Say(None, "CRASH!"),
            Say("Player", "What the was that?"),

            Say(None, "You step into the hallway to investigate"),

            Bg("Hallway_BG"),

            Say(None, "As you make you're way into the hallway, the eerie atsmopher feels more eerie than normal"),
            Say(None, "You feel gooesebumps form across your forearms, as you look around."),
            Say(None, "..."),
            Say(None, "-You suddenly stop."),
            Say("Unknown", "Urrrgh...." ),

            Cg("bad_end"),
            Say(None, "Around the corner, you spot the nurse standing omniously."),
            Say("Player", "Claire?"),
            Say(None, "The nurse emptily stares at you, like a zombie. Her body semi-limb and she stands."),
            Say(None, "Could this have been the parasite from the squid?"),
            Say("Player", "Damn it!"),
            Say("Player", "Nurse Claire, come here let me check you out."),
            Say("Player", "Huh-!"),


            Cg("bad_end2"),

            Say(None,"Nurse Claire attacks you. "),


            Say(None, "GAME OVER - Review the guidebook to check the key structures.")
        ]

    def on_finish(self):
        # After the game over, send the player back to the main menu
        self.manager.change(MENU)


# ----------------------------------------------------------------------------
# SCENE 6: FIRED ENDING (visual novel + ending image)
# ----------------------------------------------------------------------------
class FiredEndingScene(VisualNovelScene):
    """Plays when no parasites were missed but a safe organism was flagged as
    a parasite. Same engine, different script and image."""

    def build_script(self):
        return [
            
            Bg("dissection_room"),
            Say("Player", "That looks like that's all for today."),
            Say(None, "You head back to the Nurse's Corner to clock out for the night."),

            Bg("nursecorner_bg"),

            Show("nurse_quiet_ec", "center"),

            Say(None, "You watch as the nurse finishes off the rest of the documents"),

            Say(None, "However she's seems troubled"),

            Hide("nurse_quiet_ec"),

            Show("nurse_quiet_eo"),

            Say("Player", "I've finished up for the night, Nurse Claire. Is everything okay?"),

            Hide("nurse_quiet_eo"),

            Show("nurse_speaking_eo","center"),

            Say("Nurse", "Well no. Everything is not okay."),

            Say("Nurse", "Remeber how I told you the government views this current situation as dire?"),

            Hide("nurse_speaking_eo"),
            Show("nurse_quiet_eo"),

            Say("Player", "Yes, I remeber."),

            Hide("nurse_quiet_eo"),
            Show("nurse_speaking_ec"),

            Say("Nurse", "Well..."),

            Hide("nurse_speaking_ec"),

            Cg("fired_cg"),

            Say("Nurse", "It seems you've greatly messed up."),

            Say("Player", "I'm...fired?"),

            Say("Nurse", "I'm sorry..."),

            Say(None, "GAME OVER - Make sure to check the guidebook to confirm structures.")

        ]

    def on_finish(self):
        # After the ending, send the player back to the main menu
        self.manager.change(MENU)


# ----------------------------------------------------------------------------
# MAIN LOOP
# ----------------------------------------------------------------------------
def main():
    pygame.init()                                         # start up pygame
    screen = pygame.display.set_mode((WIDTH, HEIGHT))     # create the game window
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()                           # used to cap the frame rate

        # BG MUSIC
    MUSIC_FILE = "background_music.ogg"
    MUSIC_VOLUME = 0.5                       # 0.0 = silent, 1.0 = full volume
    music_path = os.path.join(ASSET_DIR, "audio", MUSIC_FILE)
    try:
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(MUSIC_VOLUME)
        pygame.mixer.music.play(-1)          # -1 = loop forever
    except (pygame.error, FileNotFoundError):
        print("Could not play music:", music_path)   # the game still runs without it

    # Tells the manager which class to build for each scene name
    registry = {
        MENU: MainMenuScene,
        INTRO: IntroScene,
        GAMEPLAY: GameplayScene,
        GOOD_END: GoodEndingScene,
        GAME_OVER: GameOverScene,
        FIRED_END: FiredEndingScene,
    }
    manager = SceneManager(registry, start=MENU)          # begin on the main menu

    # The game loop: runs once per frame until the game is closed
    while manager.running:
        dt = clock.tick(FPS) / 1000.0                     # seconds since last frame (also caps FPS)

        # 1) Input: handle every event that happened since the last frame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:                 # player clicked the window's X button
                manager.quit()
            else:
                manager.handle_event(event)               # pass everything else to the active scene

        # 2) Update: advance the game logic
        manager.update(dt)

        # 3) Draw: paint the current scene and show it on screen
        manager.draw(screen)
        pygame.display.flip()

    pygame.quit()                                         # shut pygame down cleanly
    sys.exit()


# This only runs when you start the file directly (python main.py)
if __name__ == "__main__":
    main()