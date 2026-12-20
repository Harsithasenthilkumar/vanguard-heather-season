"""The blind-box quiz: questions, the six personality traits, and what each trait leans towards.

Question text uses {they}, {their}, {them} and {Their}; the website fills them in for "me" (you/your),
women (she/her), men (he/his) or unisex (they/their). Option labels avoid pronouns so any reader fits.
"""

from __future__ import annotations

from dataclasses import dataclass

TRAITS = ("polished", "cosy", "sporty", "playful", "dreamy", "bold")
Fit = dict[str, dict[str, float]]  # choice -> how strongly it suits each trait


@dataclass(frozen=True)
class Option:
    label: str
    traits: dict[str, float]


@dataclass(frozen=True)
class Question:
    id: str
    title: str
    options: tuple[Option, ...]


def _q(qid: str, title: str, *options: tuple[str, dict[str, float]]) -> Question:
    return Question(qid, title, tuple(Option(label, traits) for label, traits in options))


QUESTIONS: dict[str, tuple[Question, ...]] = {
    "women": (
        _q(
            "q3",
            "The Nails Check: {their} nails are usually…",
            ("Always done: fresh colour, a manicure, matching polish", {"polished": 2}),
            ("Short, clean, natural, no polish", {"sporty": 2}),
            ("Nails? Never a thought", {"dreamy": 2}),
            ("Fun DIY colour, or chipped polish from last week", {"playful": 2}),
        ),
        _q(
            "q4",
            "The Conversation Magnet: {they} could talk for hours about…",
            ("Relationships, feelings, deep personal talks", {"cosy": 2}),
            ("Books, psychology, ideas, random facts", {"dreamy": 2}),
            ("Movies, memes, chaotic stories, laughing", {"playful": 2}),
            ("Mostly listens quietly until warmed up", {"dreamy": 1, "cosy": 1}),
        ),
        _q(
            "q5",
            "{Their} Happy Place",
            ("Out with friends doing something spontaneous", {"playful": 1.5, "sporty": 0.5}),
            ("At home with family or a small cosy circle", {"cosy": 2}),
            ("With a partner, or on aesthetic café outings", {"polished": 2}),
            ("With a pet, or alone with headphones on", {"dreamy": 2}),
        ),
        _q(
            "q6",
            "{Their} Free-Time Default",
            ("Working out, dancing, staying active", {"sporty": 2}),
            ("Chilling in bed and doomscrolling", {"playful": 1, "cosy": 1}),
            ("Binge-watching comfort shows and movies", {"cosy": 2}),
            ("Reading, journaling, a warm drink", {"dreamy": 2}),
        ),
        _q(
            "q7",
            "The Bag Spill: what falls out of {their} bag?",
            ("Lip gloss, mini perfume, a mirror, hair clips", {"polished": 2}),
            ("Everything: water bottle, book, charger, scrunchie", {"cosy": 2}),
            ("Just phone, keys, earbuds", {"sporty": 2}),
            ("Random receipts, a cute keychain, half a pack of gum", {"playful": 2}),
        ),
        _q(
            "q8",
            "{Their} Hair & Accessories Habit",
            ("Neatly styled, small matching earrings or a watch", {"polished": 2}),
            ("Messy bun or loosely tied back, big tote or headphones", {"dreamy": 2}),
            ("Always switching clips, scrunchies, rings", {"playful": 2}),
            ("Hair down and natural, little or no jewellery", {"sporty": 2}),
        ),
        _q(
            "q9",
            "The Shoe Giveaway",
            ("Clean white sneakers or neat loafers", {"polished": 2}),
            ("Boots, platforms, or shoes with attitude", {"bold": 2}),
            ("Slides, Crocs, or worn-in comfy sneakers", {"cosy": 2}),
            ("Ballet flats, Mary Janes, or cute colourful sneakers", {"playful": 2}),
        ),
    ),
    "men": (
        _q(
            "q3",
            "The Grooming Check: {their} hair and beard are usually…",
            ("Always freshly trimmed: sharp fade, shaped beard", {"polished": 2}),
            ("Short and tidy, same barber for years", {"sporty": 2}),
            ("Grown out until someone says something", {"dreamy": 2}),
            ("Always experimenting: dyed, curls, a man bun", {"bold": 2}),
        ),
        _q(
            "q4",
            "The Conversation Magnet: {they} could talk for hours about…",
            ("Sports, scores, fantasy league banter", {"sporty": 2}),
            ("Books, history, ideas, random facts", {"dreamy": 2}),
            ("Memes, movies, chaotic stories", {"playful": 2}),
            ("Quiet until warmed up", {"dreamy": 1, "cosy": 1}),
        ),
        _q(
            "q5",
            "{Their} Happy Place",
            ("Out with the boys, last-minute plans", {"playful": 2}),
            ("At home with family or a small circle", {"cosy": 2}),
            ("A date night at a good restaurant", {"polished": 2}),
            ("Alone with headphones, gaming, or with a pet", {"dreamy": 2}),
        ),
        _q(
            "q6",
            "{Their} Free-Time Default",
            ("Gym, football, running", {"sporty": 2}),
            ("Gaming or doomscrolling in bed", {"playful": 2}),
            ("Movies and series", {"cosy": 2}),
            ("Reading, coffee, cooking", {"dreamy": 1, "cosy": 1}),
        ),
        _q(
            "q7",
            "The Pocket Check: what's on {them}?",
            ("Wallet, keys, phone, all neat", {"polished": 2}),
            ("A backpack with everything: charger, bottle, snacks, gym stuff", {"cosy": 2}),
            ("Just a phone", {"sporty": 2}),
            ("Random receipts, a guitar pick, crumpled stuff", {"playful": 2}),
        ),
        _q(
            "q8",
            "The Wrist Check",
            ("A classic watch, always", {"polished": 2}),
            ("A smartwatch or fitness band", {"sporty": 2}),
            ("Bracelets, rings, a chain", {"bold": 2}),
            ("Nothing, ever", {"dreamy": 2}),
        ),
        _q(
            "q9",
            "The Shoe Giveaway",
            ("Clean white sneakers or loafers", {"polished": 2}),
            ("Boots", {"bold": 2}),
            ("Slides or worn-in sneakers", {"cosy": 2}),
            ("Limited-edition sneakers, obsessively", {"bold": 2}),
        ),
    ),
}

