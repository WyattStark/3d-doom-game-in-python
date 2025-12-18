import pygame
import sys
import os
import textures # Importing the textures file
import math

# --- Configuration: File Paths & Scaling ---
CODE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PARENT_DIRECTORY = os.path.dirname(CODE_DIRECTORY) # D:\3d python game

# Directories for assets
SPRITE_DIRECTORY = os.path.join(PARENT_DIRECTORY, 'sprites')
SOUND_DIRECTORY = os.path.join(PARENT_DIRECTORY, 'sounds')

# Scaling and Speed Constants
SPRITE_SCALE_FACTOR = 3 
FPS = 60
ANIMATION_FPS = 12
FRAME_DURATION = FPS // ANIMATION_FPS
MOUSE_SENSITIVITY = 0.002 
PLAYER_SPEED = 0.05
FOV = math.pi / 3

# Safety Limit for raycasting drawing
MAX_WALL_HEIGHT = 5000 
TEXTURE_RES = 64 # Must match resolution in textures.py

# --- Game State Constants ---
STATE_MENU = 0
STATE_TUTORIAL = 1
STATE_GAME = 2

# --- Pygame Setup & Initialization ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
HALF_HEIGHT = SCREEN_HEIGHT // 2

pygame.init()
pygame.mixer.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Wyatts Doom and Wolf Game")
clock = pygame.time.Clock()

# --- Game Globals ---
current_game_state = STATE_MENU
current_level_key = 'tut'

player_x, player_y = 0, 0
player_angle = math.pi / 2
current_map = []
MAP_W, MAP_H = 0, 0

weapon_sprites = {}
revolver_sound = None 
TEXTURES = {}
is_mouse_locked = False # Mouse starts unlocked in the menu

current_sprite = 'idle'
SHOOT_SEQUENCE = ['shoot2', 'shoot3', 'shoot1'] 
animation_frame_index = 0
animation_timer = 0

# --- Debug Menu Globals ---
debug_menu_open = False
show_fps = False
show_position = False
show_minimap = False
noclip_mode = False
debug_god_mode = False

# --- Map Definitions ---
# 1 = Brick Wall, 2 = Target Wall
BASE_MAP = [
    [1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 1, 0, 1],
    [1, 0, 1, 0, 0, 1, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1]
]

TUTORIAL_MAP = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 1, 1, 1, 1, 0, 0, 1],
    [1, 0, 1, 0, 0, 1, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 1],
    [1, 0, 0, 0, 1, 0, 2, 0, 1], # 2 = Target for range
    [1, 1, 1, 1, 1, 1, 1, 1, 1]
]

LEVELS = {
    'tut': {'map': TUTORIAL_MAP, 'spawn_x': 1.5, 'spawn_y': 1.5, 'map_w': len(TUTORIAL_MAP[0]), 'map_h': len(TUTORIAL_MAP)},
    'base_level': {'map': BASE_MAP, 'spawn_x': 1.5, 'spawn_y': 1.5, 'map_w': len(BASE_MAP[0]), 'map_h': len(BASE_MAP)}
}

# --- Initialization Functions ---
def load_assets():
    """Loads sprites and sound."""
    
    global TEXTURES
    TEXTURES = textures.load_textures(PARENT_DIRECTORY)
    if TEXTURES is None:
        pygame.quit()
        sys.exit()

    if not os.path.isdir(SPRITE_DIRECTORY) or not os.path.isdir(SOUND_DIRECTORY):
        print("FATAL ERROR: Asset directories not found.")
        pygame.quit()
        sys.exit()

    sprites = {}
    sprite_files = {
        'idle': 'revol_idle1.png',
        'shoot1': 'revolv_shoot1.png',
        'shoot2': 'revolv_shoot2.png',
        'shoot3': 'revolv_shoot3.png'
    }

    try:
        for name, filename in sprite_files.items():
            full_path = os.path.join(SPRITE_DIRECTORY, filename)
            original = pygame.image.load(full_path).convert_alpha() 
            w, h = original.get_size()
            sprites[name] = pygame.transform.scale(original, (w * SPRITE_SCALE_FACTOR, h * SPRITE_SCALE_FACTOR))

    except pygame.error as e:
        print(f"🚨 Error loading weapon sprite file: {e}")
        pygame.quit()
        sys.exit()

    try:
        sound_path = os.path.join(SOUND_DIRECTORY, 'revolv_sound.wav')
        sound = pygame.mixer.Sound(sound_path)
        return sprites, sound

    except pygame.error as e:
        print(f"🚨 Error loading sound file: {e}")
        pygame.quit()
        sys.exit()

