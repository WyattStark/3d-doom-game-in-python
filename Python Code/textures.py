import pygame
import os

TEXTURE_RES = 64 

def load_textures(parent_dir):
    """
    Loads all required textures from the 'sprites' folder.
    """
    SPRITE_DIRECTORY = os.path.join(parent_dir, 'sprites')
    
    if not os.path.isdir(SPRITE_DIRECTORY):
        print(f"FATAL ERROR: Sprite directory not found: {SPRITE_DIRECTORY}")
        return None

    try:
        TEXTURES = {
            'wall_brick': pygame.image.load(os.path.join(SPRITE_DIRECTORY, 'wall1.jpg')).convert(),
            'ceiling_concrete': pygame.image.load(os.path.join(SPRITE_DIRECTORY, 'celiling1.jpg')).convert(),
            'floor_wood': pygame.image.load(os.path.join(SPRITE_DIRECTORY, 'floor1.jpg')).convert(),
            'wall_target': pygame.image.load(os.path.join(SPRITE_DIRECTORY, 'wall1.jpg')).convert() 
        }
        
        for key, texture in TEXTURES.items():
            if texture.get_size() != (TEXTURE_RES, TEXTURE_RES):
                 TEXTURES[key] = pygame.transform.scale(texture, (TEXTURE_RES, TEXTURE_RES))
                 
        print("Textures loaded successfully.")
        return TEXTURES
        
    except pygame.error as e:
        print(f"🚨 Error loading texture file: {e}")
        print("Ensure 'wall1.jpg', 'celiling1.jpg', and 'floor1.jpg' exist in the 'sprites' folder.")
        return None