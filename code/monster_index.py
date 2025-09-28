import pygame

from settings import *
from support import *
from game_data import MONSTER_DATA, ATTACK_DATA

class MonsterIndex:
    def __init__(self, monsters, fonts, monster_frames):
        self.display_surface = pygame.display.get_surface()
        self.fonts = fonts
        self.monsters = monsters

        # Animation traits
        self.frame_index = 0
        self.animation_speed = ANIMATION_SPEED

        # Tint surface
        self.tint_surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.tint_surface.set_alpha(200)

        # Dimensions
        self.main_rect = pygame.FRect(0, 0, WINDOW_WIDTH * 0.6, WINDOW_HEIGHT * 0.8).move_to(center=(WINDOW_WIDTH / 2,
                                                                                                     WINDOW_HEIGHT / 2))
        # List
        self.visible_items = 6
        self.list_width = self.main_rect.width * 0.3
        self.item_height = self.main_rect.height / self.visible_items
        self.index = 0
        self.selected_index = None

        # Frames
        self.monster_icons = monster_frames['icons']
        self.monster_frames = monster_frames['monsters']
        self.ui_frames = monster_frames['ui']

        # Max values
        self.max_stats = {}
        for data in MONSTER_DATA.values():
            for stat, value in data['stats'].items():
                if stat != 'element':
                    if stat not in self.max_stats:
                        self.max_stats[stat] = value
                    else:
                        self.max_stats[stat] = value if value > self.max_stats[stat] else self.max_stats[stat]

        self.max_stats['health'] = self.max_stats.pop('max_health')
        self.max_stats['energy'] = self.max_stats.pop('max_energy')

    def input(self):
        # Controls for scrolling through Monsters
        keys = pygame.key.get_just_pressed()
        if keys[pygame.K_UP]:
            self.index -= 1
        if keys[pygame.K_DOWN]:
            self.index += 1

        # Controls for selecting Monsters and switching positions
        if keys[pygame.K_SPACE]:
            if self.selected_index is not None:
                selected_monster = self.monsters[self.selected_index]
                current_monster = self.monsters[self.index]
                self.monsters[self.index] = selected_monster
                self.monsters[self.selected_index] = current_monster
                self.selected_index = None
            else:
                self.selected_index = self.index

        self.index = self.index % len(self.monsters) # Making sure value does not exceed the length of self.monsters

    def display_list(self):
        bg_rect = pygame.FRect(self.main_rect.topleft, (self.list_width, self.main_rect.height))
        pygame.draw.rect(surface=self.display_surface, color=COLORS['gray'], rect=bg_rect, border_top_left_radius=12,
                         border_bottom_left_radius=12)

        # Offset for scrolling down past visible items
        select_offset = 0 if self.index < self.visible_items else -(self.index - self.visible_items + 1) * self.item_height
        for index, monster in self.monsters.items():

            # Lines
            for i in range(1, min(self.visible_items, len(self.monsters))):
                y = self.main_rect.top + self.item_height * i
                left_point = self.main_rect.left
                right_point = self.main_rect.left + self.list_width
                pygame.draw.line(surface=self.display_surface, color=COLORS['light-gray'],
                                 start_pos=(left_point, y),
                                 end_pos=(right_point, y))

            # Colors
            bg_color = COLORS['gray'] if index != self.index else COLORS['light']
            text_color = COLORS['white'] if self.selected_index != index else COLORS['gold']

            top = self.main_rect.top + index * self.item_height + select_offset
            item_rect = pygame.FRect(self.main_rect.left, top, self.list_width, self.item_height)

            text_surface = self.fonts['regular'].render(monster.name, False, text_color)
            text_rect = text_surface.get_frect(midleft=(item_rect.midleft + vector(90, 0)))

            icon_surface = self.monster_icons[monster.name]
            icon_rect = icon_surface.get_frect(center=(item_rect.midleft + vector(45, 0)))

            if item_rect.colliderect(self.main_rect):
                # Check corners
                if item_rect.collidepoint(self.main_rect.topleft):
                    pygame.draw.rect(self.display_surface, bg_color, item_rect,
                                     0, 0, 12) #Adding corners
                elif item_rect.collidepoint(self.main_rect.bottomleft + vector(1, -1)): #Sometimes bottomleft isn't detected by collidepoint() and offset fixes it ^v^
                    pygame.draw.rect(self.display_surface, bg_color, item_rect,
                                     0, 0, 0, 0, 12, 0)
                else:
                    pygame.draw.rect(self.display_surface, bg_color, item_rect)
                self.display_surface.blit(text_surface, text_rect)
                self.display_surface.blit(icon_surface, icon_rect)

                # Menu and energy health bar display

                menu_energy_bar_rect = pygame.FRect(269, (icon_rect.bottom + item_rect.bottom) / 2, 64, 4)
                draw_bar(surface=self.display_surface,
                         rect=menu_energy_bar_rect,
                         value=monster.health,
                         max_value=monster.get_stat('max_health'),
                         colour=COLORS['blue'],
                         bg_colour=COLORS['black'])

                menu_health_bar_rect = pygame.FRect(269, (icon_rect.bottom + item_rect.bottom) / 2 - 5, 64, 4)
                draw_bar(surface=self.display_surface,
                         rect=menu_health_bar_rect,
                         value=monster.health,
                         max_value=monster.get_stat('max_health'),
                         colour=COLORS['red'],
                         bg_colour=COLORS['black'])

        # Shadow
        shadow_surface = pygame.Surface((4, self.main_rect.height))
        shadow_surface.set_alpha(100)
        self.display_surface.blit(shadow_surface, (self.main_rect.left + self.list_width - 4, self.main_rect.top))

    def display_main(self, dt):
        # Data
        monster = self.monsters[self.index]

        # Main background
        rect = pygame.FRect(self.main_rect.left + self.list_width, self.main_rect.top,
                            self.main_rect.width - self.list_width, self.main_rect.height)
        pygame.draw.rect(surface=self.display_surface, color=COLORS['dark'], rect=rect, border_top_right_radius=12,
                         border_bottom_right_radius=12)

        # Monster display
        top_rect = pygame.FRect(rect.topleft, (rect.width, rect.height * 0.4))
        pygame.draw.rect(surface=self.display_surface, color=COLORS[monster.element], rect=top_rect,
                         border_top_right_radius=12)

        # Monster animation
        self.frame_index += self.animation_speed * dt
        monster_surface = self.monster_frames[monster.name]['idle'][int(self.frame_index) %
                                                                    len(self.monster_frames[monster.name]['idle'])]
        monster_rect = monster_surface.get_frect(center=top_rect.center)
        self.display_surface.blit(source=monster_surface, dest=monster_rect)

        # Name
        name_surface = self.fonts['bold'].render(text=monster.name, antialias=False, color=COLORS['white'])
        name_rect = name_surface.get_frect(topleft=(top_rect.topleft + vector(10, 10)))
        self.display_surface.blit(source=name_surface, dest=name_rect)

        # Level
        level_surface = self.fonts['regular'].render(text=f'Lvl: {monster.level}', antialias=False, color=COLORS['white'])
        level_rect = level_surface.get_frect(bottomleft=(top_rect.bottomleft + vector(10, -10)))
        self.display_surface.blit(source=level_surface, dest=level_rect)

        # XP Bar
        draw_bar(surface=self.display_surface,
                 rect=pygame.FRect(level_rect.bottomleft, (100, 4)),
                 value=monster.xp,
                 max_value=monster.level_up,
                 colour=COLORS['white'],
                 bg_colour=COLORS['dark'])

        # Element
        element_surface = self.fonts['regular'].render(text=monster.element, antialias=False, color=COLORS['white'])
        element_rect = element_surface.get_frect(bottomright=(top_rect.bottomright + vector(-10, -10)))
        self.display_surface.blit(source=element_surface, dest=element_rect)

        # Health + Energy
        bar_data = {
            'width': rect.width * 0.45,
            'height': 30,
            'top': top_rect.bottom + rect.width * 0.03,
            'left_side': rect.left + rect.width / 4,
            'right_side': rect.left + rect.width * 3/4
        }

        health_bar_rect = (pygame.FRect((0, 0), (bar_data['width'], bar_data['height']))
                           .move_to(midtop=(bar_data['left_side'], bar_data['top'])))
        draw_bar(surface=self.display_surface,
                 rect=health_bar_rect,
                 value=monster.health,
                 max_value=monster.get_stat('max_health'),
                 colour=COLORS['red'],
                 bg_colour=COLORS['black'])
        hp_text = self.fonts['regular'].render(text=f'HP: {int(monster.health)}/{int(monster.get_stat('max_health'))}',
                                               antialias=False, color=COLORS['white'])
        hp_rect = hp_text.get_frect(midleft=health_bar_rect.midleft + vector(10, 0))
        self.display_surface.blit(source=hp_text, dest=hp_rect)
