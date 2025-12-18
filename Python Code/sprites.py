import pygame
import sys
import os

# --- Configuration ---
# Set the specific directory where your sprite images are located
SPRITE_DIRECTORY = r'D:\3d python game\sprites' 

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
BLACK = (0, 0, 0)

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("DOOM-Style Weapon Sprite Loader")
clock = pygame.time.Clock()

# --- Sprite Loading Function ---

def load_weapon_sprites():
    """
    Loads and prepares the weapon sprites from the specified directory.
    Returns a dictionary of loaded and converted sprites.
    """
    sprites = {}

    # Construct the full paths to the image files
    idle_path = os.path.join(SPRITE_DIRECTORY, 'revol_idle1.png')
    shoot_path = os.path.join(SPRITE_DIRECTORY, 'revolv_shoot1.png')

    try:
        # Load the idle sprite
        idle_sprite = pygame.image.load(idle_path).convert_alpha()
        sprites['idle'] = idle_sprite

        # Load the shooting sprite
        shoot_sprite = pygame.image.load(shoot_path).convert_alpha()
        sprites['shoot'] = shoot_sprite

    except pygame.error as e:
        print(f"🚨 Error loading sprite file: {e}")
        print(f"Please ensure both 'revol_idle1.png' and 'revolv_shoot1.png' exist in the directory:")
        print(f"    {SPRITE_DIRECTORY}")
        pygame.quit()
        sys.exit()

    print(f"Sprites loaded successfully from {SPRITE_DIRECTORY}")
    return sprites

# --- Main Game Loop ---

def run_game():
    # Load all sprites
    weapon_sprites = load_weapon_sprites()
    
    current_sprite = 'idle'
    is_shooting = False
    
    # Get the rectangle of the current sprite (using idle for initial dimensions)
    sprite_rect = weapon_sprites[current_sprite].get_rect()
    
    running = True
    while running:
        # --- Event Handling ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            
            # Key pressed: Switch to shoot sprite
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and not is_shooting:
                is_shooting = True
                current_sprite = 'shoot'
            
            # Key released: Switch back to idle sprite
            if event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
                is_shooting = False
                current_sprite = 'idle'

        # --- Drawing ---
        screen.fill(BLACK)
        
        # Get the current sprite image
        sprite_image = weapon_sprites[current_sprite]
        
        # Recalculate position for center-bottom placement
        # Update sprite size and position
        sprite_rect.size = sprite_image.get_size()
        sprite_x = (SCREEN_WIDTH // 2) - (sprite_rect.width // 2)
        sprite_y = SCREEN_HEIGHT - sprite_rect.height 
        
        # Draw the sprite overlayed on the screen
        screen.blit(sprite_image, (sprite_x, sprite_y))

        # --- Update Display ---
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == '__main__':
    # Add a check to confirm the directory exists before trying to load
    if not os.path.isdir(SPRITE_DIRECTORY):
        print(f"FATAL ERROR: The specified directory does not exist or is inaccessible:")
        print(f"    {SPRITE_DIRECTORY}")
        print("Please create the folder and place your PNG files inside.")
    else:
        run_game()