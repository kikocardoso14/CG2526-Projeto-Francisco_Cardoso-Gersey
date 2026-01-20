from ursina import *
import random
import math

class Mob(Entity):
    def __init__(self, position=(0,0,0), speed=2.0, chase_speed=3.5, aggro_range=10.0):
        super().__init__(
            model='cube',
            texture='stone',
            color=color.rgb(220, 80, 80),
            position=position,
            scale=(1, 1, 1),
            collider='box'
        )

        self.base_pos = Vec3(*position)
        self.speed = speed
        self.chase_speed = chase_speed
        self.aggro_range = aggro_range

        ang = random.uniform(0, math.tau)
        self.patrol_dir = Vec3(math.cos(ang), 0, math.sin(ang)).normalized()
        self.patrol_radius = random.uniform(4, 9)

        # ==== animação procedural ====
        self.anim_t = random.uniform(0, 1000)
        self.bob_amp = random.uniform(0.05, 0.10)
        self.bob_speed = random.uniform(2.0, 3.5)
        self.wobble_amp = random.uniform(3.0, 7.0)   # graus
        self.wobble_speed = random.uniform(2.0, 4.0)

        self.base_scale = self.scale
        self.walk_squash = 0.08  # intensidade squash/stretch

    def _animate(self, moving: bool):
        self.anim_t += time.dt

        # bobbing (sempre, mas mais forte a mover)
        amp = self.bob_amp * (1.6 if moving else 0.8)
        self.y = self.base_pos.y + math.sin(self.anim_t * self.bob_speed) * amp

        # wobble (rotação suave)
        wob = math.sin(self.anim_t * self.wobble_speed) * self.wobble_amp
        self.rotation_z = wob * (1.0 if moving else 0.5)

        # squash/stretch quando anda
        if moving:
            s = math.sin(self.anim_t * (self.bob_speed * 1.3))
            self.scale_x = self.base_scale.x * (1.0 + s * self.walk_squash)
            self.scale_z = self.base_scale.z * (1.0 + s * self.walk_squash)
            self.scale_y = self.base_scale.y * (1.0 - s * self.walk_squash)
        else:
            self.scale = self.base_scale

    def update_mob(self, player_entity: Entity):
        # distância ao player (XZ)
        to_player = player_entity.position - self.position
        to_player.y = 0
        dist = to_player.length()

        moved = False

        if dist < self.aggro_range:
            # chase
            if dist > 0.001:
                direction = to_player.normalized()
                # olha para o player (gira no y)
                self.look_at(player_entity.position)
                self.rotation_x = 0
                self.rotation_z = 0

                step = direction * self.chase_speed * time.dt
                self._move_with_collision(step)
                moved = True
        else:
            # patrulha
            offset = self.position - self.base_pos
            offset.y = 0

            if offset.length() > self.patrol_radius:
                self.patrol_dir = (-offset).normalized()

            step = self.patrol_dir * self.speed * time.dt
            self._move_with_collision(step)
            moved = True

        # manter base_pos atualizado no chão (para o bobbing não afundar)
        ground = raycast(self.world_position + Vec3(0, 1, 0), Vec3(0, -1, 0), distance=6, ignore=(self,))
        if ground.hit:
            self.base_pos.y = ground.world_point.y + 0.5

        self._animate(moving=moved)

    def _move_with_collision(self, step: Vec3):
        # slide X depois Z
        if abs(step.x) > 1e-6:
            hitx = raycast(self.world_position + Vec3(0, 0.5, 0),
                           Vec3(step.x, 0, 0).normalized(),
                           distance=abs(step.x) + 0.55,
                           ignore=(self,))
            if not hitx.hit:
                self.x += step.x

        if abs(step.z) > 1e-6:
            hitz = raycast(self.world_position + Vec3(0, 0.5, 0),
                           Vec3(0, 0, step.z).normalized(),
                           distance=abs(step.z) + 0.55,
                           ignore=(self,))
            if not hitz.hit:
                self.z += step.z