PRONOUNS: dict[str, dict[str, str]] = {
    "me": {"they": "you", "their": "your", "them": "you", "Their": "Your"},
    "women": {"they": "she", "their": "her", "them": "her", "Their": "Her"},
    "men": {"they": "he", "their": "his", "them": "him", "Their": "His"},
    "unisex": {"they": "they", "their": "their", "them": "them", "Their": "Their"},
}

SKILL = (
    "How experienced is the knitter?",
    {
        "beginner": "Just starting out",
        "intermediate": "A few projects done",
        "expert": "Bring on the hard stuff",
    },
)

BUILDS = {"slim": -3.0, "athletic": 0.0, "broad": 4.0}  # cm of ease added, men only

# Name = adjective of the second trait + noun of the top trait, e.g. "Dreamy Homebody".
TRAIT_WORDS: dict[str, tuple[str, str]] = {
    "polished": ("Polished", "Classic"),
    "cosy": ("Cosy", "Homebody"),
    "sporty": ("Sporty", "Go-Getter"),
    "playful": ("Playful", "Spark"),
    "dreamy": ("Dreamy", "Daydreamer"),
    "bold": ("Bold", "Trailblazer"),
}

# Our own short lines, one per trait (no famous quotes, no lyrics).
QUOTES = {
    "polished": "Quietly put together, loudly remembered.",
    "cosy": "Warm hands, warm tea, warm heart.",
    "sporty": "Always moving, always warm.",
    "playful": "A little chaos keeps winter fun.",
    "dreamy": "Head in the clouds, feet in wool socks.",
    "bold": "Made to be noticed, built to stay warm.",
}


@dataclass(frozen=True)
class Palette:
    name: str
    pattern: str  # colour A: the motif
    background: str  # colour B: the main colour
    pattern_meaning: str
    background_meaning: str
    pastel: bool = False


