from support import check_connection
from settings import *
from timer import Timer
from monster import Monster
import random

class Entity(pygame.sprite.Sprite):
    def __init__(self, position, frames, groups, direction):
        super().__init__(groups)
        self.z = WORLD_LAYERS['main']

        # Graphics
        (self.frame_index,
         self.frames,
         self.facing_direction) = 0, frames, direction

        # Sprite setup
        self.image = self.frames[self.facing_direction][self.frame_index]
        self.rect = self.image.get_frect(center=position)
        self.hitbox = self.rect.inflate(-(self.rect.width / 2), -90)

        self.y_sort = self.rect.centery

        self.speed = 400
        self.direction = vector(0, 0)
        self.blocked = False

    def animate(self, dt):
        moving = bool(self.direction)
        if moving:
            if self.direction.x != 0:
                self.facing_direction = 'right' if self.direction.x > 0 else 'left'

            if self.direction.y != 0:
                self.facing_direction = 'down' if self.direction.y > 0 else 'up'

        self.frame_index = self.frame_index + 8 * dt if self.direction else 0
        self.image = self.frames[self.facing_direction][int(self.frame_index) % len(self.frames[self.facing_direction])]

    def change_facing_direction(self, target_position):
        relation = vector(target_position) - vector(self.rect.center)
        if abs(relation.y) < 30:
            self.facing_direction = 'right' if relation.x > 0 else 'left'
        elif abs(relation.x) < 30:
            self.facing_direction = 'down' if relation.y > 0 else 'up'

    def block(self):
        self.blocked = True
        self.direction = vector(0, 0)

    def unblock(self):
        self.blocked = False

class Player(Entity):
    def __init__(self, position, frames, groups, direction, collision_sprites):
        super().__init__(position, frames, groups, direction)
        self.collision_sprites = collision_sprites
        self.noticed = False

    def input(self):
        keys = pygame.key.get_pressed()
        input_vector = vector()
        if keys[pygame.K_UP]:
            input_vector.y -= 1
        if keys[pygame.K_DOWN]:
            input_vector.y += 1

        if keys[pygame.K_LEFT]:
            input_vector.x -= 1
        if keys[pygame.K_RIGHT]:
            input_vector.x += 1

        self.direction = input_vector

    def movement(self, dt):
        self.direction = self.direction.normalize() if self.direction else self.direction
        self.hitbox.centerx += self.direction.x * self.speed * dt
        self.collisions('horizontal')
        self.hitbox.centery += self.direction.y * self.speed * dt
        self.collisions('vertical')
        self.rect.center = self.hitbox.center

    def collisions(self, axis):
        for sprite in self.collision_sprites:
            if sprite.hitbox.colliderect(self.hitbox):
                if axis == 'horizontal':
                    if self.direction.x > 0:
                        self.hitbox.right = sprite.hitbox.left
                    if self.direction.x < 0:
                        self.hitbox.left = sprite.hitbox.right
                elif axis == 'vertical':
                    if self.direction.y > 0:
                        self.hitbox.bottom = sprite.hitbox.top
                    if self.direction.y < 0:
                        self.hitbox.top = sprite.hitbox.bottom
                self.rect.center = self.hitbox.center

    def update(self, dt):
        self.y_sort = self.rect.centery
        if not self.blocked:
            self.input()
            self.movement(dt)
        self.animate(dt)


class Character(Entity):
    def __init__(self, position, frames, groups, direction, character_data, player, create_dialogue,
                 collision_sprites, radius, nurse, notice_sound):

        super().__init__(position, frames, groups, direction)
        self.character_data = character_data
        self.player = player
        self.create_dialogue = create_dialogue
        self.collision_rects = [sprite.rect for sprite in collision_sprites if sprite is not self]
        self.nurse = nurse
        self.monsters = {i: Monster(name, level) for i, (name, level) in character_data['monsters'].items()} if 'monsters' in character_data else None

        # Movement
        self.has_moved = False
        self.can_rotate = True
        self.has_noticed = False
        self.radius = int(radius) #Needs to be converted to int from Tiled

        # Looking around
        self.view_directions = character_data['directions']
        self.timers = {
            'look around': Timer(1500, autostart=True, repeat=True, function=self.look_around),
            'notice': Timer(1100, function=self.start_move)
        }
        self.notice_sound = notice_sound
        self.notice_sound.set_volume(0.5)

    def get_dialogue(self):
        return self.character_data['dialog'][f'{'defeated' if self.character_data['defeated'] else 'default'}']

    def raycast(self):
        if (
                check_connection(radius=self.radius, entity=self, target=self.player) and self.has_line_of_sight()
                and not self.has_moved and not self.has_noticed
        ):
            self.player.block()
            self.player.change_facing_direction(self.rect.center)
            self.timers['notice'].activate()
            self.can_rotate = False
            self.has_noticed = True
            self.player.noticed = True
            self.notice_sound.play()

    def has_line_of_sight(self):
        if vector(self.rect.center).distance_to(self.player.rect.center) < self.radius:
            collisions = [bool(rect.clipline(self.rect.center, self.player.rect.center)) for rect in self.collision_rects] # List of booleans
            return not any(collisions) # any() checks for any True values

    def start_move(self):
        relation = (vector(self.player.rect.center) - vector(self.rect.center)).normalize()
        self.direction = vector(round(relation.x), round(relation.y)) # Makes character only move straight, no diagonal movement

    def move(self, dt):
       if not self.has_moved and self.direction:
            if not self.hitbox.inflate(40, 40).colliderect(self.player.hitbox):
                self.rect.center += self.direction * self.speed * dt
                self.hitbox.center = self.rect.center
            else:
                self.direction = vector(0, 0)
                self.has_moved = True
                self.create_dialogue(self)
                self.player.noticed = False

    def look_around(self):
        if self.can_rotate:
            self.facing_direction = random.choice(self.character_data['directions'])

    def update(self, dt):
        for timer in self.timers.values():
            timer.update()
        self.animate(dt)
        if self.character_data['look_around']:
            self.raycast()
            self.move(dt)
