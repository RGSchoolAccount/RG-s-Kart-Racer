import pygame

pygame.init()
track = pygame.Surface((1000, 1000))

# Outer red boundary wall and green grass infield
track.fill((255, 0, 0))
pygame.draw.rect(track, (34, 139, 34), (40, 40, 920, 920))

# Grey tarmac loop (outer grey rounded box minus inner green island)
pygame.draw.rect(track, (100, 100, 100), (150, 150, 700, 700), border_radius=250)
pygame.draw.rect(track, (34, 139, 34), (290, 290, 420, 420), border_radius=130)

# White start/finish line and yellow speed boost pad
pygame.draw.rect(track, (255, 255, 255), (150, 500, 140, 20))
pygame.draw.rect(track, (255, 255, 0), (480, 170, 60, 100))

pygame.image.save(track, "track.png")
print("track.png created!")