PALETTES: dict[str, tuple[Palette, ...]] = {
    "polished": (
        Palette(
            "Midnight & ivory",
            "#1f2a44",
            "#f4efe6",
            "midnight blue for calm confidence",
            "ivory for a clean, put-together finish",
        ),
        Palette(
            "Burgundy & cream", "#6d1f2f", "#f3e6d3", "burgundy for quiet elegance", "cream that goes with everything"
        ),
        Palette("Charcoal & camel", "#2b2b2b", "#c9a57c", "charcoal for sharp lines", "camel for a classic, warm base"),
    ),
    "cosy": (
        Palette("Berry & oat", "#8e2c48", "#efe2cc", "berry for warmth", "oat for comfort"),
        Palette("Cocoa & cream", "#4e3426", "#f3e9dc", "cocoa for slow evenings in", "cream for softness"),
        Palette("Forest & cream", "#2f4f3a", "#f1ead8", "forest green for steadiness", "cream for calm"),
    ),
    "sporty": (
        Palette("Navy & snow", "#1b2a4a", "#fafafa", "navy for focus", "snow white for fresh energy"),
        Palette(
            "Racing green & chalk", "#1f4d3a", "#f4f4ee", "racing green for drive", "chalk white for a clean start"
        ),
        Palette("Scarlet & snow", "#b3202a", "#fbf7f2", "scarlet for energy", "snow white for balance"),
    ),
    "playful": (
        Palette("Raspberry & cloud", "#b0194f", "#f3eefb", "raspberry for fun", "cloud white so it pops", pastel=True),
        Palette("Tomato & butter", "#b8321f", "#fff1c9", "tomato red for big laughs", "butter yellow for sunshine"),
        Palette("Teal & lemon", "#0f5e63", "#fbf3c4", "teal for curiosity", "lemon for a bright mood"),
    ),
    "dreamy": (
        Palette("Plum & lavender", "#4b3a6b", "#e8e1f4", "plum for imagination", "lavender for calm", pastel=True),
        Palette("Dusk blue & cloud", "#2f4a6a", "#eef2f6", "dusk blue for daydreams", "cloud grey for quiet"),
        Palette("Sage & moss", "#3d4f3a", "#dfe6d3", "moss for a grounded mind", "sage for gentle calm"),
    ),
    "bold": (
        Palette("Black & scarlet", "#161616", "#c62828", "black for confidence", "scarlet to stand out"),
        Palette("Cobalt & snow", "#1f3fbf", "#f5f5f5", "cobalt for daring", "snow white for contrast"),
        Palette("Ivory on emerald", "#f2efe8", "#0f4d3a", "ivory to make the motif glow", "emerald for depth"),
    ),
}

# How strongly each choice suits each trait (missing trait = 0).
GARMENT_FIT: Fit = {
    "yoke": {"polished": 1, "playful": 1, "bold": 1, "cosy": 0.5},
    "drop": {"cosy": 1, "sporty": 1, "dreamy": 1, "playful": 0.5, "bold": 0.5},
}
YOKE_STYLE_FIT: dict[str, Fit] = {
    "women": {
        "women-ruffle": {"polished": 1, "playful": 1},
        "women-balloon": {"bold": 1, "playful": 1, "polished": 0.5},
        "women-rollneck": {"cosy": 1, "dreamy": 1, "sporty": 1},
    },
    "men": {
        "men-crew": {"polished": 1, "sporty": 1, "playful": 1},
        "men-turtle": {"bold": 1, "polished": 1, "dreamy": 0.5},
        "men-rugged": {"cosy": 1, "dreamy": 1, "sporty": 0.5},
    },
    "unisex": {
        "men-crew": {"polished": 1, "sporty": 1, "playful": 1},
        "men-turtle": {"bold": 1, "dreamy": 0.5},
        "women-rollneck": {"cosy": 1, "dreamy": 1},
        "men-rugged": {"cosy": 0.5, "sporty": 0.5},
    },
}
NECKLINE_FIT: Fit = {
    "crew": {"sporty": 1, "cosy": 0.5, "playful": 0.5},
    "v": {"polished": 1, "bold": 0.5},
    "mock": {"dreamy": 1, "polished": 0.5},
    "turtle": {"cosy": 1, "bold": 1},
    "boat": {"playful": 1, "dreamy": 0.5},
    "square": {"bold": 0.5, "playful": 1},
    "scoop": {"dreamy": 1},
}
PLACEMENT_FIT: Fit = {
    "chest": {"polished": 1, "sporty": 1},
    "centre": {"cosy": 1, "bold": 1},
    "back": {"bold": 1, "sporty": 0.5},
    "sleeve": {"dreamy": 1},
    "hem": {"dreamy": 0.5, "cosy": 0.5},
    "scattered": {"playful": 1},
}
WINTER_MOTIF_FIT: Fit = {
    "snowflake": {"polished": 1, "dreamy": 1},
    "reindeer": {"bold": 1, "playful": 1, "sporty": 0.5},
    "hearts": {"cosy": 1, "playful": 0.5},
    "pine": {"sporty": 1, "cosy": 0.5},
    "diamonds": {"sporty": 0.5, "polished": 1},
    "star": {"bold": 1, "playful": 0.5},
    "snowman": {"playful": 1, "cosy": 0.5},
    "mitten": {"cosy": 1},
    "moon": {"dreamy": 1.5},
    "mountains": {"sporty": 1, "dreamy": 0.5},
}
# What the AI draws when nothing personal was picked: a winter subject for their top trait.
WINTER_SUBJECTS: dict[str, tuple[str, ...]] = {
    "polished": ("an ornate snowflake", "a classic eight-point star", "a holly sprig with berries"),
    "cosy": ("a steaming mug of cocoa", "a knitted mitten", "a little house with a chimney"),
    "sporty": ("a pine tree", "a pair of skis", "a mountain peak"),
    "playful": ("a smiling snowman", "a penguin in a scarf", "a gingerbread man"),
    "dreamy": ("a crescent moon with stars", "an owl", "a snowy fox"),
    "bold": ("a leaping reindeer", "a howling wolf", "a polar bear"),
}
EASE_BONUS = {"cosy": 4, "dreamy": 4, "bold": 2}
NOT_FOR_MEN = {"hearts", "women-ruffle", "women-balloon", "boat", "square", "scoop"}