def toggle_mouse_lock():
    """Toggles mouse visibility and lock state."""
    global is_mouse_locked
    is_mouse_locked = not is_mouse_locked
    pygame.mouse.set_visible(not is_mouse_locked)
    pygame.event.set_grab(is_mouse_locked)


def start_level(level_key):
    """Initializes player position and map for a given level."""
    global current_map, MAP_W, MAP_H, player_x, player_y, player_angle, current_level_key, current_game_state, is_mouse_locked
    
    level_data = LEVELS.get(level_key)
    if level_data is None:
        print(f"Error: Level '{level_key}' not found.")
        return
        
    current_level_key = level_key
    current_map = level_data['map']
    MAP_W = level_data['map_w']
    MAP_H = level_data['map_h']
    player_x = level_data['spawn_x']
    player_y = level_data['spawn_y']
    player_angle = math.pi / 2
    
    # Lock the mouse when entering the level
    if not is_mouse_locked:
        toggle_mouse_lock()
    
    if level_key == 'tut':
        current_game_state = STATE_TUTORIAL
    else:
        current_game_state = STATE_GAME


# --- Game Logic Functions ---

def move_player(keys):
    global player_x, player_y
    
    move_x = PLAYER_SPEED * math.cos(player_angle)
    move_y = PLAYER_SPEED * math.sin(player_angle)
    strafe_x = PLAYER_SPEED * math.cos(player_angle - math.pi / 2)
    strafe_y = PLAYER_SPEED * math.sin(player_angle - math.pi / 2)
    
    new_x, new_y = player_x, player_y
    
    # W (Forward)
    if keys[pygame.K_w]:
        new_x += move_x
        new_y += move_y
    # S (Backward)
    if keys[pygame.K_s]:
        new_x -= move_x
        new_y -= move_y
        
    # A (Strafe Left)
    if keys[pygame.K_a]:
        new_x += strafe_x
        new_y += strafe_y

    # D (Strafe Right)
    if keys[pygame.K_d]:
        new_x -= strafe_x
        new_y -= strafe_y
        
    # Collision check (skip if noclip is enabled)
    if noclip_mode:
        player_x = new_x
        player_y = new_y
    else:
        if 0 < int(new_y) < MAP_H and 0 < int(new_x) < MAP_W and current_map[int(new_y)][int(new_x)] == 0:
            player_x = new_x
            player_y = new_y

