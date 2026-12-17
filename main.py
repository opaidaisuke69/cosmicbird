"""Entry point for Cosmic Birds (Pygame + Pymunk)."""

from __future__ import annotations

from game import Game


def main() -> None:
    game = Game(headless=False)
    game.run()


if __name__ == "__main__":
    main()
