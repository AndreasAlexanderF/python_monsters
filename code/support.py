import pygame

from settings import *
from os.path import join
from os import walk
from pytmx.util_pygame import load_pygame

# import functions
def import_image(*path, alpha=True, format='png'):
	full_path = join('..', *path) + f'.{format}'
	return pygame.image.load(full_path).convert_alpha() if alpha else pygame.image.load(full_path).convert()

def import_folder(*path):
	frames = []
	for folder_path, sub_folders, image_names in walk(join('..', *path)):
		for image_name in sorted(image_names, key=lambda name: int(name.split('.')[0])):
			full_path = join(folder_path, image_name)
			surface = pygame.image.load(full_path).convert_alpha()
			frames.append(surface)
	return frames


def import_folder_dict(*path): # Retaining folder name and surface
	frames = {}
	for folder_path, sub_folders, image_names in walk(join('..', *path)):
		for image_name in image_names:
			full_path = join(folder_path, image_name)
			surface = pygame.image.load(full_path).convert_alpha()
			frames[image_name.split('.')[0]] = surface
	return frames


def import_sub_folders(*path): # Goes into a folder with lots of subfolders
	frames = {}
	for _, sub_folders, _ in walk(join('..', *path)):
		if sub_folders:
			for sub_folder in sub_folders:
				frames[sub_folder] = import_folder(*path, sub_folder)
	return frames


def import_tilemap(columns, rows, *path):
	frames = {}
	surface = import_image(*path)
	cell_width, cell_height = surface.get_width() / columns, surface.get_height() / rows
	for column in range(columns):
		for row in range(rows):
			cutout_rect = pygame.Rect(column * cell_width, row * cell_height, cell_width, cell_height)
			cutout_surface = pygame.Surface((cell_width, cell_height))

			cutout_surface.fill('green')
			cutout_surface.set_colorkey('green')

			cutout_surface.blit(surface, (0, 0), cutout_rect)
			frames[(column, row)] = cutout_surface

	return frames


def coast_importer(columns, rows, *path):
	frame_dict = import_tilemap(columns, rows, *path)
	new_dict = {}
	terrains = ['grass', 'grass_i', 'sand_i', 'sand', 'rock', 'rock_i', 'ice', 'ice_i']
	sides = {
		'topleft': (0, 0), 'top': (1, 0), 'topright': (2, 0),
		'left': (0, 1), 'right': (2, 1),
		'bottomleft': (0, 2), 'bottom': (1, 2), 'bottomright': (2, 2)
	}
	for index, terrain in enumerate(terrains): # Returns index
		new_dict[terrain] = {}

		for key, position in sides.items():
			new_dict[terrain][key] = [frame_dict[(position[0] + index * 3, position[1] + row)] for row in range(0, rows, 3)]

	return new_dict


def character_importer(columns, rows, *path):
	frame_dict = import_tilemap(columns, rows, *path)
	new_dict = {}
	for row, direction in enumerate(('down', 'left', 'right', 'up')):
		new_dict[direction] = [frame_dict[(column, row)] for column in range(columns)]
	return new_dict


def all_character_import(*path):
	new_dict = {}
	for _, _, image_names in walk(join('..', *path)):
		for image in image_names:
			image_name = image.split('.')[0]
			new_dict[image_name] = character_importer(4, 4, *path, image_name)

	return new_dict

def tmx_importer(*path):
	tmx_dict = {}
	for folder_path, sub_folders, file_names in walk(join('..', *path)):
		for file in file_names:
			tmx_dict[file.split('.')[0]] = load_pygame(join(folder_path, file))

	return tmx_dict

def monster_importer(columns, rows, *path):
	# monster_dict = {'monster': {'attack': [], 'idle': []}}
	monster_dict = {}
	for folder_path, sub_folders, image_names in walk(join('..', *path)):
		for image in image_names:
			image_name = image.split('.')[0]
			monster_dict[image_name] = {}
			frame_dict = import_tilemap(columns, rows, *path, image_name)
			for row, key in enumerate(('idle', 'attack')):
				monster_dict[image_name][key] = [frame_dict[(column, row)] for column in range(columns)]
	return monster_dict

def outline_creator(frame_dict, width):
	outline_frame_dict = {}
	for monster, monster_frames in frame_dict.items():
		outline_frame_dict[monster] = {}
		for state, frames in monster_frames.items():
			outline_frame_dict[monster][state] = []
			for frame in frames:
				new_surface = pygame.Surface(vector(frame.get_size()) + vector(width * 2), pygame.SRCALPHA)
				new_surface.fill((0, 0, 0, 0))
				white_frame = pygame.mask.from_surface(frame).to_surface() # Turning to white image
				white_frame.set_colorkey('black')

				# Requires 8 mask images for all 8 directions
				new_surface.blit(white_frame, (0, 0)) # topleft
				new_surface.blit(white_frame, (width, 0)) # top
				new_surface.blit(white_frame, (width * 2, 0)) # topright
				new_surface.blit(white_frame, (width * 2, width)) # centerright
				new_surface.blit(white_frame, (width * 2, width * 2)) # bottomright
				new_surface.blit(white_frame, (width, width * 2)) # bottom
				new_surface.blit(white_frame, (0, width * 2)) # bottomleft
				new_surface.blit(white_frame, (0, width)) # centerleft
				outline_frame_dict[monster][state].append(new_surface)
	return outline_frame_dict


def attack_importer(*path):
	attack_dict = {}
	for folder_path, _, image_names in walk(join('..', *path)):
		dict_path = folder_path[3:] # Removes '..\'

		for image in image_names:
			image_name = image.split('.')[0]
			attack_dict[image_name] = list(import_tilemap(4, 1, dict_path, image_name).values())
	return attack_dict


# Game functions
def draw_bar(surface, rect, value, max_value, colour, bg_colour, radius=1):
	ratio = rect.width / max_value  # How much value per pixel
	bg_rect = rect.copy()
	progress = max(0, min(rect.width, value * ratio))
	progress_rect = pygame.FRect(rect.topleft, (progress, rect.height))
	pygame.draw.rect(surface, bg_colour, bg_rect, 0, radius)
	pygame.draw.rect(surface, colour, progress_rect, 0, radius)

def check_connection(radius, entity, target, tolerance=30):
	relation = vector(target.rect.center) - vector(entity.rect.center)
	if relation.length() < radius:
		if entity.facing_direction == 'left' and relation.x < 0 and abs(relation.y) < tolerance or \
				entity.facing_direction == 'right' and relation.x > 0 and abs(relation.y) < tolerance or \
				entity.facing_direction == 'up' and relation.y < 0 and abs(relation.x) < tolerance or \
				entity.facing_direction == 'down' and relation.y > 0 and abs(relation.x) < tolerance:
			return True

def audio_importer(*path):
	files = {}
	for folder_path, _, file_names in walk(join('..', *path)):
		for file_name in file_names:
			full_path = join(folder_path, file_name)
			files[file_name.split('.')[0]] = pygame.mixer.Sound(full_path)

	return files
