from ursina import *
import math

class World:
    def __init__(self, seed=1337, chunk_size=16, render_distance=2, noise_scale=0.08,
                 height_amplitude=7):

        self.seed = seed
        self.chunk_size = chunk_size
        self.render_distance = render_distance
        self.noise_scale = noise_scale
        self.height_amplitude = height_amplitude

        self.chunks = {}          # (cx, cz) -> Entity(mesh)
        self.current_chunk = None
        self.goal = None

    # ================== PERLIN/FRACTAL (sem libs) ==================
    def _fade(self, t: float) -> float:
        return t*t*t*(t*(t*6 - 15) + 10)

    def _lerp(self, a: float, b: float, t: float) -> float:
        return a + t * (b - a)

    def _hash(self, ix: int, iz: int) -> int:
        n = ix * 374761393 + iz * 668265263 + self.seed * 1442695040888963407
        n = (n ^ (n >> 13)) * 1274126177
        n = n ^ (n >> 16)
        return n & 0xffffffff

    def _grad(self, ix: int, iz: int):
        h = self._hash(ix, iz)
        angle = (h / 0xffffffff) * (math.tau)
        return math.cos(angle), math.sin(angle)

    def _dot_grid_gradient(self, ix: int, iz: int, x: float, z: float) -> float:
        gx, gz = self._grad(ix, iz)
        dx = x - ix
        dz = z - iz
        return dx * gx + dz * gz

    def perlin2(self, x: float, z: float) -> float:
        x0 = math.floor(x); x1 = x0 + 1
        z0 = math.floor(z); z1 = z0 + 1
        sx = self._fade(x - x0)
        sz = self._fade(z - z0)

        n00 = self._dot_grid_gradient(x0, z0, x, z)
        n10 = self._dot_grid_gradient(x1, z0, x, z)
        n01 = self._dot_grid_gradient(x0, z1, x, z)
        n11 = self._dot_grid_gradient(x1, z1, x, z)

        ix0 = self._lerp(n00, n10, sx)
        ix1 = self._lerp(n01, n11, sx)
        return self._lerp(ix0, ix1, sz)

    def fbm(self, x: float, z: float, octaves=4, lacunarity=2.0, gain=0.5) -> float:
        amp = 1.0
        freq = 1.0
        total = 0.0
        norm = 0.0
        for _ in range(octaves):
            total += self.perlin2(x * freq, z * freq) * amp
            norm += amp
            amp *= gain
            freq *= lacunarity
        return total / max(norm, 1e-6)

    def terrain_height(self, wx: int, wz: int) -> int:
        n = self.fbm(wx * self.noise_scale, wz * self.noise_scale, octaves=4)
        h = int(round((n + 1) * 0.5 * self.height_amplitude))
        return max(0, h)

    # ================== CHUNKS (LOW POLY MESH) ==================
    def chunk_coords(self, x: float, z: float):
        cx = math.floor(x / self.chunk_size)
        cz = math.floor(z / self.chunk_size)
        return int(cx), int(cz)

    def _build_chunk_mesh(self, cx: int, cz: int):
        """
        Flat-shaded mesh low-poly:
        - duplica vertices por triângulo (facetas)
        - offset em Y para centrar terreno
        - winding order corrigido (faces viradas para cima)
        """
        size = self.chunk_size
        start_x = cx * size
        start_z = cz * size

        vertices = []
        triangles = []
        uvs = []
        normals = []

        y_offset = self.height_amplitude / 2

        def add_tri(v0, v1, v2, uv0, uv1, uv2):
            base = len(vertices)
            vertices.extend([v0, v1, v2])
            uvs.extend([uv0, uv1, uv2])
            triangles.extend([base, base + 1, base + 2])

            n = (v1 - v0).cross(v2 - v0).normalized()
            normals.extend([n, n, n])

        for dz in range(size):
            for dx in range(size):
                wx0 = start_x + dx
                wz0 = start_z + dz
                wx1 = start_x + dx + 1
                wz1 = start_z + dz + 1

                y00 = self.terrain_height(wx0, wz0) - y_offset
                y10 = self.terrain_height(wx1, wz0) - y_offset
                y01 = self.terrain_height(wx0, wz1) - y_offset
                y11 = self.terrain_height(wx1, wz1) - y_offset

                v00 = Vec3(dx,     y00, dz)
                v10 = Vec3(dx + 1, y10, dz)
                v01 = Vec3(dx,     y01, dz + 1)
                v11 = Vec3(dx + 1, y11, dz + 1)

                uv00 = (dx / size, dz / size)
                uv10 = ((dx + 1) / size, dz / size)
                uv01 = (dx / size, (dz + 1) / size)
                uv11 = ((dx + 1) / size, (dz + 1) / size)

                add_tri(v00, v10, v01, uv00, uv10, uv01)
                add_tri(v10, v11, v01, uv10, uv11, uv01)

        mesh = Mesh(vertices=vertices, triangles=triangles, uvs=uvs, normals=normals, mode='triangle')
        mesh.generate()
        return mesh, Vec3(start_x, 0, start_z)

    def generate_chunk(self, cx: int, cz: int):
        if (cx, cz) in self.chunks:
            return

        mesh, pos = self._build_chunk_mesh(cx, cz)

        e = Entity(
            model=mesh,
            position=pos,
            texture='grass',   #  sempre verde
            collider='mesh'
        )
        self.chunks[(cx, cz)] = e

    def destroy_chunk(self, cx: int, cz: int):
        e = self.chunks.pop((cx, cz), None)
        if e:
            destroy(e)

    def ensure_chunks(self, player_pos: Vec3):
        """
        Retorna True quando muda de chunk.
        """
        pcx, pcz = self.chunk_coords(player_pos.x, player_pos.z)

        changed = (self.current_chunk != (pcx, pcz))
        if not changed:
            return False

        self.current_chunk = (pcx, pcz)

        for dx in range(-self.render_distance, self.render_distance + 1):
            for dz in range(-self.render_distance, self.render_distance + 1):
                self.generate_chunk(pcx + dx, pcz + dz)

        to_remove = []
        for (cx, cz) in list(self.chunks.keys()):
            if abs(cx - pcx) > self.render_distance + 1 or abs(cz - pcz) > self.render_distance + 1:
                to_remove.append((cx, cz))
        for key in to_remove:
            self.destroy_chunk(*key)

        return True

    # ================== GOAL ==================
    def place_goal_once(self, player_pos: Vec3):
        if self.goal:
            return self.goal

        pcx, pcz = self.chunk_coords(player_pos.x, player_pos.z)
        gcx, gcz = pcx + 3, pcz + 3

        gx = gcx * self.chunk_size + self.chunk_size // 2
        gz = gcz * self.chunk_size + self.chunk_size // 2
        gy = (self.terrain_height(gx, gz) - (self.height_amplitude / 2)) + 2

        self.goal = Entity(
            model='cube',
            texture='sand',
            color=color.yellow,
            scale=(1, 1, 1),
            position=(gx, gy, gz),
            collider='box'
        )
        return self.goal

    # ================== RAYCAST ==================
    def ground_raycast(self, player_entity: Entity):
        return raycast(
            player_entity.world_position + Vec3(0, 1, 0),
            Vec3(0, -1, 0),
            distance=6,
            ignore=(player_entity,)
        )
