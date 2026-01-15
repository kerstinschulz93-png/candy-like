#!/usr/bin/env python3
"""
Candy Crush-like Game
A simple match-3 puzzle game with swap and disappear animations.
"""

import pygame
import random
import math
from enum import Enum
from dataclasses import dataclass
from typing import Optional, List, Tuple, Set

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 600
WINDOW_HEIGHT = 700
BOARD_SIZE = 8
CELL_SIZE = 60
BOARD_OFFSET_X = (WINDOW_WIDTH - BOARD_SIZE * CELL_SIZE) // 2
BOARD_OFFSET_Y = 100
FPS = 60

# Colors
BACKGROUND_COLOR = (40, 40, 60)
BOARD_COLOR = (60, 60, 80)
GRID_COLOR = (80, 80, 100)
TEXT_COLOR = (255, 255, 255)
SELECTED_COLOR = (255, 255, 255)

# Candy colors (vibrant colors for different candy types)
CANDY_COLORS = [
    (255, 80, 80),    # Red
    (80, 200, 80),    # Green
    (80, 150, 255),   # Blue
    (255, 200, 50),   # Yellow
    (200, 100, 255),  # Purple
    (255, 150, 50),   # Orange
]

NUM_CANDY_TYPES = len(CANDY_COLORS)


class GameState(Enum):
    IDLE = 1
    SELECTED = 2
    SWAPPING = 3
    SWAP_BACK = 4
    REMOVING = 5
    FALLING = 6


@dataclass
class Candy:
    candy_type: int
    row: int
    col: int
    # Animation properties
    x: float = 0.0
    y: float = 0.0
    target_x: float = 0.0
    target_y: float = 0.0
    scale: float = 1.0
    alpha: float = 255.0

    def __post_init__(self):
        self.x = BOARD_OFFSET_X + self.col * CELL_SIZE + CELL_SIZE // 2
        self.y = BOARD_OFFSET_Y + self.row * CELL_SIZE + CELL_SIZE // 2
        self.target_x = self.x
        self.target_y = self.y

    def update_target(self):
        self.target_x = BOARD_OFFSET_X + self.col * CELL_SIZE + CELL_SIZE // 2
        self.target_y = BOARD_OFFSET_Y + self.row * CELL_SIZE + CELL_SIZE // 2

    def is_at_target(self) -> bool:
        return abs(self.x - self.target_x) < 1 and abs(self.y - self.target_y) < 1


class CandyCrushGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Candy Crush")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 48)
        self.small_font = pygame.font.Font(None, 32)

        self.board: List[List[Optional[Candy]]] = []
        self.state = GameState.IDLE
        self.selected: Optional[Tuple[int, int]] = None
        self.swap_candy1: Optional[Candy] = None
        self.swap_candy2: Optional[Candy] = None
        self.matches: Set[Tuple[int, int]] = set()
        self.score = 0
        self.animation_speed = 8.0
        self.remove_speed = 15.0

        self.init_board()

    def init_board(self):
        """Initialize the board with random candies, avoiding initial matches."""
        self.board = [[None for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                candy_type = self.get_valid_candy_type(row, col)
                self.board[row][col] = Candy(candy_type, row, col)

    def get_valid_candy_type(self, row: int, col: int) -> int:
        """Get a candy type that doesn't create an immediate match."""
        invalid_types = set()

        # Check horizontal (left 2 candies)
        if col >= 2:
            if (self.board[row][col-1] and self.board[row][col-2] and
                self.board[row][col-1].candy_type == self.board[row][col-2].candy_type):
                invalid_types.add(self.board[row][col-1].candy_type)

        # Check vertical (top 2 candies)
        if row >= 2:
            if (self.board[row-1][col] and self.board[row-2][col] and
                self.board[row-1][col].candy_type == self.board[row-2][col].candy_type):
                invalid_types.add(self.board[row-1][col].candy_type)

        valid_types = [t for t in range(NUM_CANDY_TYPES) if t not in invalid_types]
        return random.choice(valid_types) if valid_types else random.randint(0, NUM_CANDY_TYPES - 1)

    def get_cell_from_pos(self, pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """Convert screen position to board cell coordinates."""
        x, y = pos
        col = (x - BOARD_OFFSET_X) // CELL_SIZE
        row = (y - BOARD_OFFSET_Y) // CELL_SIZE

        if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
            return (row, col)
        return None

    def are_adjacent(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> bool:
        """Check if two positions are adjacent (not diagonal)."""
        r1, c1 = pos1
        r2, c2 = pos2
        return abs(r1 - r2) + abs(c1 - c2) == 1

    def start_swap(self, pos1: Tuple[int, int], pos2: Tuple[int, int]):
        """Start the swap animation between two candies."""
        r1, c1 = pos1
        r2, c2 = pos2

        self.swap_candy1 = self.board[r1][c1]
        self.swap_candy2 = self.board[r2][c2]

        if self.swap_candy1 and self.swap_candy2:
            # Swap positions in data
            self.swap_candy1.row, self.swap_candy2.row = r2, r1
            self.swap_candy1.col, self.swap_candy2.col = c2, c1
            self.board[r1][c1], self.board[r2][c2] = self.board[r2][c2], self.board[r1][c1]

            # Update targets for animation
            self.swap_candy1.update_target()
            self.swap_candy2.update_target()

            self.state = GameState.SWAPPING

    def reverse_swap(self):
        """Reverse the swap if no match was made."""
        if self.swap_candy1 and self.swap_candy2:
            r1, c1 = self.swap_candy1.row, self.swap_candy1.col
            r2, c2 = self.swap_candy2.row, self.swap_candy2.col

            # Swap back
            self.swap_candy1.row, self.swap_candy2.row = r2, r1
            self.swap_candy1.col, self.swap_candy2.col = c2, c1
            self.board[r1][c1], self.board[r2][c2] = self.board[r2][c2], self.board[r1][c1]

            self.swap_candy1.update_target()
            self.swap_candy2.update_target()

            self.state = GameState.SWAP_BACK

    def find_matches(self) -> Set[Tuple[int, int]]:
        """Find all matching candies (3 or more in a row/column)."""
        matches = set()

        # Check horizontal matches
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE - 2):
                if self.board[row][col] and self.board[row][col+1] and self.board[row][col+2]:
                    if (self.board[row][col].candy_type ==
                        self.board[row][col+1].candy_type ==
                        self.board[row][col+2].candy_type):
                        # Find full extent of match
                        candy_type = self.board[row][col].candy_type
                        c = col
                        while c < BOARD_SIZE and self.board[row][c] and self.board[row][c].candy_type == candy_type:
                            matches.add((row, c))
                            c += 1

        # Check vertical matches
        for col in range(BOARD_SIZE):
            for row in range(BOARD_SIZE - 2):
                if self.board[row][col] and self.board[row+1][col] and self.board[row+2][col]:
                    if (self.board[row][col].candy_type ==
                        self.board[row+1][col].candy_type ==
                        self.board[row+2][col].candy_type):
                        # Find full extent of match
                        candy_type = self.board[row][col].candy_type
                        r = row
                        while r < BOARD_SIZE and self.board[r][col] and self.board[r][col].candy_type == candy_type:
                            matches.add((r, col))
                            r += 1

        return matches

    def start_removing(self, matches: Set[Tuple[int, int]]):
        """Start the removal animation for matched candies."""
        self.matches = matches
        self.score += len(matches) * 10
        self.state = GameState.REMOVING

    def apply_gravity(self):
        """Make candies fall down to fill empty spaces."""
        moved = False

        for col in range(BOARD_SIZE):
            # Find empty spaces from bottom up
            empty_row = BOARD_SIZE - 1
            for row in range(BOARD_SIZE - 1, -1, -1):
                if self.board[row][col] is not None:
                    if row != empty_row:
                        # Move candy down
                        candy = self.board[row][col]
                        self.board[empty_row][col] = candy
                        self.board[row][col] = None
                        candy.row = empty_row
                        candy.update_target()
                        moved = True
                    empty_row -= 1

            # Fill empty spaces at the top with new candies
            for row in range(empty_row, -1, -1):
                candy_type = random.randint(0, NUM_CANDY_TYPES - 1)
                candy = Candy(candy_type, row, col)
                # Start from above the board
                candy.y = BOARD_OFFSET_Y - (empty_row - row + 1) * CELL_SIZE
                candy.update_target()
                self.board[row][col] = candy
                moved = True

        if moved:
            self.state = GameState.FALLING
        else:
            self.state = GameState.IDLE

    def update_animations(self, dt: float):
        """Update all candy animations."""
        all_at_target = True

        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                candy = self.board[row][col]
                if candy:
                    # Move towards target
                    dx = candy.target_x - candy.x
                    dy = candy.target_y - candy.y

                    if abs(dx) > 1 or abs(dy) > 1:
                        candy.x += dx * self.animation_speed * dt
                        candy.y += dy * self.animation_speed * dt
                        all_at_target = False
                    else:
                        candy.x = candy.target_x
                        candy.y = candy.target_y

        return all_at_target

    def update_remove_animation(self, dt: float) -> bool:
        """Update the removal animation. Returns True when complete."""
        all_removed = True

        for row, col in self.matches:
            candy = self.board[row][col]
            if candy:
                candy.scale -= self.remove_speed * dt
                candy.alpha -= self.remove_speed * dt * 50

                if candy.scale > 0:
                    all_removed = False
                else:
                    self.board[row][col] = None

        return all_removed

    def update(self, dt: float):
        """Update game state."""
        if self.state == GameState.SWAPPING:
            if self.update_animations(dt):
                # Check for matches after swap
                matches = self.find_matches()
                if matches:
                    self.start_removing(matches)
                else:
                    self.reverse_swap()

        elif self.state == GameState.SWAP_BACK:
            if self.update_animations(dt):
                self.state = GameState.IDLE
                self.selected = None

        elif self.state == GameState.REMOVING:
            if self.update_remove_animation(dt):
                self.matches = set()
                self.apply_gravity()

        elif self.state == GameState.FALLING:
            if self.update_animations(dt):
                # Check for chain reactions
                matches = self.find_matches()
                if matches:
                    self.start_removing(matches)
                else:
                    self.state = GameState.IDLE

    def draw_candy(self, candy: Candy):
        """Draw a single candy."""
        if candy.scale <= 0 or candy.alpha <= 0:
            return

        color = CANDY_COLORS[candy.candy_type]
        radius = int((CELL_SIZE // 2 - 5) * candy.scale)

        if radius <= 0:
            return

        # Create a surface for the candy with alpha
        size = radius * 2 + 10
        surface = pygame.Surface((size, size), pygame.SRCALPHA)

        # Draw candy with glow effect
        center = size // 2

        # Outer glow
        glow_color = (*color, int(min(255, candy.alpha) * 0.3))
        pygame.draw.circle(surface, glow_color, (center, center), radius + 3)

        # Main candy body
        main_color = (*color, int(min(255, candy.alpha)))
        pygame.draw.circle(surface, main_color, (center, center), radius)

        # Highlight (shine effect)
        highlight_color = (255, 255, 255, int(min(255, candy.alpha) * 0.4))
        highlight_pos = (center - radius // 3, center - radius // 3)
        pygame.draw.circle(surface, highlight_color, highlight_pos, radius // 3)

        # Draw on screen
        self.screen.blit(surface, (int(candy.x) - center, int(candy.y) - center))

    def draw(self):
        """Draw the game."""
        self.screen.fill(BACKGROUND_COLOR)

        # Draw title
        title = self.font.render("Candy Crush", True, TEXT_COLOR)
        self.screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 20))

        # Draw score
        score_text = self.small_font.render(f"Score: {self.score}", True, TEXT_COLOR)
        self.screen.blit(score_text, (WINDOW_WIDTH // 2 - score_text.get_width() // 2, 60))

        # Draw board background
        board_rect = pygame.Rect(
            BOARD_OFFSET_X - 5, BOARD_OFFSET_Y - 5,
            BOARD_SIZE * CELL_SIZE + 10, BOARD_SIZE * CELL_SIZE + 10
        )
        pygame.draw.rect(self.screen, BOARD_COLOR, board_rect, border_radius=10)

        # Draw grid
        for row in range(BOARD_SIZE + 1):
            y = BOARD_OFFSET_Y + row * CELL_SIZE
            pygame.draw.line(self.screen, GRID_COLOR,
                           (BOARD_OFFSET_X, y),
                           (BOARD_OFFSET_X + BOARD_SIZE * CELL_SIZE, y))

        for col in range(BOARD_SIZE + 1):
            x = BOARD_OFFSET_X + col * CELL_SIZE
            pygame.draw.line(self.screen, GRID_COLOR,
                           (x, BOARD_OFFSET_Y),
                           (x, BOARD_OFFSET_Y + BOARD_SIZE * CELL_SIZE))

        # Draw selection highlight
        if self.selected and self.state in [GameState.IDLE, GameState.SELECTED]:
            row, col = self.selected
            rect = pygame.Rect(
                BOARD_OFFSET_X + col * CELL_SIZE + 2,
                BOARD_OFFSET_Y + row * CELL_SIZE + 2,
                CELL_SIZE - 4, CELL_SIZE - 4
            )
            pygame.draw.rect(self.screen, SELECTED_COLOR, rect, 3, border_radius=5)

        # Draw candies
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                candy = self.board[row][col]
                if candy:
                    self.draw_candy(candy)

        # Draw instructions
        if self.state == GameState.IDLE:
            inst_text = self.small_font.render("Click to select, then click adjacent candy to swap", True, (150, 150, 150))
            self.screen.blit(inst_text, (WINDOW_WIDTH // 2 - inst_text.get_width() // 2, WINDOW_HEIGHT - 40))

        pygame.display.flip()

    def handle_click(self, pos: Tuple[int, int]):
        """Handle mouse click."""
        if self.state not in [GameState.IDLE, GameState.SELECTED]:
            return

        cell = self.get_cell_from_pos(pos)
        if not cell:
            self.selected = None
            self.state = GameState.IDLE
            return

        if self.selected is None:
            self.selected = cell
            self.state = GameState.SELECTED
        elif self.selected == cell:
            self.selected = None
            self.state = GameState.IDLE
        elif self.are_adjacent(self.selected, cell):
            self.start_swap(self.selected, cell)
            self.selected = None
        else:
            self.selected = cell

    def run(self):
        """Main game loop."""
        running = True

        while running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r:
                        # Reset game
                        self.score = 0
                        self.selected = None
                        self.state = GameState.IDLE
                        self.init_board()

            self.update(dt)
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    game = CandyCrushGame()
    game.run()
