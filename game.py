import pygame
import math
import sys
import json
import os
import random

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 1200, 800
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
BLUE = (50, 50, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
GREY = (100, 100, 100)
GREEN = (50, 255, 50)
DARK_GREY = (30, 30, 30)

# Setup Screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Light & Mirrors Game")
clock = pygame.time.Clock()

# Font
font = pygame.font.SysFont('Arial', 24)
big_font = pygame.font.SysFont('Arial', 72)

def distance(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def normalize(v):
    length = math.hypot(v[0], v[1])
    if length == 0: return (0, 0)
    return (v[0] / length, v[1] / length)

def reflect(direction, normal):
    # R = D - 2*(D.N)*N
    # D and N should be normalized
    dx, dy = direction
    nx, ny = normal
    dot = dx * nx + dy * ny
    rx = dx - 2 * dot * nx
    ry = dy - 2 * dot * ny
    return (rx, ry)

class Labyrinth:
    def __init__(self, width, height, levels_completed):
        self.width = width
        self.height = height
        self.levels_completed = levels_completed
        self.cell_size = 80 # Size of maze cells
        self.cols = width // self.cell_size
        self.rows = height // self.cell_size
        self.walls = []
        
        self.start_pos = [self.cell_size // 2, self.cell_size // 2]
        self.player_pos = list(self.start_pos)
        self.player_radius = 10
        self.player_speed = 5
        
        # Goal is in bottom right
        self.goal_rect = pygame.Rect(
            (self.cols - 1) * self.cell_size + 20, 
            (self.rows - 1) * self.cell_size + 20, 
            self.cell_size - 40, 
            self.cell_size - 40
        )
        
        self.finished = False
        self.win = False
        
        self.generate_maze()
        
    def generate_maze(self):
        # Recursive backtracker
        visited = set()
        stack = []
        
        # (x, y)
        current = (0, 0)
        visited.add(current)
        stack.append(current)
        
        # Map of walls: (x, y) -> [top, right, bottom, left]
        # True means wall exists
        self.grid = {}
        for y in range(self.rows):
            for x in range(self.cols):
                self.grid[(x, y)] = [True, True, True, True]
                
        while stack:
            x, y = current
            # Get unvisited neighbors
            neighbors = []
            # Top
            if y > 0 and (x, y-1) not in visited: neighbors.append(('top', (x, y-1)))
            # Right
            if x < self.cols-1 and (x+1, y) not in visited: neighbors.append(('right', (x+1, y)))
            # Bottom
            if y < self.rows-1 and (x, y+1) not in visited: neighbors.append(('bottom', (x, y+1)))
            # Left
            if x > 0 and (x-1, y) not in visited: neighbors.append(('left', (x-1, y)))
            
            if neighbors:
                direction, next_cell = random.choice(neighbors)
                nx, ny = next_cell
                
                # Remove walls
                if direction == 'top':
                    self.grid[(x, y)][0] = False
                    self.grid[(nx, ny)][2] = False
                elif direction == 'right':
                    self.grid[(x, y)][1] = False
                    self.grid[(nx, ny)][3] = False
                elif direction == 'bottom':
                    self.grid[(x, y)][2] = False
                    self.grid[(nx, ny)][0] = False
                elif direction == 'left':
                    self.grid[(x, y)][3] = False
                    self.grid[(nx, ny)][1] = False
                    
                visited.add(next_cell)
                stack.append(next_cell)
                current = next_cell
            else:
                current = stack.pop()
                
        # Convert grid to rects
        self.walls = []
        for y in range(self.rows):
            for x in range(self.cols):
                cx = x * self.cell_size
                cy = y * self.cell_size
                walls = self.grid[(x, y)]
                
                # Thickness
                th = 4
                
                # Top
                if walls[0]: self.walls.append(pygame.Rect(cx, cy, self.cell_size, th))
                # Right
                if walls[1]: self.walls.append(pygame.Rect(cx + self.cell_size - th, cy, th, self.cell_size))
                # Bottom
                if walls[2]: self.walls.append(pygame.Rect(cx, cy + self.cell_size - th, self.cell_size, th))
                # Left
                if walls[3]: self.walls.append(pygame.Rect(cx, cy, th, self.cell_size))

    def update(self):
        if self.finished: return

        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: dx = -self.player_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx = self.player_speed
        if keys[pygame.K_UP] or keys[pygame.K_w]: dy = -self.player_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: dy = self.player_speed
        
        # Move X
        self.player_pos[0] += dx
        player_rect = pygame.Rect(self.player_pos[0] - self.player_radius, self.player_pos[1] - self.player_radius, self.player_radius*2, self.player_radius*2)
        
        # Check collision X
        for w in self.walls:
            if player_rect.colliderect(w):
                # DIE - Reset
                self.player_pos = list(self.start_pos)
                return 

        # Move Y
        self.player_pos[1] += dy
        player_rect = pygame.Rect(self.player_pos[0] - self.player_radius, self.player_pos[1] - self.player_radius, self.player_radius*2, self.player_radius*2)
        
        # Check collision Y
        for w in self.walls:
            if player_rect.colliderect(w):
                # DIE - Reset
                self.player_pos = list(self.start_pos)
                return
                
        # Check Bounds
        if self.player_pos[0] < 0 or self.player_pos[0] > self.width or self.player_pos[1] < 0 or self.player_pos[1] > self.height:
             self.player_pos = list(self.start_pos)
             
        # Check Goal
        if self.goal_rect.collidepoint(self.player_pos[0], self.player_pos[1]):
            self.finished = True
            self.win = True

    def draw(self, surface):
        surface.fill(BLACK)
        
        # Light settings
        light_radius = 750 # Covers a quadrant diagonally (approx 720px)
        base_color = BLACK # Same as background
        
        # Active lights based on levels completed
        # 0: TL, 1: TR, 2: BL, 3: BR (Reading order)
        light_positions = [
            pygame.math.Vector2(0, 0),
            pygame.math.Vector2(self.width, 0),
            pygame.math.Vector2(0, self.height),
            pygame.math.Vector2(self.width, self.height)
        ]
        
        active_lights = []
        for i in range(self.levels_completed):
            if i < 4:
                active_lights.append(light_positions[i])

        for w in self.walls:
            # Calculate lighting for this wall
            center = pygame.math.Vector2(w.center)
            
            total_intensity = 0.0
            
            for light_pos in active_lights:
                d = center.distance_to(light_pos)
                if d < light_radius:
                    # Linear falloff
                    intensity = 1.0 - (d / light_radius)
                    # Make it fall off sharper
                    intensity = intensity * intensity
                    total_intensity += intensity
            
            # Clamp intensity
            total_intensity = min(1.0, total_intensity)
            
            # If unlit, it's base_color
            # If lit, it interpolates to GREY/WHITE
            
            if total_intensity <= 0:
                color = base_color
            else:
                # Interpolate between base_color and (200, 200, 200)
                r = base_color[0] + (200 - base_color[0]) * total_intensity
                g = base_color[1] + (200 - base_color[1]) * total_intensity
                b = base_color[2] + (200 - base_color[2]) * total_intensity
                color = (int(r), int(g), int(b))
                
            pygame.draw.rect(surface, color, w)
            
        # Draw Goal
        pygame.draw.rect(surface, GREEN, self.goal_rect)
        
        # Draw Player
        pygame.draw.circle(surface, RED, (int(self.player_pos[0]), int(self.player_pos[1])), self.player_radius)
        
        # Draw Lights (Visual indicator in corners)
        for i, pos in enumerate(light_positions):
            # If light is active, draw it yellow, else dark
            color = YELLOW if i < self.levels_completed and i < 4 else (30, 30, 30)
            pygame.draw.circle(surface, color, (int(pos.x), int(pos.y)) if i%2==0 else (int(pos.x-20 if i==1 or i==3 else pos.x+20), int(pos.y+20 if i==0 or i==1 else pos.y-20)), 15) 
            # Adjusting indicator positions to be inside screen
            
        # Fix indicators positions properly
        indicator_positions = [
            (20, 20), (self.width - 20, 20), (20, self.height - 20), (self.width - 20, self.height - 20)
        ]
        for i, pos in enumerate(indicator_positions):
             color = YELLOW if i < self.levels_completed and i < 4 else (30, 30, 30)
             pygame.draw.circle(surface, color, pos, 15)
             pygame.draw.circle(surface, WHITE, pos, 15, 2)
            
        if self.finished:
            # Final Message
            overlay = pygame.Surface((self.width, self.height))
            overlay.set_alpha(200)
            overlay.fill(BLACK)
            surface.blit(overlay, (0, 0))
            
            text = big_font.render("ESCAPED!", True, GREEN)
            tr = text.get_rect(center=(self.width//2, self.height//2))
            surface.blit(text, tr)
            
            sub = font.render("Press ESC to Quit", True, WHITE)
            sr = sub.get_rect(center=(self.width//2, self.height//2 + 60))
            surface.blit(sub, sr)

class Button:
    def __init__(self, x, y, w, h, text, callback, color=GREY, hover_color=(150, 150, 150)):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.callback = callback
        self.color = color
        self.hover_color = hover_color
        self.hovered = False

    def draw(self, surface):
        color = self.hover_color if self.hovered else self.color
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, WHITE, self.rect, 2)
        
        text_surf = font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.hovered:
                self.callback()

class ProgressBar:
    def __init__(self, x, y, w, h, max_value, color=GREEN):
        self.rect = pygame.Rect(x, y, w, h)
        self.max_value = max_value
        self.current_value = max_value
        self.color = color

    def update(self, value):
        self.current_value = max(0, min(self.max_value, value))

    def draw(self, surface):
        # Background
        pygame.draw.rect(surface, (50, 50, 50), self.rect)
        
        # Foreground (Progress)
        # Calculate width based on percentage
        ratio = self.current_value / self.max_value
        if ratio > 0:
            fill_rect = pygame.Rect(self.rect.x, self.rect.y, self.rect.width * ratio, self.rect.height)
            
            # Color transition based on time left
            color = self.color
            if ratio < 0.2:
                color = RED
            elif ratio < 0.5:
                color = YELLOW
                
            pygame.draw.rect(surface, color, fill_rect)
        pygame.draw.rect(surface, WHITE, self.rect, 2)

class Mirror:
    def __init__(self, x, y, length, angle_deg, order_id):
        self.pos = pygame.math.Vector2(x, y)
        self.length = length
        self.angle = angle_deg  # Degrees
        self.order_id = order_id
        self.hovered = False
        self.selected = False
        self.is_hit_correctly = False
        self.is_hit = False # Hit at all
        self.incidence_angle = 0.0
        self.width = 6

    def get_endpoints(self):
        rad = math.radians(self.angle)
        dx = math.cos(rad) * (self.length / 2)
        dy = math.sin(rad) * (self.length / 2)
        start = self.pos + pygame.math.Vector2(-dx, -dy)
        end = self.pos + pygame.math.Vector2(dx, dy)
        return start, end

    def get_normal(self):
        # Normal is perpendicular to the mirror surface
        rad = math.radians(self.angle - 90)
        return pygame.math.Vector2(math.cos(rad), math.sin(rad))

    def draw(self, surface):
        start, end = self.get_endpoints()
        color = CYAN if self.is_hit_correctly else WHITE
        if self.selected:
            color = YELLOW
        elif self.hovered:
            color = (200, 200, 255)
            
        pygame.draw.line(surface, color, start, end, self.width)
        # Draw Pivot
        pygame.draw.circle(surface, GREY, (int(self.pos.x), int(self.pos.y)), 5)
        
        # Draw ID
        text = font.render(str(self.order_id), True, WHITE)
        surface.blit(text, (self.pos.x - 10, self.pos.y - 20))

    def contains_point(self, p):
        # Simple bounding box check for selection
        start, end = self.get_endpoints()
        # Distance from point to line segment
        l2 = self.length * self.length
        if l2 == 0: return distance(p, self.pos) < 10
        
        t = ((p[0] - start.x) * (end.x - start.x) + (p[1] - start.y) * (end.y - start.y)) / l2
        t = max(0, min(1, t))
        proj = start + (end - start) * t
        return distance(p, (proj.x, proj.y)) < 15

    def move(self, new_pos):
        self.pos = pygame.math.Vector2(new_pos)

class Obstacle:
    def __init__(self, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)

    def draw(self, surface):
        pygame.draw.rect(surface, GREY, self.rect)

    def contains_point(self, p):
        return self.rect.collidepoint(p)

    def move(self, new_pos):
        self.rect.center = new_pos

class Target:
    def __init__(self, x, y, radius):
        self.pos = pygame.math.Vector2(x, y)
        self.radius = radius
        self.active = False

    def draw(self, surface):
        color = GREEN if self.active else RED
        # Glass sphere look
        pygame.draw.circle(surface, color, (int(self.pos.x), int(self.pos.y)), self.radius)
        pygame.draw.circle(surface, WHITE, (int(self.pos.x - self.radius/3), int(self.pos.y - self.radius/3)), self.radius//3, 1)

    def contains_point(self, p):
        return distance(p, self.pos) < self.radius

    def move(self, new_pos):
        self.pos = pygame.math.Vector2(new_pos)
        
class LightBeam:
    def __init__(self, start_pos, angle_deg):
        self.start_pos = pygame.math.Vector2(start_pos)
        self.angle = angle_deg

    def contains_point(self, p):
        return distance(p, self.start_pos) < 10

    def move(self, new_pos):
        self.start_pos = pygame.math.Vector2(new_pos)
        
    def cast(self, mirrors, obstacles, target):
        path = [self.start_pos]
        
        rad = math.radians(self.angle)
        direction = pygame.math.Vector2(math.cos(rad), math.sin(rad))
        current_pos = self.start_pos
        
        # Reset mirrors hit status
        for m in mirrors:
            m.is_hit_correctly = False
            m.is_hit = False
            m.incidence_angle = 0.0
        target.active = False
        
        max_bounces = 20
        hit_sequence = []
        
        ray_length = 2000 # Max distance per step if no hit
        
        for _ in range(max_bounces):
            closest_hit = None
            min_dist = float('inf')
            hit_obj = None
            hit_normal = None
            
            # Check Mirrors
            for m in mirrors:
                start, end = m.get_endpoints()
                hit = line_intersection(current_pos, current_pos + direction * ray_length, start, end)
                if hit:
                    d = current_pos.distance_to(hit)
                    if d < min_dist and d > 1: # Avoid self-intersection
                        min_dist = d
                        closest_hit = hit
                        hit_obj = m
                        # Determine normal based on incoming side
                        normal = m.get_normal()
                        if direction.dot(normal) > 0:
                            normal = -normal
                        hit_normal = normal

            # Check Obstacles
            for obs in obstacles:
                # Check all 4 sides
                rect = obs.rect
                lines = [
                    ((rect.left, rect.top), (rect.right, rect.top)),
                    ((rect.right, rect.top), (rect.right, rect.bottom)),
                    ((rect.right, rect.bottom), (rect.left, rect.bottom)),
                    ((rect.left, rect.bottom), (rect.left, rect.top))
                ]
                for p1, p2 in lines:
                    hit = line_intersection(current_pos, current_pos + direction * ray_length, pygame.math.Vector2(p1), pygame.math.Vector2(p2))
                    if hit:
                        d = current_pos.distance_to(hit)
                        if d < min_dist and d > 1:
                            min_dist = d
                            closest_hit = hit
                            hit_obj = obs
                            # Normal for rect side
                            if p1[1] == p2[1]: # Horizontal
                                hit_normal = pygame.math.Vector2(0, -1 if p1[1] == rect.top else 1)
                            else: # Vertical
                                hit_normal = pygame.math.Vector2(-1 if p1[0] == rect.left else 1, 0)

            # Check Target
            # Circle intersection
            # Vector from ray origin to circle center
            f = current_pos - target.pos
            a = direction.dot(direction)
            b = 2 * f.dot(direction)
            c = f.dot(f) - target.radius * target.radius
            discriminant = b*b - 4*a*c
            
            if discriminant >= 0:
                discriminant = math.sqrt(discriminant)
                t1 = (-b - discriminant) / (2*a)
                t2 = (-b + discriminant) / (2*a)
                
                t = -1
                if t1 > 0.001 and t2 > 0.001: t = min(t1, t2)
                elif t1 > 0.001: t = t1
                elif t2 > 0.001: t = t2
                
                if t > 0:
                    hit_pos = current_pos + direction * t
                    d = current_pos.distance_to(hit_pos)
                    if d < min_dist and d > 1:
                        min_dist = d
                        closest_hit = hit_pos
                        hit_obj = target
                        hit_normal = (hit_pos - target.pos).normalize()

            # Screen bounds (optional, just to stop ray)
            
            if closest_hit:
                path.append(closest_hit)
                current_pos = closest_hit
                
                if isinstance(hit_obj, Mirror):
                    hit_sequence.append(hit_obj.order_id)
                    
                    hit_obj.is_hit = True
                    # Incidence Angle: angle between -direction and normal
                    # direction and hit_normal are normalized
                    dot_prod = (-direction).dot(hit_normal)
                    dot_prod = max(-1.0, min(1.0, dot_prod))
                    hit_obj.incidence_angle = math.degrees(math.acos(dot_prod))
                    
                    direction = direction.reflect(hit_normal)
                    # Check if hit in correct order so far
                    expected = [i+1 for i in range(len(hit_sequence))]
                    if hit_sequence == expected:
                        hit_obj.is_hit_correctly = True
                    else:
                        # If we hit a mirror out of order, we just reflect but it's not "correct"
                        pass
                elif isinstance(hit_obj, Target):
                    # Check win condition
                    # Must have hit all mirrors in order: 1, 2, 3...
                    expected_sequence = [i+1 for i in range(len(mirrors))]
                    if hit_sequence == expected_sequence:
                        target.active = True
                    break # Stop at target
                else: # Obstacle
                    break # Stop at obstacle
            else:
                path.append(current_pos + direction * ray_length)
                break
                
        return path

def line_intersection(p1, p2, p3, p4):
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4
    
    denom = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
    if denom == 0:
        return None
    
    ua = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denom
    ub = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / denom
    
    if 0 <= ua <= 1 and 0 <= ub <= 1:
        return pygame.math.Vector2(x1 + ua * (x2 - x1), y1 + ua * (y2 - y1))
    return None

class Game:
    def __init__(self):
        self.current_level = 1
        self.total_levels = 4
        self.game_won = False
        self.game_over = False
        self.level_complete_timer = 0
        self.level_complete_delay = 120
        
        # Timer settings (2 minutes = 120 seconds)
        self.max_time = 120
        self.time_left = self.max_time
        self.start_ticks = pygame.time.get_ticks()
        
        self.progress_bar = ProgressBar(WIDTH//2 - 200, 10, 400, 20, self.max_time)
        
        self.edit_mode = False
        self.dragging = False
        self.selected_obj = None # Can be Mirror, Obstacle, Target, or LightBeam
        
        self.mirrors = []
        self.obstacles = []
        self.target = None
        self.light_beam = None
        
        self.levels_data = self.load_levels_data()
        self.load_level(self.current_level)
        
        # Labyrinth
        self.labyrinth = None
        self.in_labyrinth = False
        self.debug_lights = 0
        
        # Buttons
        btn_y = HEIGHT - 50
        self.buttons = [
            Button(10, btn_y, 100, 40, "Prev", self.prev_level),
            Button(120, btn_y, 100, 40, "Next", self.next_level),
            Button(230, btn_y, 100, 40, "Edit Mode", self.toggle_edit_mode),
            Button(340, btn_y, 100, 40, "Save", self.save_current_level),
            Button(450, btn_y, 100, 40, f"Lights: {self.debug_lights}", self.cycle_debug_lights),
            Button(560, btn_y, 100, 40, "Go Maze", self.go_to_maze)
        ]

    def load_levels_data(self):
        try:
            with open("levels.json", "r") as f:
                return json.load(f)
        except FileNotFoundError:
            print("levels.json not found!")
            sys.exit(1)

    def load_level(self, level_num):
        self.current_level = level_num
        
        # Get level data
        str_level = str(level_num)
        if str_level not in self.levels_data["levels"]:
            # Fallback or error
            str_level = "1"
            
        data = self.levels_data["levels"][str_level]
        
        # Create Mirrors
        self.mirrors = []
        for m_data in data["mirrors"]:
            self.mirrors.append(Mirror(m_data["x"], m_data["y"], m_data["length"], m_data["angle"], m_data["id"]))
            
        # Create Obstacles
        self.obstacles = []
        for o_data in data["obstacles"]:
            self.obstacles.append(Obstacle(o_data["x"], o_data["y"], o_data["w"], o_data["h"]))
            
        # Create Target
        t_data = data["target"]
        self.target = Target(t_data["x"], t_data["y"], t_data["radius"])
        
        # Create LightBeam
        l_data = data["light_beam"]
        self.light_beam = LightBeam((l_data["x"], l_data["y"]), l_data["angle"])
        
        self.game_won = False
        self.level_complete_timer = 0
        self.selected_obj = None
        self.dragging = False
        
        # Reset mirror selection
        for m in self.mirrors:
            m.selected = False

    def prev_level(self):
        if self.current_level > 1:
            self.load_level(self.current_level - 1)

    def next_level(self):
        if self.current_level < self.total_levels:
            self.load_level(self.current_level + 1)

    def toggle_edit_mode(self):
        self.edit_mode = not self.edit_mode
        self.buttons[2].text = "Play Mode" if self.edit_mode else "Edit Mode"
        self.selected_obj = None
        self.dragging = False
        for m in self.mirrors: m.selected = False

    def save_current_level(self):
        # Update internal data structure from current objects
        level_str = str(self.current_level)
        
        # Update Mirrors
        mirrors_data = []
        for m in self.mirrors:
            mirrors_data.append({
                "x": int(m.pos.x),
                "y": int(m.pos.y),
                "length": m.length,
                "angle": int(m.angle),
                "id": m.order_id
            })
            
        # Update Obstacles
        obstacles_data = []
        for o in self.obstacles:
            obstacles_data.append({
                "x": int(o.rect.x),
                "y": int(o.rect.y),
                "w": o.rect.w,
                "h": o.rect.h
            })
            
        # Update Target
        target_data = {
            "x": int(self.target.pos.x),
            "y": int(self.target.pos.y),
            "radius": self.target.radius
        }
        
        # Update LightBeam
        light_data = {
            "x": int(self.light_beam.start_pos.x),
            "y": int(self.light_beam.start_pos.y),
            "angle": self.light_beam.angle
        }
        
        # Save to data structure
        self.levels_data["levels"][level_str] = {
            "mirrors": mirrors_data,
            "obstacles": obstacles_data,
            "target": target_data,
            "light_beam": light_data
        }
        
        # Write to file
        with open("levels.json", "w") as f:
            json.dump(self.levels_data, f, indent=2)
            
        print(f"Level {self.current_level} saved to levels.json")

    def cycle_debug_lights(self):
        self.debug_lights = (self.debug_lights + 1) % 5
        self.buttons[4].text = f"Lights: {self.debug_lights}"

    def go_to_maze(self):
        self.start_labyrinth(self.debug_lights)

    def start_labyrinth(self, levels_completed):
        self.in_labyrinth = True
        self.labyrinth = Labyrinth(WIDTH, HEIGHT, levels_completed)

    def run(self):
        running = True
        while running:
            current_time = pygame.time.get_ticks()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.KEYDOWN and self.in_labyrinth:
                     if event.key == pygame.K_ESCAPE:
                         running = False

                # Handle buttons (only in main game)
                if not self.in_labyrinth:
                    for btn in self.buttons:
                        btn.handle_event(event)

                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        if not self.in_labyrinth:
                            # Check buttons first
                            clicked_btn = False
                            for btn in self.buttons:
                                if btn.rect.collidepoint(event.pos):
                                    clicked_btn = True
                                    break
                            if clicked_btn: continue

                            # Object interaction
                            mx, my = event.pos
                            if self.edit_mode:
                                # Try to select any object
                                clicked_obj = None
                                
                                # Check Mirrors
                                for m in self.mirrors:
                                    if m.contains_point((mx, my)):
                                        clicked_obj = m
                                        break
                                
                                # Check Obstacles
                                if not clicked_obj:
                                    for o in self.obstacles:
                                        if o.contains_point((mx, my)):
                                            clicked_obj = o
                                            break
                                
                                # Check Target
                                if not clicked_obj and self.target.contains_point((mx, my)):
                                    clicked_obj = self.target
                                    
                                # Check LightBeam
                                if not clicked_obj and self.light_beam.contains_point((mx, my)):
                                    clicked_obj = self.light_beam
                                    
                                if clicked_obj:
                                    self.selected_obj = clicked_obj
                                    self.dragging = True
                                    # Clear other selections
                                    for m in self.mirrors: m.selected = False
                                    if isinstance(clicked_obj, Mirror):
                                        clicked_obj.selected = True
                                else:
                                    self.dragging = False
                                    self.selected_obj = None
                                    for m in self.mirrors: m.selected = False
                                    
                            else:
                                # Play mode - only mirrors rotation
                                clicked_mirror = None
                                for m in self.mirrors:
                                    if m.contains_point((mx, my)):
                                        clicked_mirror = m
                                        break
                                
                                if clicked_mirror:
                                    for m in self.mirrors: m.selected = False
                                    clicked_mirror.selected = True
                                    self.selected_obj = clicked_mirror
                                    self.dragging = True
                                else:
                                    self.dragging = False
                                    for m in self.mirrors: m.selected = False
                                    self.selected_obj = None

                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        self.dragging = False

            # Logic
            if self.in_labyrinth:
                self.labyrinth.update()
            else:
                # Update Timer (only if playing)
                if not self.edit_mode:
                    elapsed_seconds = (current_time - self.start_ticks) / 1000.0
                    self.time_left = max(0, self.max_time - elapsed_seconds)
                    self.progress_bar.update(self.time_left)
                    
                    if self.time_left <= 0:
                        # Time Run Out -> Go to Labyrinth
                        # Levels completed = current_level - 1 (since current not finished)
                        # But technically if they are on level 1 and fail, 0 completed.
                        self.start_labyrinth(self.current_level - 1)

                mx, my = pygame.mouse.get_pos()
                if self.dragging and self.selected_obj:
                    if self.edit_mode:
                        self.selected_obj.move((mx, my))
                    else:
                        # Play mode - rotate mirror
                        if isinstance(self.selected_obj, Mirror):
                            dx = mx - self.selected_obj.pos.x
                            dy = my - self.selected_obj.pos.y
                            if dx != 0 or dy != 0:
                                angle = math.degrees(math.atan2(dy, dx))
                                self.selected_obj.angle = angle

                # Button hovers
                for btn in self.buttons:
                    if btn.rect.collidepoint((mx, my)):
                        btn.hovered = True
                    else:
                        btn.hovered = False
                        
                # Update existing game logic (mirrors hovered etc)
                for m in self.mirrors:
                    m.hovered = m.contains_point((mx, my))

                # Raycasting and Win Logic
                path = self.light_beam.cast(self.mirrors, self.obstacles, self.target)
                
                if not self.edit_mode:
                    if self.target.active:
                        self.level_complete_timer += 1
                        if self.level_complete_timer >= self.level_complete_delay:
                            if self.current_level < self.total_levels:
                                self.next_level()
                            else:
                                # All levels complete -> Go to Labyrinth with 4 lights
                                self.start_labyrinth(4)
                    else:
                        self.level_complete_timer = 0

            # Drawing
            screen.fill(BLACK)
            
            if self.in_labyrinth:
                self.labyrinth.draw(screen)
            else:
                # Draw Obstacles
                for obs in self.obstacles:
                    obs.draw(screen)
                    
                # Draw Target
                self.target.draw(screen)
                
                # Draw Mirrors
                for m in self.mirrors:
                    m.draw(screen)
                    
                # Draw Light Beam
                if len(path) > 1:
                    # Create a surface for the beam with alpha channel for soft edges
                    beam_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    
                    # Draw layers from outer (wide/transparent) to inner (thin/opaque)
                    # This creates a gradient effect on the sides
                    layers = [
                        (18, (*YELLOW, 30)),   # Width 18, very faint
                        (14, (*YELLOW, 60)),   # Width 14, faint
                        (10, (*YELLOW, 100)),  # Width 10, visible
                        (6, (*YELLOW, 180)),   # Width 6, bright
                        (2, (255, 255, 255, 255)) # Core width 2, White/Brightest
                    ]
                    
                    for width, color in layers:
                        pygame.draw.lines(beam_surface, color, False, path, width)
                        
                    screen.blit(beam_surface, (0, 0))

                # Draw Source
                pygame.draw.circle(screen, YELLOW, (int(self.light_beam.start_pos.x), int(self.light_beam.start_pos.y)), 10)
                
                # Draw Level Complete Message
                if self.target.active:
                    win_text = font.render(f"Level {self.current_level} Complete! Next level in {max(0, (self.level_complete_delay - self.level_complete_timer) // 60 + 1)}...", True, GREEN)
                    screen.blit(win_text, (WIDTH//2 - win_text.get_width()//2, 50))

                # Draw Instructions
                mode_text = "EDIT MODE - Drag objects to move" if self.edit_mode else "PLAY MODE - Drag mirrors to rotate"
                instr = font.render(f"Level {self.current_level}/{self.total_levels} - {mode_text}", True, WHITE)
                screen.blit(instr, (10, 10))
                
                # Draw Buttons
                for btn in self.buttons:
                    btn.draw(screen)
                    
                # Draw Progress Bar
                self.progress_bar.draw(screen)
                
                # Draw Physics Info
                if self.selected_obj and isinstance(self.selected_obj, Mirror):
                    info_x = WIDTH - 320
                    info_y = 10
                    line_height = 30
                    padding = 10
                    box_height = 4 * line_height + 2 * padding
                    
                    pygame.draw.rect(screen, (30, 30, 40), (info_x, info_y, 310, box_height))
                    pygame.draw.rect(screen, GREY, (info_x, info_y, 310, box_height), 2)
                    
                    title = font.render(f"Mirror {self.selected_obj.order_id} Dynamics", True, CYAN)
                    screen.blit(title, (info_x + padding, info_y + padding))
                    
                    txt_angle = font.render(f"Angle (θ): {self.selected_obj.angle:.1f}°", True, WHITE)
                    screen.blit(txt_angle, (info_x + padding, info_y + padding + line_height))
                    
                    if self.selected_obj.is_hit:
                        txt_inc = font.render(f"Incidence (θi): {self.selected_obj.incidence_angle:.1f}°", True, YELLOW)
                        screen.blit(txt_inc, (info_x + padding, info_y + padding + line_height * 2))
                        txt_ref = font.render(f"Reflection (θr): {self.selected_obj.incidence_angle:.1f}°", True, YELLOW)
                        screen.blit(txt_ref, (info_x + padding, info_y + padding + line_height * 3))
                    else:
                        txt_inc = font.render("Beam Not Hitting", True, GREY)
                        screen.blit(txt_inc, (info_x + padding, info_y + padding + line_height * 2))

            pygame.display.flip()
            clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    Game().run()