# ----------------------------------------------------------------------------------------------------------------------
        energy_bar_rect = (pygame.FRect((0, 0), (bar_data['width'], bar_data['height']))
                           .move_to(midtop=(bar_data['right_side'], bar_data['top'])))
        draw_bar(surface=self.display_surface,
                 rect=energy_bar_rect,
                 value=monster.energy,
                 max_value=monster.get_stat('max_energy'),
                 colour=COLORS['blue'],
                 bg_colour=COLORS['black'])
        energy_text = self.fonts['regular'].render(text=f'Energy: {int(monster.energy)}/{int(monster.get_stat('max_energy'))}',
                                               antialias=False, color=COLORS['white'])
        energy_rect = energy_text.get_frect(midleft=energy_bar_rect.midleft + vector(10, 0))
        self.display_surface.blit(source=energy_text, dest=energy_rect)

        # Info
        sides = {'left': health_bar_rect.left, 'right': energy_bar_rect.left}
        info_height = rect.bottom - health_bar_rect.bottom

        # Stats
        stats_rect = pygame.FRect(sides['left'], health_bar_rect.bottom, health_bar_rect.width,
                                  info_height).inflate(0, -60).move(0, 10) # Deflate for extra padding
        stats_text_surface = self.fonts['regular'].render('Stats', False, COLORS['white'])
        stats_text_rect = stats_text_surface.get_frect(bottomleft=stats_rect.topleft)
        self.display_surface.blit(source=stats_text_surface, dest=stats_text_rect)

        monster_stats = monster.get_stats()
        stat_height = stats_rect.height / len(monster_stats)

        for index, (stat, value) in enumerate(monster_stats.items()):
            top = stats_rect.top + index * stat_height
            single_stat_rect = pygame.FRect(stats_rect.left, top, stats_rect.width, stat_height)

            # Icon
            icon_surface = self.ui_frames[stat]
            icon_rect = icon_surface.get_frect(midleft=single_stat_rect.midleft + vector(5, 0))
            self.display_surface.blit(icon_surface, icon_rect)

            # Text
            text_surface = self.fonts['regular'].render(stat, False, COLORS['white'])
            text_rect = text_surface.get_frect(topleft=icon_rect.topleft + vector(30, -6))
            self.display_surface.blit(text_surface, text_rect)

            # Bar
            bar_rect = pygame.FRect((text_rect.left, text_rect.bottom + 2),
                                    (single_stat_rect.width - (text_rect.left - single_stat_rect.left), 4))
            draw_bar(surface=self.display_surface,
                 rect=bar_rect,
                 value=value,
                 max_value=self.max_stats[stat] * monster.level,
                 colour=COLORS['white'],
                 bg_colour=COLORS['black'])

        # Abilities
        ability_rect = stats_rect.copy().move_to(left=sides['right'])
        ability_text_surface = self.fonts['regular'].render('Ability', False, COLORS['white'])
        ability_text_rect = ability_text_surface.get_frect(bottomleft=ability_rect.topleft)
        self.display_surface.blit(source=ability_text_surface, dest=ability_text_rect)

        for index, ability in enumerate(monster.get_abilites()):
            element = ATTACK_DATA[ability]['element']

            text_surface = self.fonts['regular'].render(ability, False, COLORS['black'])
            x_position = ability_rect.left + index % 2 * ability_rect.width / 2 # Modulo returns 0 or 1 depending on index
            y_position = 20 + ability_rect.top + int(index / 2) * (text_surface.get_height() + 20)
            rect = text_surface.get_frect(topleft=(x_position, y_position))
            pygame.draw.rect(surface=self.display_surface, color=COLORS[element], rect=rect.inflate(10, 10),
                             width=0, border_radius=4)
            self.display_surface.blit(text_surface, rect)

    def update(self, dt):
        # Input
        self.input()

        # Tint the main game
        self.display_surface.blit(self.tint_surface, (0,0))

        # Display the list
        self.display_list()

        # Display the main section
        self.display_main(dt)
