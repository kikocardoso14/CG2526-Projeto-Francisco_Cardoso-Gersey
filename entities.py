from ursina import *
import random

class DecorSpawner:
    def __init__(self):
        self.decorated_chunks = set()

    # =========================
    #           ÁRVORE
    # =========================
    def spawn_tree(self, wx, wz, base_y):
        trunk_height = 3.0
        trunk_scale = random.uniform(0.55, 0.70)
        crown_scale = random.uniform(2.0, 2.6)

        # Tronco
        Entity(
            model='cube',
            texture='wood',
            scale=(trunk_scale, trunk_height, trunk_scale),
            position=(wx, base_y + trunk_height / 2, wz),
            collider='box'
        )

        # Copa
        Entity(
            model='icosphere',
            texture='wood_top',
            scale=(crown_scale, crown_scale, crown_scale),
            position=(wx, base_y + trunk_height + (crown_scale * 0.45), wz),
            collider=None
        )

    # =========================
    #        PEDREGULHO
    # =========================
    def spawn_rock(self, wx, wz, base_y):
        sx = random.uniform(0.6, 1.4)
        sy = random.uniform(0.4, 1.0)
        sz = random.uniform(0.6, 1.4)

        Entity(
            model='icosphere',
            texture='pedra',   # ✅ textura externa (pedra.png / pedra.jpg)
            scale=(sx, sy, sz),
            position=(wx, base_y + sy / 2, wz),
            rotation=Vec3(
                random.uniform(0, 360),
                random.uniform(0, 360),
                random.uniform(0, 360)
            ),
            collider='box'
        )

    # =========================
    #      SPAWN POR CHUNK
    # =========================
    def spawn_for_chunk_once(self, world, cx, cz):
        if (cx, cz) in self.decorated_chunks:
            return
        self.decorated_chunks.add((cx, cz))

        start_x = cx * world.chunk_size
        start_z = cz * world.chunk_size

        # ----- ÁRVORE (1 por chunk) -----
        tx = random.randint(start_x, start_x + world.chunk_size - 1)
        tz = random.randint(start_z, start_z + world.chunk_size - 1)
        ty = (world.terrain_height(tx, tz) - world.height_amplitude / 2)
        self.spawn_tree(tx, tz, ty)

        # ----- PEDREGULHOS (1 a 3 por chunk) -----
        for _ in range(random.randint(1, 3)):
            rx = random.randint(start_x, start_x + world.chunk_size - 1)
            rz = random.randint(start_z, start_z + world.chunk_size - 1)
            ry = (world.terrain_height(rx, rz) - world.height_amplitude / 2)
            self.spawn_rock(rx, rz, ry)
