from ursina import *

class FPSPlayer:
    def __init__(self, speed=6, jump_force=8, gravity=20, mouse_sens=100):
        self.speed = speed
        self.jump_force = jump_force
        self.gravity = gravity
        self.mouse_sens = mouse_sens

        # dimensões do player (cubinho)
        self.body_height = 0.5
        self.body_radius = 0.25   # metade do scale x/z

        self.entity = Entity(
            model='cube',
            scale=(0.5, 0.5, 0.5),
            collider='box',
            visible=False
        )

        # câmara ao nível "olhos"
        self.camera_pivot = Entity(parent=self.entity, position=(0, self.body_height * 0.9, 0))
        camera.parent = self.camera_pivot
        camera.position = (0, 0, 0)
        camera.rotation = (0, 0, 0)
        camera.fov = 90

        mouse.locked = True
        self.velocity_y = 0.0

        # para não encostar demasiado nos colliders (troncos/mobs)
        self.radius = self.body_radius + 0.05

    @property
    def position(self):
        return self.entity.position

    def reset_to(self, pos: Vec3):
        self.entity.position = pos
        self.velocity_y = 0.0

    def look_update(self):
        if mouse.locked:
            self.camera_pivot.rotation_y += mouse.velocity[0] * self.mouse_sens
            camera.rotation_x -= mouse.velocity[1] * self.mouse_sens
            camera.rotation_x = clamp(camera.rotation_x, -80, 80)

    def _move_axis_with_collision(self, delta: Vec3):
        if abs(delta.x) < 1e-6 and abs(delta.z) < 1e-6:
            return

        # raycast a partir do centro do corpo (para apanhar troncos e mobs)
        origin = self.entity.world_position + Vec3(0, self.body_height * 0.5, 0)

        direction = delta.normalized()
        distance = delta.length() + self.radius

        hit = raycast(origin, direction, distance=distance, ignore=(self.entity,))
        if hit.hit:
            allowed = max(0.0, hit.distance - self.radius)
            self.entity.position += direction * allowed
        else:
            self.entity.position += delta

    def move_update(self):
        move = Vec3(
            held_keys['d'] - held_keys['a'],
            0,
            held_keys['w'] - held_keys['s']
        )

        if move.length() == 0:
            return

        move = move.normalized()

        forward = self.camera_pivot.forward
        forward.y = 0
        forward = forward.normalized()

        right = self.camera_pivot.right
        right.y = 0
        right = right.normalized()

        direction = (forward * move.z + right * move.x)
        if direction.length() == 0:
            return
        direction = direction.normalized()

        step = direction * self.speed * time.dt

        # slide: X depois Z
        self._move_axis_with_collision(Vec3(step.x, 0, 0))
        self._move_axis_with_collision(Vec3(0, 0, step.z))

    def physics_update(self, hit):
        """
        hit: raycast para baixo (contra o collider 'mesh' do terreno)
        """
        on_ground = False
        desired_y = self.entity.y

        if hit and hit.hit:
            # o "chão" + metade da altura do corpo
            desired_y = hit.world_point.y + (self.body_height / 2)
            close = (self.entity.y - desired_y <= 0.05) and (self.velocity_y <= 0)
            if close:
                on_ground = True

        if on_ground:
            self.entity.y = desired_y
            self.velocity_y = 0
            if held_keys['space']:
                self.velocity_y = self.jump_force
        else:
            self.velocity_y -= self.gravity * time.dt
            self.entity.y += self.velocity_y * time.dt

    def input(self, key):
        if key == 'escape':
            mouse.locked = not mouse.locked
