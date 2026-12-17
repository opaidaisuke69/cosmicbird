"""Entry point for Cosmic Birds (Pygame + Pymunk)."""

from __future__ import annotations

import os

# Lock mobile SDL2 orientation strictly to Landscape (never Portrait!) & enable highest-clarity HD hardware scaling
os.environ.setdefault("SDL_HINT_ORIENTATIONS", "LandscapeLeft LandscapeRight")
os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight")
os.environ.setdefault("SDL_HINT_RENDER_SCALE_QUALITY", "2")
os.environ.setdefault("SDL_HINT_ANDROID_TRAP_BACK_BUTTON", "1")

from game import Game


def main() -> None:
    game = Game(headless=False)
    game.run()


if __name__ == "__main__":
    main()
