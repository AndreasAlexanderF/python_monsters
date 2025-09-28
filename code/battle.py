import pygame.sprite

from settings import *
from sprites import (MonsterSprite, MonsterNameSprite,
                     MonsterLevelSprite, MonsterStatsSprite, MonsterOutlineSprite, AttackSprite, TimedSprite)
from groups import BattleSprites
from game_data import ATTACK_DATA
from support import draw_bar
from timer import Timer
import random


class Battle:
    # Main
    def __init__(self, player_monsters, opponent_monsters, monster_frames, background_surface, fonts, end_battle, character, sounds):
        # General data
        self.display_surface = pygame.display.get_surface()
        self.background_surface = background_surface
        self.monster_frames = monster_frames
        self.fonts = fonts
        self.monster_data = {'player': player_monsters, 'opponent': opponent_monsters}
        self.battle_over = False
        self.end_battle = end_battle
        self.character = character
        self.sounds = sounds

        # Timers
        self.timers = {
            'opponent delay': Timer(duration=600, function=self.opponent_attack)
        }

        # Groups
        self.battle_sprites = BattleSprites()
        self.player_sprites = pygame.sprite.Group()
        self.opponent_sprites = pygame.sprite.Group()

        # Control
        self.current_monster = None
        self.available_monsters = None
        self.selection_mode = None  # Attack, switching monster etc
        self.selection_side = 'player'
        self.selected_attack = None
        self.indexes = {
            'general': 0,
            'monster': 0,
            'attack': 0,
            'switch': 0,
            'target': 0
        }

        # Setup
        self.setup()

    def setup(self):
        for entity, monster in self.monster_data.items():
            for index, monster in {key: value for key, value in monster.items() if key <= 2}.items():
                self.create_monster(monster=monster, index=index, position_index=index, entity=entity)

            # Remove opponent monster data
            for i in range(len(self.opponent_sprites)):
                del self.monster_data['opponent'][i]

    def create_monster(self, monster, index, position_index, entity):
        # index for identifying monster index in self.dummy_monsters
        # position_index for position to draw the monster in battle using BATTLE_POSITIONS
        monster.paused = False
        frames = self.monster_frames['monsters'][monster.name]
        outline_frames = self.monster_frames['outlines'][monster.name]
        if entity == 'player':
            position = list(BATTLE_POSITIONS['left'].values())[
                position_index]  # Getting values from BATTLE_POSITIONS and getting the position_indexed value
            groups = (self.battle_sprites, self.player_sprites)
            frames = {state: [pygame.transform.flip(frame, True, False) for frame in frames] for state, frames in
                      frames.items()}  # Duplicates frames variable and goes through all the frames to flip them
            outline_frames = {state: [pygame.transform.flip(frame, True, False) for frame in frames] for state, frames
                              in outline_frames.items()}
        else:
            position = list(BATTLE_POSITIONS['right'].values())[position_index]
            groups = (self.battle_sprites, self.opponent_sprites)

        monster_sprite = MonsterSprite(position=position,
                                       frames=frames,
                                       groups=groups,
                                       monster=monster,
                                       index=index,
                                       position_index=position_index,
                                       entity=entity,
                                       apply_attack=self.apply_attack,
                                       create_monster=self.create_monster)

        MonsterOutlineSprite(monster_sprite=monster_sprite,
                             groups=self.battle_sprites,
                             frames=outline_frames)

        # UI
        name_position = monster_sprite.rect.midleft + vector(16, -70) if entity == 'player' \
            else monster_sprite.rect.midright + vector(-16, -70)

        name_sprite = MonsterNameSprite(name_position, monster_sprite=monster_sprite, groups=self.battle_sprites,
                                        font=self.fonts['regular'])

        anchor = name_sprite.rect.bottomleft if entity == 'player' else name_sprite.rect.bottomright  # Anchor for the placement of the Level sprite
        MonsterLevelSprite(entity=entity,
                           level_position=anchor,
                           monster_sprite=monster_sprite,
                           groups=self.battle_sprites,
                           font=self.fonts['small'])

        MonsterStatsSprite(position=monster_sprite.rect.midbottom + vector(0, 20),
                           monster_sprite=monster_sprite,
                           size=(150, 50),
                           groups=self.battle_sprites,
                           font=self.fonts['small'])

    def input(self):
        if self.selection_mode and self.current_monster:
            keys = pygame.key.get_just_pressed()

            match self.selection_mode:
                case 'general':
                    limiter = len(BATTLE_CHOICES['full'])
                case 'attack':
                    limiter = len(self.current_monster.monster.get_abilites(all=False))
                case 'switch':
                    limiter = len(self.available_monsters)
                case 'target':
                    limiter = len(self.opponent_sprites) if self.selection_side == 'opponent' \
                        else len(self.player_sprites)

            if keys[pygame.K_DOWN]:
                self.indexes[self.selection_mode] = (self.indexes[self.selection_mode] + 1) % limiter

            if keys[pygame.K_UP]:
                self.indexes[self.selection_mode] = (self.indexes[self.selection_mode] - 1) % limiter

            if keys[pygame.K_SPACE]:
                if self.selection_mode == 'switch':
                    index, new_monster = list(self.available_monsters.items())[self.indexes['switch']]
                    self.current_monster.kill()
                    self.create_monster(new_monster, index, self.current_monster.position_index, 'player')
                    self.selection_mode = None
                    self.update_all_monsters('resume')

                if self.selection_mode == 'target':
                    sprite_group = self.opponent_sprites if self.selection_side == 'opponent' else self.player_sprites
                    sprites = {sprite.position_index: sprite for sprite in sprite_group}
                    monster_sprite = sprites[list(sprites.keys())[
                        self.indexes['target']]]  # Picks correct monster index even when a monster is defeated

                    if self.selected_attack:
                        self.current_monster.activate_attack(target_sprite=monster_sprite, attack=self.selected_attack)
                        self.selected_attack, self.current_monster, self.selection_mode = None, None, None
                    else:
                        catch_rate = 0.1
                        if monster_sprite.monster.health < monster_sprite.monster.get_stat('max_health') * catch_rate:
                            self.monster_data['player'][len(self.monster_data['player'])] = monster_sprite.monster
                            monster_sprite.delayed_kill(None)
                            self.update_all_monsters('resume')
                        else:
                            TimedSprite(center_position=monster_sprite.rect.center,
                                        surface=self.monster_frames['ui']['cross'],
                                        groups=self.battle_sprites,
                                        duration=1000)

                if self.selection_mode == 'attack':
                    self.selection_mode = 'target'
                    self.selected_attack = self.current_monster.monster.get_abilites(all=False)[self.indexes['attack']]
                    self.selection_side = ATTACK_DATA[self.selected_attack]['target']

                if self.selection_mode == 'general':
                    if self.indexes['general'] == 0:
                        self.selection_mode = 'attack'

                    if self.indexes['general'] == 1:
                        self.current_monster.monster.defending = True
                        self.update_all_monsters('resume')
                        self.current_monster, self.selection_mode = None, None
                        self.indexes['general'] = 0

                    if self.indexes['general'] == 2:
                        self.selection_mode = 'switch'

                    if self.indexes['general'] == 3:
                        self.selection_mode = 'target'
                        self.selection_side = 'opponent'

                self.indexes = {k: 0 for k in self.indexes} # Resetting index to 0 to prevent IndexError

            if keys[pygame.K_ESCAPE]:
                if self.selection_mode in ('attack', 'switch', 'target'):
                    self.selection_mode = 'general'


    def update_timers(self):
        for timer in self.timers.values():
            timer.update()

    # Battle System
    def check_active(self):
        for monster_sprite in self.player_sprites.sprites() + self.opponent_sprites.sprites():  # .sprites() has to be added to add two sprite groups together
            if monster_sprite.monster.initiative >= 100:
                monster_sprite.monster.defending = False # Not in defending state
                self.update_all_monsters('pause')
                monster_sprite.monster.initiative = 0
                monster_sprite.set_highlight(True)
                self.current_monster = monster_sprite
                if self.player_sprites in monster_sprite.groups():  # Checking if player_sprites are in the monster_sprite groups
                    self.selection_mode = 'general'
                else:
                    self.timers['opponent delay'].activate()

    def update_all_monsters(self, option):
        for monster_sprite in self.player_sprites.sprites() + self.opponent_sprites.sprites():
            monster_sprite.monster.paused = True if option == 'pause' else False

    def apply_attack(self, target_sprite, attack, amount):
        # Play an animation
        AttackSprite(position=target_sprite.rect.center, frames=self.monster_frames['attacks'][ATTACK_DATA[attack]['animation']], groups=self.battle_sprites)
        self.sounds[ATTACK_DATA[attack]['animation']].play().set_volume(0.5)

        # Get correct attack damage amount (defense, element)
        attack_element = ATTACK_DATA[attack]['element']
        target_element = target_sprite.monster.element

        # Double attack
        if attack_element == 'fire' and target_element == 'plant' or \
            attack_element == 'water' and target_element == 'fire' or \
            attack_element == 'plant' and target_element == 'water':
            amount *= 2

        # Half attack
        if attack_element == 'plant' and target_element == 'fire' or \
            attack_element == 'fire' and target_element == 'water' or \
            attack_element == 'water' and target_element == 'plant':
            amount *= 0.5

        target_defense = 1 - target_sprite.monster.get_stat('defense') / 2000 # Turning number to fraction
        if target_sprite.monster.defending:
            target_defense -= 0.2
        target_defense = max(0, min(1, target_defense))

        # Update the monster health
        target_sprite.monster.health -= amount * target_defense
        self.check_death()

        # Resume game
        self.update_all_monsters('resume')

    def check_death(self):
        for monster_sprite in self.opponent_sprites.sprites() + self.player_sprites.sprites():
            if monster_sprite.monster.health <= 0:
                if self.player_sprites in monster_sprite.groups(): # Player's monsters
                    active_monsters = [(monster_sprite.index, monster_sprite.monster) for monster_sprite in self.player_sprites.sprites()]

                    available_monsters = [(index, monster) for index, monster in self.monster_data['player'].items()
                                          if monster.health > 0 and (index, monster) not in active_monsters]
                    if available_monsters:
                        new_monster_data = [(monster, index, monster_sprite.position_index, 'player') for index, monster in available_monsters][0]
                    else:
                        new_monster_data = None

                else:
                    # New monster
                    new_monster_data = (list(self.monster_data['opponent'].values())[0], # list(self.monster_data['opponent'].values())[0] picks first monster in monster_data after first 3 monsters
                                        monster_sprite.index,
                                        monster_sprite.position_index,
                                        'opponent') if self.monster_data['opponent'] else None
                    if self.monster_data['opponent']:
                        del self.monster_data['opponent'][min(self.monster_data['opponent'])]

                    # XP
                    xp_amount = monster_sprite.monster.level * 100 / len(self.player_sprites)
                    for player_sprite in self.player_sprites:
                        player_sprite.monster.update_xp(xp_amount)

                monster_sprite.delayed_kill(new_monster_data)

    def opponent_attack(self):
        ability = random.choice(self.current_monster.monster.get_abilites())
        side = ATTACK_DATA[ability]['target']
        random_target = random.choice(self.opponent_sprites.sprites()) if ATTACK_DATA[ability]['target'] == 'player' \
            else random.choice(self.player_sprites.sprites())

        self.current_monster.activate_attack(random_target, ability)

    def check_end_battle(self):
        # Opponents have been defeated
        if len(self.opponent_sprites) == 0 and not self.battle_over:
            self.battle_over = True
            self.end_battle(self.character)
            for monster in self.monster_data['player'].values():
                monster.initiative = 0

        # Player has been defeated
        if len(self.player_sprites) == 0:
            pygame.quit()
            exit()

    # UI
    def draw_ui(self):
        if self.current_monster:
            if self.selection_mode == 'general':
                self.draw_general()
            if self.selection_mode == 'attack':
                self.draw_attacks()
            if self.selection_mode == 'switch':
                self.draw_switch()

    def draw_general(self):
        for index, (option, data_dict) in enumerate(BATTLE_CHOICES['full'].items()):
            if index == self.indexes['general']:
                surface = self.monster_frames['ui'][f"{data_dict['icon']}_highlight"]
            else:
                surface = pygame.transform.grayscale(self.monster_frames['ui'][data_dict['icon']])
            rect = surface.get_frect(center=self.current_monster.rect.midright + data_dict['offset'])
            self.display_surface.blit(surface, rect)

    def draw_attacks(self):
        # Data
        abilities = self.current_monster.monster.get_abilites(all=False)
        width, height = 150, 200
        visible_attacks = 4
        item_height = height / visible_attacks
        vector_offset = 0 if self.indexes['attack'] < visible_attacks else -(
                    self.indexes['attack'] - visible_attacks + 1) * item_height

        # Background
        bg_rect = pygame.FRect((0, 0), (width, height)).move_to(
            midleft=self.current_monster.rect.midright + vector(20, 0))
        pygame.draw.rect(surface=self.display_surface, color=COLORS['white'], rect=bg_rect, border_radius=5)

        for index, ability in enumerate(abilities):
            selected = index == self.indexes['attack']

            # Text
            if selected:
                element = ATTACK_DATA[ability]['element']
                text_color = COLORS[element] if element != 'normal' else COLORS['black']
            else:
                text_color = COLORS['light']

            text_surface = self.fonts['regular'].render(ability, False, text_color)

            # Rect
            text_rect = text_surface.get_frect(
                center=bg_rect.midtop + vector(0, item_height / 2 + index * item_height + vector_offset))
            text_bg_rect = pygame.FRect((0, 0), (width, item_height)).move_to(center=text_rect.center)

            # Draw
            if bg_rect.collidepoint(text_rect.center):  # Keeps only 4 visible attacks at a time
                if selected:
                    if text_bg_rect.collidepoint(bg_rect.topleft):
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect,
                                         border_top_left_radius=5, border_top_right_radius=5)
                    elif text_bg_rect.collidepoint(bg_rect.midbottom + vector(0, -1)):
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect,
                                         border_bottom_left_radius=5, border_bottom_right_radius=5)
                    else:
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect)

                self.display_surface.blit(text_surface, text_rect)

    def draw_switch(self):
        active_monsters = [(monster_sprite.index, monster_sprite.monster) for monster_sprite in self.player_sprites]
        self.available_monsters = {index: monster for index, monster in self.monster_data['player'].items() if (index, monster) not in active_monsters and monster.health > 0}
        width, height = 300, 320
        visible_attacks = 4
        item_height = height / visible_attacks
        vector_offset = 0 if self.indexes['switch'] < visible_attacks else -(
                self.indexes['switch'] - visible_attacks + 1) * item_height

        bg_rect = pygame.FRect((0, 0), (width, height)).move_to(
            midleft=self.current_monster.rect.midright + vector(20, 0))
        pygame.draw.rect(surface=self.display_surface, color=COLORS['white'], rect=bg_rect, border_radius=5)

        for index, monster in enumerate(self.available_monsters.values()):
            selected = index == self.indexes['switch']

            text_color = COLORS['red'] if selected else COLORS['black']
            text_surface = self.fonts['regular'].render(f'{monster.name} ({monster.level})', False, text_color)

            text_rect = text_surface.get_frect(
                midleft=bg_rect.midtop + vector(-50, item_height / 2 + index * item_height + vector_offset))
            text_bg_rect = pygame.FRect((0, 0), (width, item_height)).move_to(
                center=(bg_rect.centerx, text_rect.centery))

            icon_surface = self.monster_frames['icons'][monster.name]
            icon_rect = icon_surface.get_frect(midright=text_rect.midleft - vector(20, 0))

            # Draw
            if bg_rect.collidepoint(text_rect.center):  # Keeps only 4 visible monsters at a time
                if selected:
                    if text_bg_rect.collidepoint(bg_rect.topleft):
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect,
                                         border_top_left_radius=5, border_top_right_radius=5)
                    elif text_bg_rect.collidepoint(bg_rect.midbottom + vector(0, -1)):
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect,
                                         border_bottom_left_radius=5, border_bottom_right_radius=5)
                    else:
                        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark white'], rect=text_bg_rect)

                self.display_surface.blit(icon_surface, icon_rect)
                self.display_surface.blit(text_surface, text_rect)

                for i, (value, max_value) in enumerate(monster.get_info()):
                    if i < 2:
                        color = (COLORS['red'], COLORS['blue'])[i]
                        health_bar_rect = pygame.FRect(text_rect.left, text_rect.bottom + (i * 6), 100 - (i * 25), 4)
                        draw_bar(surface=self.display_surface, rect=health_bar_rect,
                                 value=value, max_value=max_value,
                                 colour=color, bg_colour=COLORS['black'], radius=1)

    def update(self, dt):
        # Updates
        self.check_end_battle()
        self.input()
        self.update_timers()
        self.battle_sprites.update(dt)
        self.check_active()

        # Drawing
        self.display_surface.blit(self.background_surface, (0, 0))
        self.battle_sprites.draw(current_monster_sprite=self.current_monster,
                                 side=self.selection_side,
                                 mode=self.selection_mode,
                                 target_index=self.indexes['target'],
                                 player_sprites=self.player_sprites,
                                 opponent_sprites=self.opponent_sprites)
        self.draw_ui()