def raycast():
    # Helper to select wall texture based on map value
    def get_wall_texture(map_val):
        if map_val == 1:
            return TEXTURES['wall_brick']
        if map_val == 2:
            return TEXTURES['wall_target']
        return TEXTURES['wall_brick']
        
    # 1. Draw Floor and Ceiling (PERFORMANCE FIX: Using fast solid colors instead of slow texture mapping)
    
    # Draw Ceiling (Top Half) - Darker color
    screen.fill((50, 50, 50), (0, 0, SCREEN_WIDTH, HALF_HEIGHT))
    # Draw Floor (Bottom Half) - Lighter color
    screen.fill((80, 80, 80), (0, HALF_HEIGHT, SCREEN_WIDTH, HALF_HEIGHT))

    # NOTE: The slow texture-mapped loop below has been REMOVED for performance.
    # If you later decide to use NumPy (pygame.surfarray), the original loop can be optimized.
    
    # 2. Draw Walls (Textured Raycasting)
    for column in range(SCREEN_WIDTH):
        screen_x = 2 * column / SCREEN_WIDTH - 1
        angle_offset = math.atan2(screen_x, 1 / math.tan(FOV / 2))
        ray_angle = player_angle + angle_offset
        ray_dir_x = math.cos(ray_angle)
        ray_dir_y = math.sin(ray_angle)
        map_x = int(player_x)
        map_y = int(player_y)
        delta_dist_x = abs(1 / ray_dir_x) if ray_dir_x != 0 else sys.float_info.max
        delta_dist_y = abs(1 / ray_dir_y) if ray_dir_y != 0 else sys.float_info.max

        if ray_dir_x < 0:
            step_x = -1
            side_dist_x = (player_x - map_x) * delta_dist_x
        else:
            step_x = 1
            side_dist_x = (map_x + 1.0 - player_x) * delta_dist_x

        if ray_dir_y < 0:
            step_y = -1
            side_dist_y = (player_y - map_y) * delta_dist_y
        else:
            step_y = 1
            side_dist_y = (map_y + 1.0 - player_y) * delta_dist_y
            
        hit = 0
        side = 0
        while hit == 0:
            if side_dist_x < side_dist_y:
                side_dist_x += delta_dist_x
                map_x += step_x
                side = 0
            else:
                side_dist_y += delta_dist_y
                map_y += step_y
                side = 1
                
            if 0 <= map_x < MAP_W and 0 <= map_y < MAP_H and current_map[map_y][map_x] > 0:
                hit = current_map[map_y][map_x]
                
        if side == 0:
            perp_wall_dist = (map_x - player_x + (1 - step_x) / 2) / ray_dir_x
            wall_hit_x = player_y + perp_wall_dist * ray_dir_y
        else:
            perp_wall_dist = (map_y - player_y + (1 - step_y) / 2) / ray_dir_y
            wall_hit_x = player_x + perp_wall_dist * ray_dir_x
            
        wall_hit_x -= math.floor(wall_hit_x)
            
        if perp_wall_dist > 0.01:
            wall_height = int(SCREEN_HEIGHT / perp_wall_dist)
            wall_height = min(wall_height, MAX_WALL_HEIGHT)
        else:
            wall_height = SCREEN_HEIGHT

        draw_start = max(0, HALF_HEIGHT - wall_height // 2)
        draw_end = min(SCREEN_HEIGHT, HALF_HEIGHT + wall_height // 2)
        
        tex_x = int(wall_hit_x * TEXTURE_RES)
        if side == 0 and ray_dir_x > 0: tex_x = TEXTURE_RES - tex_x - 1
        if side == 1 and ray_dir_y < 0: tex_x = TEXTURE_RES - tex_x - 1
        
        wall_texture = get_wall_texture(hit)
        
        wall_strip = wall_texture.subsurface(tex_x, 0, 1, TEXTURE_RES)
        wall_strip = pygame.transform.scale(wall_strip, (1, draw_end - draw_start))
        
        screen.blit(wall_strip, (column, draw_start))
        
        # Apply Shading (Darker on Y-walls)
        if side == 1:
            shading_rect = pygame.Surface((1, draw_end - draw_start)).convert_alpha()
            shading_rect.fill((0, 0, 0, 128))
            screen.blit(shading_rect, (column, draw_start))

def draw_weapon_overlay():
    global current_sprite
    if not weapon_sprites: return
        
    sprite_image = weapon_sprites.get(current_sprite, weapon_sprites['idle'])
    sprite_rect = sprite_image.get_rect()
    sprite_x = (SCREEN_WIDTH // 2) - (sprite_rect.width // 2)
    sprite_y = SCREEN_HEIGHT - sprite_rect.height 
    
    screen.blit(sprite_image, (sprite_x, sprite_y))


# --- Menu & Tutorial Functions ---

def draw_text(text, font_size, color, x, y, align='center'):
    font = pygame.font.Font(None, font_size)
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    if align == 'center':
        text_rect.center = (x, y)
    elif align == 'left':
        text_rect.midleft = (x, y)
        
    screen.blit(text_surface, text_rect)

def draw_menu():
    screen.fill((0, 0, 0))
    draw_text("Wyatts Doom and Wolf Game", 80, (255, 255, 255), SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4)
    
    draw_text("Levels:", 50, (200, 200, 200), SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)
    
    tut_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2, 200, 50)
    pygame.draw.rect(screen, (50, 50, 50), tut_rect)
    draw_text("TUT", 40, (255, 255, 0), SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 25)

    base_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 70, 200, 50)
    pygame.draw.rect(screen, (50, 50, 50), base_rect)
    draw_text("BASE LEVEL", 40, (255, 255, 0), SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 95)
    
    return {'tut': tut_rect, 'base_level': base_rect}

def handle_menu_click(menu_rects, mouse_pos):
    if menu_rects['tut'].collidepoint(mouse_pos):
        start_level('tut')
    elif menu_rects['base_level'].collidepoint(mouse_pos):
        start_level('base_level')

def draw_tutorial_message():
    message_line1 = "Welcome to Wyatts Python 3D Game"
    message_line2 = "WASD to move | Left Click to shoot"
    message_line3 = "SPACE to Pause/Unlock Mouse | F3 for Debug Menu"
    
    box_width = 700
    box_height = 110
    box_rect = pygame.Rect(SCREEN_WIDTH // 2 - box_width // 2, SCREEN_HEIGHT - box_height - 20, box_width, box_height)
    s = pygame.Surface((box_width, box_height)).convert_alpha()
    s.fill((0, 0, 0, 150))
    screen.blit(s, box_rect)
    
    y_start = SCREEN_HEIGHT - box_height - 15
    draw_text(message_line1, 30, (255, 255, 255), SCREEN_WIDTH // 2, y_start + 15)
    draw_text(message_line2, 25, (255, 255, 0), SCREEN_WIDTH // 2, y_start + 45)
    draw_text(message_line3, 25, (255, 255, 0), SCREEN_WIDTH // 2, y_start + 75)


# --- Debug Menu Functions ---

def draw_debug_overlay():
    """Draws persistent debug information (FPS, position, minimap) when enabled."""
    y_offset = 10
    
    # FPS Counter
    if show_fps:
        fps_text = f"FPS: {int(clock.get_fps())}"
        draw_text(fps_text, 24, (0, 255, 0), 10, y_offset, align='left')
        y_offset += 25
    
    # Player Position
    if show_position:
        pos_text = f"Pos: ({player_x:.2f}, {player_y:.2f})"
        angle_deg = math.degrees(player_angle) % 360
        angle_text = f"Angle: {angle_deg:.1f}°"
        draw_text(pos_text, 24, (0, 255, 0), 10, y_offset, align='left')
        y_offset += 25
        draw_text(angle_text, 24, (0, 255, 0), 10, y_offset, align='left')
        y_offset += 25
    
    # Status Indicators
    if noclip_mode:
        draw_text("NOCLIP", 24, (255, 0, 255), 10, y_offset, align='left')
        y_offset += 25
    
    if debug_god_mode:
        draw_text("GOD MODE", 24, (255, 215, 0), 10, y_offset, align='left')
        y_offset += 25
    
    # Minimap
    if show_minimap:
        draw_minimap()

def draw_minimap():
    """Draws a simple top-down minimap in the corner."""
    minimap_size = 150
    minimap_x = SCREEN_WIDTH - minimap_size - 10
    minimap_y = 10
    cell_size = minimap_size // max(MAP_W, MAP_H)
    
    # Draw background
    minimap_surf = pygame.Surface((minimap_size, minimap_size))
    minimap_surf.fill((0, 0, 0))
    minimap_surf.set_alpha(180)
    
    # Draw map
    for y in range(MAP_H):
        for x in range(MAP_W):
            if current_map[y][x] > 0:
                color = (100, 100, 100) if current_map[y][x] == 1 else (255, 0, 0)
                pygame.draw.rect(minimap_surf, color, 
                               (x * cell_size, y * cell_size, cell_size, cell_size))
    
    # Draw player
    player_pixel_x = int(player_x * cell_size)
    player_pixel_y = int(player_y * cell_size)
    pygame.draw.circle(minimap_surf, (0, 255, 0), (player_pixel_x, player_pixel_y), 3)
    
    # Draw direction indicator
    dir_length = 8
    end_x = player_pixel_x + int(dir_length * math.cos(player_angle))
    end_y = player_pixel_y + int(dir_length * math.sin(player_angle))
    pygame.draw.line(minimap_surf, (255, 255, 0), (player_pixel_x, player_pixel_y), (end_x, end_y), 2)
    
    screen.blit(minimap_surf, (minimap_x, minimap_y))

def draw_debug_menu():
    """Draws the interactive debug menu overlay."""
    menu_width = 400
    menu_height = 450
    menu_x = SCREEN_WIDTH // 2 - menu_width // 2
    menu_y = SCREEN_HEIGHT // 2 - menu_height // 2
    
    # Draw semi-transparent background
    menu_surf = pygame.Surface((menu_width, menu_height))
    menu_surf.fill((20, 20, 20))
    menu_surf.set_alpha(240)
    screen.blit(menu_surf, (menu_x, menu_y))
    
    # Draw border
    pygame.draw.rect(screen, (0, 255, 0), (menu_x, menu_y, menu_width, menu_height), 3)
    
    # Title
    draw_text("DEBUG MENU", 48, (0, 255, 0), SCREEN_WIDTH // 2, menu_y + 35)
    draw_text("Press F3 to close", 24, (150, 150, 150), SCREEN_WIDTH // 2, menu_y + 70)
    
    # Menu options
    y_pos = menu_y + 110
    line_height = 35
    
    options = [
        (f"[F] Show FPS: {'ON' if show_fps else 'OFF'}", (0, 255, 0) if show_fps else (255, 255, 255)),
        (f"[P] Show Position: {'ON' if show_position else 'OFF'}", (0, 255, 0) if show_position else (255, 255, 255)),
        (f"[M] Show Minimap: {'ON' if show_minimap else 'OFF'}", (0, 255, 0) if show_minimap else (255, 255, 255)),
        (f"[N] Noclip Mode: {'ON' if noclip_mode else 'OFF'}", (255, 0, 255) if noclip_mode else (255, 255, 255)),
        (f"[G] God Mode: {'ON' if debug_god_mode else 'OFF'}", (255, 215, 0) if debug_god_mode else (255, 255, 255)),
        ("", (255, 255, 255)),  # Spacer
        ("[T] Teleport to Tutorial", (255, 255, 0)),
        ("[B] Teleport to Base Level", (255, 255, 0)),
        ("", (255, 255, 255)),  # Spacer
        ("[R] Reset Position", (255, 100, 100)),
    ]
    
    for text, color in options:
        if text:
            draw_text(text, 28, color, menu_x + 20, y_pos, align='left')
        y_pos += line_height
    
    # Controls info at bottom
    draw_text("Arrow Keys: Adjust FOV | +/-: Adjust Speed", 20, (150, 150, 150), 
              SCREEN_WIDTH // 2, menu_y + menu_height - 30)

def handle_debug_input(keys):
    """Handles keyboard input for debug menu toggles."""
    global show_fps, show_position, show_minimap, noclip_mode, debug_god_mode
    global player_x, player_y, player_angle, PLAYER_SPEED, FOV
    
    if keys[pygame.K_f]:
        show_fps = not show_fps
        pygame.time.wait(150)  # Debounce
    
    if keys[pygame.K_p]:
        show_position = not show_position
        pygame.time.wait(150)
    
    if keys[pygame.K_m]:
        show_minimap = not show_minimap
        pygame.time.wait(150)
    
    if keys[pygame.K_n]:
        noclip_mode = not noclip_mode
        pygame.time.wait(150)
    
    if keys[pygame.K_g]:
        debug_god_mode = not debug_god_mode
        pygame.time.wait(150)
    
    if keys[pygame.K_t]:
        start_level('tut')
        pygame.time.wait(150)
    
    if keys[pygame.K_b]:
        start_level('base_level')
        pygame.time.wait(150)
    
    if keys[pygame.K_r]:
        # Reset to spawn position
        level_data = LEVELS.get(current_level_key)
        if level_data:
            player_x = level_data['spawn_x']
            player_y = level_data['spawn_y']
            player_angle = math.pi / 2
        pygame.time.wait(150)
    
    # FOV adjustment
    if keys[pygame.K_LEFT]:
        FOV = max(math.pi / 6, FOV - 0.05)
    if keys[pygame.K_RIGHT]:
        FOV = min(math.pi / 2, FOV + 0.05)
    
    # Speed adjustment
    if keys[pygame.K_EQUALS] or keys[pygame.K_PLUS]:
        PLAYER_SPEED = min(0.2, PLAYER_SPEED + 0.01)
    if keys[pygame.K_MINUS]:
        PLAYER_SPEED = max(0.01, PLAYER_SPEED - 0.01)


# --- Game Initialization ---
weapon_sprites, revolver_sound = load_assets()
current_game_state = STATE_MENU

# Ensure mouse is visible and unlocked at startup
pygame.mouse.set_visible(True)
pygame.event.set_grab(False)
is_mouse_locked = False


# --- Main Game Loop ---
running = True
while running:
    
    mouse_pos = pygame.mouse.get_pos()
    menu_rects = {}
    
    # CRITICAL FIX: Generate menu rectangles and draw the menu BEFORE checking for clicks
    if current_game_state == STATE_MENU:
        menu_rects = draw_menu()
        
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
        # --- Handle ESC Key Press (Exit/Quit only) ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if current_game_state == STATE_MENU:
                running = False
                
        # --- Handle SPACEBAR Press (Toggle Lock/Pause) ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            if current_game_state == STATE_TUTORIAL or current_game_state == STATE_GAME:
                toggle_mouse_lock()
        
        # --- Handle F3 Key Press (Toggle Debug Menu) ---
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
            if current_game_state == STATE_TUTORIAL or current_game_state == STATE_GAME:
                debug_menu_open = not debug_menu_open
                # Unlock mouse when opening debug menu
                if debug_menu_open and is_mouse_locked:
                    toggle_mouse_lock()

        if current_game_state == STATE_MENU and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Click handling is now reliable because menu_rects has been populated
            if menu_rects:
                handle_menu_click(menu_rects, mouse_pos)

        elif is_mouse_locked and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Shooting only allowed if the mouse is currently locked (in game)
            if current_sprite == 'idle':
                animation_frame_index = 0
                current_sprite = SHOOT_SEQUENCE[animation_frame_index]
                animation_timer = FRAME_DURATION
                revolver_sound.play()
    
    # --- State Handling (Drawing/Logic) ---
    
    # We skip the STATE_MENU block here because the menu was already drawn above.
        
    if current_game_state == STATE_TUTORIAL or current_game_state == STATE_GAME:
        
        # Handle debug menu input
        if debug_menu_open:
            keys = pygame.key.get_pressed()
            handle_debug_input(keys)
        
        # We only process movement, mouse look, and animation if the mouse is locked.
        if is_mouse_locked and not debug_menu_open:
            
            # 1. Handle Input (Movement and Look)
            keys = pygame.key.get_pressed()
            move_player(keys)
            
            # MOUSE LOOK CONTROL
            mouse_dx, mouse_dy = pygame.mouse.get_rel()
            player_angle += mouse_dx * MOUSE_SENSITIVITY
            
            # Animation Update (Runs only if the mouse is locked)
            if animation_timer > 0:
                animation_timer -= 1
                
                if animation_timer == 0:
                    animation_frame_index += 1
                    
                    if animation_frame_index < len(SHOOT_SEQUENCE):
                        current_sprite = SHOOT_SEQUENCE[animation_frame_index]
                        animation_timer = FRAME_DURATION
                    else:
                        current_sprite = 'idle'
                        animation_frame_index = 0 

        # 2. Render the 3D view (Raycasting) - Always render the world
        raycast()
        
        # 3. Draw the 2D Weapon Sprite Overlay
        draw_weapon_overlay()

        # 4. Draw tutorial message
        if current_game_state == STATE_TUTORIAL:
            draw_tutorial_message()
            
        # 5. Draw Debug Overlay (FPS, position, minimap)
        draw_debug_overlay()
        
        # 6. Draw Debug Menu if open
        if debug_menu_open:
            draw_debug_menu()
            
        # 7. Draw Pause Message if not locked and debug menu not open
        if not is_mouse_locked and not debug_menu_open:
             draw_text("PAUSED - Press SPACE to Resume", 50, (255, 0, 0), SCREEN_WIDTH // 2, HALF_HEIGHT)


    # 8. Update Display
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()