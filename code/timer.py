import pygame.time

class Timer:
	def __init__(self, duration, function=None, repeat=None, autostart=False):
		self.duration = duration
		self.start_time = 0
		self.active = False
		self.function = function
		self.repeat = repeat

		if autostart:
			self.activate()

	def activate(self):
		self.active = True
		self.start_time = pygame.time.get_ticks()

	def deactivate(self):
		self.active = False
		self.start_time = 0
		if self.repeat:
			self.activate()

	def update(self):
		if pygame.time.get_ticks() - self.start_time >= self.duration:
			if self.function and self.start_time != 0:
				self.function()
			self.deactivate()
