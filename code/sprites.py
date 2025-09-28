import pygame.sprite
import random
from support import draw_bar
from timer import Timer

from settings import *


# Overworld sprites
class Sprite(pygame.sprite.Sprite):
    def __init__(self, position, surface, groups, z=WORLD_LAYERS['main']):
        super().__init__(groups)
        self.image = surface
        self.rect = self.image.get_frect(topleft=position)
        self.z = z
        self.y_sort = self.rect.centery
        self.hitbox = self.rect.copy()


class CollidableSprite(Sprite):
    def __init__(self, position, surface, groups):
        super().__init__(position, surface, groups)
        self.hitbox = self.rect.inflate(-30, -self.rect.height * 0.8)


class BorderSprite(Sprite):
    def __init__(self, position, surface, groups):
        super().__init__(position, surface, groups)
        self.hitbox = self.rect.copy()


class TransitionSprite(Sprite):
    def __init__(self, position, size, target, groups):
        surface = pygame.Surface(size)
        super().__init__(position, surface, groups)
        self.target = target


class MonsterPatchSprite(Sprite):
    def __init__(self, position, surface, groups, biome, monsters, level):
        self.biome = biome
        self.monsters = monsters.split(',')
        self.level = level

        super().__init__(position, surface, groups, z=WORLD_LAYERS['main' if biome != 'sand' else 'bg'])
        self.y_sort -= 40


class AnimatedSprite(Sprite):
    def __init__(self, position, frames, groups, z=WORLD_LAYERS['main']):
        self.frame_index, self.frames, self.animation_speed = 0, frames, ANIMATION_SPEED
        super().__init__(position=position, surface=self.frames[self.frame_index], groups=groups, z=z)

    def animate(self, dt):
        self.frame_index += self.animation_speed * dt
        self.image = self.frames[int(self.frame_index) % len(self.frames)]

    def update(self, dt):
        self.animate(dt)


# Battle sprites
class MonsterSprite(pygame.sprite.Sprite):
    def __init__(self, position, frames, groups, monster, index, position_index, entity, apply_attack, create_monster):
        # Data
        self.index = index
        self.position_index = position_index
        self.entity = entity
        self.monster = monster
        self.frame_index, self.frames, self.state = 0, frames, 'idle'
        self.z = BATTLE_LAYERS['monster']
        self.highlight = False
        self.target_sprite = None
        self.current_attack = None
        self.apply_attack = apply_attack
        self.create_monster = create_monster

        # Sprite setup
        super().__init__(groups)
        self.image = self.frames[self.state][self.frame_index]
        self.rect = self.image.get_frect(center=position)
        self.animation_speed = ANIMATION_SPEED + random.uniform(-1, 1)

        # Timers
        self.timers = {
            'remove highlight': Timer(duration=200, function=lambda: self.set_highlight(False)),
            'kill': Timer(duration=600, function=self.destroy)
        }

    def animate(self, dt):
        self.frame_index += self.animation_speed * dt
        if self.state == 'attack' and self.frame_index >= len(self.frames['attack']):
            self.apply_attack(self.target_sprite, self. current_attack, self.monster.get_base_damage(self.current_attack))
            self.state = 'idle'

        self.adjusted_frame_index = int(self.frame_index % len(self.frames[self.state]))
        self.image = self.frames[self.state][self.adjusted_frame_index]

        if self.highlight:
            white_surface = pygame.mask.from_surface(self.image).to_surface()
            white_surface.set_colorkey('black')
            self.image = white_surface

    def set_highlight(self, value):
        self.highlight = value
        if value:
            self.timers['remove highlight'].activate()

    def activate_attack(self, target_sprite, attack):
        self.state = 'attack'
        self.frame_index = 0
        self.target_sprite = target_sprite
        self.current_attack = attack
        self.monster.reduce_energy(attack=attack)

    def delayed_kill(self, new_monster):
        if not self.timers['kill'].active:
            self.next_monster_data = new_monster
            self.timers['kill'].activate()

    def destroy(self):
        if self.next_monster_data:
            self.create_monster(*self.next_monster_data)

        self.kill()

    def update(self, dt):
        for timer in self.timers.values():
            timer.update()
        self.animate(dt)
        self.monster.update(dt)


class MonsterOutlineSprite(pygame.sprite.Sprite):
    def __init__(self, monster_sprite, groups, frames):
        super().__init__(groups)
        self.z = BATTLE_LAYERS['outline']
        self.monster_sprite = monster_sprite
        self.frames = frames

        self.image = self.frames[self.monster_sprite.state][self.monster_sprite.frame_index]
        self.rect = self.image.get_frect(center=self.monster_sprite.rect.center)

    def update(self, _):
        self.image = self.frames[self.monster_sprite.state][self.monster_sprite.adjusted_frame_index]

