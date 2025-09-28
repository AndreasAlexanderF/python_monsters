from settings import *
from timer import Timer

class Evolution:
    def __init__(self, frames, start_monster, end_monster, font, end_evolution, star_animation_frames):
        self.display_surface = pygame.display.get_surface()
        self.start_monster_surface = pygame.transform.scale2x(frames[start_monster]['idle'][0]) # Doubles size of surface
        self.end_monster_surface = pygame.transform.scale2x(frames[end_monster]['idle'][0])
        self.timers = {
            'start': Timer(duration=800, autostart=True),
            'end': Timer(duration=2000, function=end_evolution)
        }

        # Star animation
        self.star_frames = [pygame.transform.scale2x(frame) for frame in star_animation_frames]
        self.frame_index = 0

        # Screen tint
        self.tint_surface = pygame.Surface(self.display_surface.get_size())
        self.tint_surface.set_alpha(200)

        # White tint to monster
        self.start_monster_surface_white = pygame.mask.from_surface(self.start_monster_surface).to_surface()
        self.start_monster_surface_white.set_colorkey('black')

        self.tint_amount, self.tint_speed = 0, 80
        self.start_monster_surface_white.set_alpha(self.tint_amount)

        # Text
        self.start_text_surface = font.render(f'{start_monster} is evolving...', False, COLORS['black'])
        self.end_text_surface = font.render(f'{start_monster} has evolved into {end_monster}!', False, COLORS['black'])

    def display_stars(self, dt):
        self.frame_index += 20 * dt
        if self.frame_index < len(self.star_frames):
            frame = self.star_frames[int(self.frame_index)]
            rect = frame.get_frect(center=(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2))
            self.display_surface.blit(frame, rect)

    def update(self, dt):
        for timer in self.timers.values():
            timer.update()

        if not self.timers['start'].active:
            self.display_surface.blit(self.tint_surface, (0, 0))
            if self.tint_amount < 255:
                rect = self.start_monster_surface.get_frect(center=(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2))
                self.display_surface.blit(self.start_monster_surface, rect)

                self.tint_amount += self.tint_speed * dt
                self.start_monster_surface_white.set_alpha(self.tint_amount) # Surface will fade into white surface

                self.display_surface.blit(self.start_monster_surface_white, rect)

                text_rect = self.start_text_surface.get_frect(midtop=rect.midbottom + vector(0, 20))
                pygame.draw.rect(surface=self.display_surface, color=COLORS['white'], rect=text_rect.inflate(20, 20), border_radius=5)
                self.display_surface.blit(self.start_text_surface, text_rect)

            else: # Displays final evolution
                rect = self.end_monster_surface.get_frect(center=(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2))
                self.display_surface.blit(self.end_monster_surface, rect)

                text_rect = self.end_text_surface.get_frect(midtop=rect.midbottom + vector(0, 20))
                pygame.draw.rect(surface=self.display_surface, color=COLORS['white'], rect=text_rect.inflate(20, 20),
                                 border_radius=5)
                self.display_surface.blit(self.end_text_surface, text_rect)
                self.display_stars(dt)

                if not self.timers['end'].active:
                    self.timers['end'].activate()