# Obsessions. Lines fit the knitting font (24 characters; letters, numbers and ! ' . , - ? ♥).
SPORT_IDEAS: dict[str, tuple[str, tuple[str, ...]]] = {
    "running": ("a running shoe", ("RUN CLUB", "WILL RUN FOR COFFEE")),
    "cricket": ("a cricket bat and ball", ("HOWZAT", "CRICKET IS EVERYTHING")),
    "football": ("a football", ("SUNDAY LEAGUE", "FOOTBALL IS MY THERAPY")),
    "basketball": ("a basketball hoop", ("NOTHING BUT NET",)),
    "gym": ("a dumbbell", ("NO REST DAYS",)),
    "tennis": ("a racket", ("LOVE ALL",)),
    "yoga": ("a lotus", ("NAMASTE IN BED",)),
    "swimming": ("a wave", ("JUST KEEP SWIMMING",)),
    "cycling": ("a bicycle", ("RIDE OR DIE",)),
}
GENERAL_SPORT = ("a ball", ("SPORTS KEEP ME ALIVE",))
OBSESSIONS: dict[str, tuple[str, tuple[str, ...], dict[str, str]]] = {
    # key: (doodle the AI draws, lines, extra line for a sub-choice)
    "music": ("headphones or music notes", ("MUSIC IS MY THERAPY", "ON REPEAT", "HEADPHONES ON, WORLD OFF"), {}),
    "movies": (
        "popcorn or a film reel",
        ("ONE MORE EPISODE", "PLOT TWIST"),
        {"rom-coms": "ROM-COM BELIEVER", "horror": "SCARED BUT WATCHING"},
    ),
    "anime": ("cherry blossoms or a little star", ("MAIN CHARACTER ENERGY", "ONE MORE ARC"), {}),
    "gaming": ("a game controller or a pixel heart", ("ONE MORE GAME", "RESPAWNING"), {"cozy": "COZY GAMER"}),
}
PET_LINES = {"dog": "I PREFER DOGS TO HOOMANS", "cat": "NOT A PEOPLE PERSON", "other": "PET PARENT"}
FOLLOW_UPS = {
    "sports": {"sport": [*SPORT_IDEAS, "other"], "number": "text"},
    "pet": {"kind": ["dog", "cat", "other"], "breed": "text", "colour": "text", "name": "text"},
    "music": {"kind": ["pop", "rock", "indie", "k-pop", "hip-hop", "classical", "bollywood", "a bit of everything"]},
    "movies": {"kind": ["rom-coms", "horror", "thrillers", "comedy", "sci-fi", "comfort rewatches"]},
    "anime": {"vibe": ["action", "romance", "slice of life", "fantasy"]},
    "gaming": {"kind": ["mobile", "console", "pc", "cozy"]},
}