class MonsterNameSprite(pygame.sprite.Sprite):
    def __init__(self, name_position, monster_sprite, groups, font):
        super().__init__(groups)
        self.monster_sprite = monster_sprite
        self.z = BATTLE_LAYERS['name']

        text_surface = font.render(text=monster_sprite.monster.name, antialias=False, color=COLORS['black'])
        padding = 10

        self.image = pygame.Surface((text_surface.get_width() + 2 * padding, text_surface.get_height() + 2 * padding))
        self.image.fill(COLORS['white'])
        self.image.blit(text_surface, (padding, padding))  # Centers text
        self.rect = self.image.get_frect(midtop=name_position)

    def update(self, _):
        if not self.monster_sprite.groups():
            self.kill()


class MonsterLevelSprite(pygame.sprite.Sprite):
    def __init__(self, entity, level_position, monster_sprite, groups, font):
        super().__init__(groups)
        self.z = BATTLE_LAYERS['name']
        self.monster_sprite = monster_sprite
        self.font = font

        self.image = pygame.Surface((60, 26))
        self.rect = self.image.get_frect(topleft=level_position) if entity == 'player' else self.image.get_frect(
            topright=level_position)
        self.xp_rect = pygame.FRect(0, self.rect.height - 2, self.rect.width, 2)

    def update(self, _):
        self.image.fill(COLORS['white'])

        text_surface = self.font.render(text=f'Lvl: {self.monster_sprite.monster.level}', antialias=False,
                                        color=COLORS['black'])
        text_rect = text_surface.get_frect(center=(self.rect.width / 2, self.rect.height / 2))
        self.image.blit(text_surface, text_rect)

        draw_bar(surface=self.image,
                 rect=self.xp_rect,
                 value=self.monster_sprite.monster.xp,
                 max_value=self.monster_sprite.monster.level_up,
                 colour=COLORS['black'],
                 bg_colour=COLORS['white'],
                 radius=0)

        if not self.monster_sprite.groups():
            self.kill()


class MonsterStatsSprite(pygame.sprite.Sprite):
    def __init__(self, position, monster_sprite, size, groups, font):
        super().__init__(groups)
        self.monster_sprite = monster_sprite
        self.image = pygame.Surface(size)
        self.image.fill(COLORS['white'])
        self.rect = self.image.get_frect(midbottom=position)
        self.font = font
        self.z = BATTLE_LAYERS['overlay']

    def update(self, _):
        self.image.fill(COLORS['white'])

        # Stat bars
        for index, (value, max_value) in enumerate(self.monster_sprite.monster.get_info()):
            color = (COLORS['red'], COLORS['blue'], COLORS['gray'])[index]

            if index < 2:  # Health and energy
                text_surface = self.font.render(text=f'{int(value)}/{int(max_value)}',
                                                antialias=False,
                                                color=COLORS['black'])
                padding_x = 4
                padding_y = 24
                text_rect = text_surface.get_frect(topleft=(padding_x, 0)) if index == 0 else (
                    text_surface.get_frect(topleft=(padding_x, padding_y)))

                self.image.blit(text_surface, text_rect)

                bar_rect = pygame.FRect(text_rect.left, text_rect.bottom, self.image.width - padding_x * 2, 3)
                draw_bar(surface=self.image,
                         rect=bar_rect,
                         value=value,
                         max_value=max_value,
                         colour=color,
                         bg_colour=COLORS['black'],
                         radius=0)

            else: # Initiative
                initiative_rect = pygame.FRect(0, self.rect.height - 2, self.rect.width, 2)

                draw_bar(surface=self.image,
                     rect=initiative_rect,
                     value=value,
                     max_value=max_value,
                     colour=COLORS['black'],
                     bg_colour=COLORS['white'],
                     radius=0)

        if not self.monster_sprite.groups():
            self.kill()


class AttackSprite(AnimatedSprite):
    def __init__(self, position, frames, groups):
        super().__init__(position, frames, groups, BATTLE_LAYERS['overlay'])
        self.rect.center = position

    def animate(self, dt):
        self.frame_index += ANIMATION_SPEED * dt
        if self.frame_index < len(self.frames):
            self.image = self.frames[int(self.frame_index)]
        else:
            self.kill()

    def update(self, dt):
        self.animate(dt)


class TimedSprite(Sprite):
    def __init__(self, center_position, surface, groups, duration, z=WORLD_LAYERS['main']):
        super().__init__(center_position, surface, groups, z=BATTLE_LAYERS['overlay'])
        self.rect.center = center_position
        self.death_timer = Timer(duration=duration, autostart=True, function=self.kill)

    def update(self, _):
        self.death_timer.update()

