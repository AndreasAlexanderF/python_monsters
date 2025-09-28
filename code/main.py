from settings import *
from game_data import *

from sprites import Sprite, AnimatedSprite, MonsterPatchSprite, BorderSprite, CollidableSprite, TransitionSprite
from entities import Player, Character
from groups import AllSprites
from dialogue import DialogueTree
from monster_index import MonsterIndex
from battle import Battle
from timer import Timer
from evolution import Evolution

from support import *
from monster import Monster

import random

class Game:
    # General setup
    def __init__(self):
        pygame.init()
        self.display_surface = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption('Monster Hunter')
        self.running = True
        self.clock = pygame.time.Clock()
        self.encounter_timer = Timer(duration=2000, function=self.monster_encounter)

        # Player Monsters
        self.player_monsters = {
            0: Monster(name='Larvea', level=3),
            1: Monster(name='Friolera', level=40),
            2: Monster(name='Draem', level=30),
            3: Monster(name='Charmadillo', level=43),
            4: Monster(name='Cleaf', level=34),
            5: Monster(name='Pluma', level=43),
            6: Monster(name='Finsta', level=35),
            7: Monster(name='Plumette', level=43),
        }

        # Groups
        self.all_sprites = AllSprites()
        self.collision_sprites = pygame.sprite.Group()
        self.character_sprites = pygame.sprite.Group()
        self.transition_sprites = pygame.sprite.Group()
        self.grass_monster_sprites = pygame.sprite.Group()

        # Transition / tint system
        self.transition_target = None
        self.tint_surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.tint_mode = 'untint'
        self.tint_progress = 0
        self.tint_direction = -1
        self.tint_speed = 600

        # Assets
        self.import_assets()
        self.setup(self.tmx_maps['world'], 'house')
        self.audio['overworld'].play(-1).set_volume(0.6)

        # Overlays
        self.dialogue_tree = None
        self.monster_index = MonsterIndex(monsters=self.player_monsters, fonts=self.fonts,
                                          monster_frames=self.monster_frames)
        self.index_open = False
        self.battle = None
        self.evolution = None

    def import_assets(self):
        self.tmx_maps = tmx_importer('data', 'maps')

        self.overworld_frames = {
            'water': import_folder('graphics', 'tilesets', 'water'),
            'coast': coast_importer(24, 12, 'graphics', 'tilesets', 'coast'),
            'characters': all_character_import('graphics', 'characters')
        }

        self.monster_frames = {
            'icons': import_folder_dict('graphics', 'icons'),
            'monsters': monster_importer(4, 2, 'graphics', 'monsters'),
            'ui': import_folder_dict('graphics', 'ui'),
            'attacks': attack_importer('graphics', 'attacks')
        }

        self.monster_frames['outlines'] = outline_creator(self.monster_frames['monsters'], 4)

        self.fonts = {
            'dialogue': pygame.font.Font(join('..', 'graphics', 'fonts', 'PixeloidSans.ttf'), 30),
            'regular': pygame.font.Font(join('..', 'graphics', 'fonts', 'PixeloidSans.ttf'), 18),
            'small': pygame.font.Font(join('..', 'graphics', 'fonts', 'PixeloidSans.ttf'), 14),
            'bold': pygame.font.Font(join('..', 'graphics', 'fonts', 'dogicapixelbold.otf'), 20)
        }

        self.background_frames = import_folder_dict('graphics', 'backgrounds')

        self.star_animation_frames = import_folder('graphics', 'other', 'star animation')

        self.audio = audio_importer('audio')

    def setup(self, tmx_map, player_start_position):
        # Clear the map
        for group in (self.all_sprites, self.collision_sprites, self.transition_sprites, self.character_sprites):
            group.empty()

        # Terrain
        for layer in ['Terrain', 'Terrain Top']:  # Simplify importing Terrain and Terrain Top
            for x, y, surface in tmx_map.get_layer_by_name(layer).tiles():
                Sprite(position=(x * TILE_SIZE, y * TILE_SIZE),
                       surface=surface,
                       groups=self.all_sprites,
                       z=WORLD_LAYERS['bg'])

        # Water
        for obj in tmx_map.get_layer_by_name('Water'):
            for x in range(int(obj.x), int(obj.x + obj.width), TILE_SIZE):  # Splicing into columns and rows
                for y in range(int(obj.y), int(obj.y + obj.height), TILE_SIZE):  # Moves in increments of 64 pixels
                    AnimatedSprite(position=(x, y),
                                   frames=self.overworld_frames['water'],
                                   groups=self.all_sprites,
                                   z=WORLD_LAYERS['water'])

        # Coast
        for obj in tmx_map.get_layer_by_name('Coast'):
            terrain = obj.properties['terrain']
            side = obj.properties['side']
            AnimatedSprite(position=(obj.x, obj.y),
                           frames=self.overworld_frames['coast'][terrain][side],
                           groups=self.all_sprites,
                           z=WORLD_LAYERS['bg'])

        # Monster grass fields
        for obj in tmx_map.get_layer_by_name('Monsters'):
            MonsterPatchSprite(position=(obj.x, obj.y),
                               surface=obj.image,
                               groups=(self.all_sprites, self.grass_monster_sprites),
                               biome=obj.properties['biome'],
                               monsters=obj.properties['monsters'],
                               level=obj.properties['level'])

        # Objects
        for obj in tmx_map.get_layer_by_name('Objects'):
            if obj.name == 'top':
                Sprite(position=(obj.x, obj.y),
                       surface=obj.image,
                       groups=self.all_sprites,
                       z=WORLD_LAYERS['top'])
            else:
                CollidableSprite(position=(obj.x, obj.y),
                                 surface=obj.image,
                                 groups=(self.all_sprites, self.collision_sprites))

        # Transition objects
        for obj in tmx_map.get_layer_by_name('Transition'):
            TransitionSprite(position=(obj.x, obj.y),
                             size=(obj.width, obj.height),
                             target=(obj.properties['target'], obj.properties['pos']),  # Tuple for target
                             groups=self.transition_sprites)

        # Collision objects
        for obj in tmx_map.get_layer_by_name('Collisions'):
            BorderSprite(position=(obj.x, obj.y), surface=pygame.Surface((obj.width, obj.height)),
                         groups=self.collision_sprites)

        # Entities
        for obj in tmx_map.get_layer_by_name('Entities'):
            if obj.name == 'Player' and obj.properties['pos'] == player_start_position:
                self.player = Player(position=(obj.x, obj.y),
                                     frames=self.overworld_frames['characters']['player'],
                                     groups=self.all_sprites,
                                     direction=obj.properties['direction'],
                                     collision_sprites=self.collision_sprites)

            elif obj.name == 'Character':
                character_sprite = obj.properties['graphic']
                character_direction = obj.properties['direction']

                Character(position=(obj.x, obj.y),
                          frames=self.overworld_frames['characters'][character_sprite],
                          groups=(self.all_sprites, self.collision_sprites, self.character_sprites),
                          direction=character_direction,
                          character_data=TRAINER_DATA[obj.properties['character_id']],
                          player=self.player,
                          create_dialogue=self.create_dialogue,
                          collision_sprites=self.collision_sprites,
                          radius=obj.properties['radius'],
                          nurse=obj.properties['character_id'] == 'Nurse',  # Boolean
                          notice_sound=self.audio['notice']
                          )

    def input(self):
        if not self.dialogue_tree and not self.battle:  # If player is not in a dialogue tree and initiating battle
            keys = pygame.key.get_just_pressed()
            if keys[pygame.K_SPACE]:
                for character in self.character_sprites:
                    if check_connection(radius=100, entity=self.player, target=character):
                        # Block player input
                        self.player.block()

                        # Entities face each other
                        character.change_facing_direction(self.player.rect.center)

                        self.create_dialogue(character)
                        character.can_rotate = False

            if keys[pygame.K_TAB]:
                self.index_open = not self.index_open  # Boolean value
                self.player.blocked = not self.player.blocked

    # Dialogue system
    def create_dialogue(self, character):
        if not self.dialogue_tree:
            self.dialogue_tree = DialogueTree(character, self.player, self.all_sprites, self.fonts['dialogue'],
                                              self.end_dialogue)

    def end_dialogue(self, character):
        self.dialogue_tree = None
        if character.nurse:  # If player is conversing with a nurse
            for monster in self.player_monsters.values():
                monster.health = monster.get_stat('max_health')
                monster.energy = monster.get_stat('max_energy')
                self.player.unblock()

        elif not character.character_data['defeated']:  # Talking to trainer that hasn't been defeated
            self.audio['overworld'].stop()
            self.audio['battle'].play(-1).set_volume(0.6)
            self.transition_target = Battle(player_monsters=self.player_monsters,
                                            opponent_monsters=character.monsters,
                                            monster_frames=self.monster_frames,
                                            background_surface=self.background_frames[
                                                character.character_data['biome']],
                                            fonts=self.fonts,
                                            end_battle=self.end_battle,
                                            character=character,
                                            sounds=self.audio)
            self.tint_mode = 'tint'
        else:
            self.player.unblock()
            self.check_evolution()

    # Transition system
    def transition_check(self):
        sprites = [sprite for sprite in self.transition_sprites if sprite.rect.colliderect(self.player.hitbox)]
        if sprites:
            self.player.block()
            self.transition_target = sprites[0].target  # Gets transition position
            self.tint_mode = 'tint'

    def tint_screen(self, dt):
        if self.tint_mode == 'untint':
            self.tint_progress -= self.tint_speed * dt

        if self.tint_mode == 'tint':
            self.tint_progress += self.tint_speed * dt
            if self.tint_progress >= 255: # If full tint value
                if type(self.transition_target) == Battle:  # Checking if transition target type is from the Battle class
                    self.battle = self.transition_target
                elif self.transition_target == 'level':  # Returning to the overworld from battle
                    self.battle = None
                else:
                    self.setup(tmx_map=self.tmx_maps[self.transition_target[0]],
                               player_start_position=self.transition_target[1])
                self.tint_mode = 'untint'
                self.transition_target = None

        self.tint_progress = max(0, min(self.tint_progress, 255))  # Can never go beyond 0-255
        self.tint_surface.set_alpha(self.tint_progress)
        self.display_surface.blit(self.tint_surface, (0, 0))

    def end_battle(self, character):
        self.audio['battle'].stop()
        self.transition_target = 'level'
        self.tint_mode = 'tint'
        if character:
            character.character_data['defeated'] = True
            self.create_dialogue(character=character)
        elif not self.evolution:
            self.player.unblock()
            self.check_evolution()

    # Monster encounters
    def check_monster(self):
        if [sprite for sprite in self.grass_monster_sprites if sprite.rect.colliderect(self.player.hitbox)
                                                               and not self.battle
                                                               and self.player.direction]: # If character collides with grass, and is not in battle and is moving
            if not self.encounter_timer.active:
                self.encounter_timer.activate()

    def monster_encounter(self):
        sprites = [sprite for sprite in self.grass_monster_sprites if sprite.rect.colliderect(self.player.hitbox)]
        if sprites and self.player.direction: # If player collision with grass and is moving
            self.encounter_timer.duration = random.randint(800, 2500)
            self.player.block()
            self.audio['overworld'].stop()
            self.audio['battle'].play(-1).set_volume(0.6)
            self.transition_target = Battle(player_monsters=self.player_monsters,
                                            opponent_monsters={index: Monster(name=monster, level=sprites[0].level + random.randint(-3, 3)) for index, monster in enumerate(sprites[0].monsters)},
                                            monster_frames=self.monster_frames,
                                            background_surface=self.background_frames[sprites[0].biome],
                                            fonts=self.fonts,
                                            end_battle=self.end_battle,
                                            character=None,
                                            sounds=self.audio)
            self.tint_mode = 'tint'

    def check_evolution(self):
        for index, monster in self.player_monsters.items():
            if monster.evolution:
                if monster.level == monster.evolution[1]: # Gets level index
                    self.audio['evolution'].play().set_volume(0.6)
                    self.player.block()
                    self.evolution = Evolution(frames=self.monster_frames['monsters'],
                                               start_monster=monster.name,
                                               end_monster=monster.evolution[0],
                                               font=self.fonts['bold'],
                                               end_evolution=self.end_evolution,
                                               star_animation_frames=self.star_animation_frames)

                    self.player_monsters[index] = Monster(name=monster.evolution[0], level=monster.level)
        if not self.evolution:
            self.audio['overworld'].play(-1).set_volume(0.6)

    def end_evolution(self):
        self.evolution = None
        self.player.unblock()
        self.audio['evolution'].stop()
        self.audio['overworld'].play(-1).set_volume(0.6)

    # Run game
    def run(self):
        while self.running:
            dt = self.clock.tick() / 1000
            self.display_surface.fill('black')

            # Event loop
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    exit()  # sys

            # Updating
            self.encounter_timer.update()
            self.input()
            self.transition_check()
            self.all_sprites.update(dt)
            self.check_monster()

            # Drawing
            self.all_sprites.draw(self.player)

            # Overlays
            if self.dialogue_tree:
                self.dialogue_tree.update()

            if self.index_open:
                self.monster_index.update(dt)

            if self.battle:
                self.battle.update(dt)

            if self.evolution:
                self.evolution.update(dt)

            # Update screen
            self.tint_screen(dt)
            pygame.display.update()


if __name__ == '__main__':
    game = Game()
    game.run()
