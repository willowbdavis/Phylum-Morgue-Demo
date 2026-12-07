
from dataclasses import dataclass       # shortcut for making small data-holding classes


@dataclass
class Organism:
    name: str               # display name
    external_image: str     # file name (no .png) in assets/organisms/
    internal_image: str     # file name (no .png) shown after the organism is cut open
    is_parasite: bool       # the correct answer: True = infected, False = safe


# The organisms the player inspects, in order.
# Add one Organism(...) entry per creature. Fields go in this order:
# name, external_image, internal_image, is_parasite
ORGANISMS = [
    Organism("Squid Safe 1", "squid_ext", "safe_squid_int", False),
    Organism("Squid Safe 2", "squid_ext", "safe_squid_int", False),
    Organism("Squid Safe 3", "squid_ext", "safe_squid_int", False),
    Organism("Squid Infected 1", "squid_ext", "infected_squid_int1", True),
    Organism("Squid Infected 2", "squid_ext", "infected_squid_int2", True),
    Organism("Squid Infected 3", "squid_ext", "infected_squid_int3", True)

]
