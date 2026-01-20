from ursina import *
from world import World
from player_fps import FPSPlayer
from entities import DecorSpawner
from mobs import Mob
import random
import math

app = Ursina()
window.fullscreen = True

# FUNDO / SKY
try:
    if scene.sky:
        destroy(scene.sky)
except:
    pass
scene.sky = Sky(color=color.rgb(60, 80, 120))

# ILUMINAÇÃO
AmbientLight(color=color.rgb(40, 40, 40))
sun = DirectionalLight(color=color.rgb(180, 180, 170), shadows=False)
sun.look_at(Vec3(1, -1, -1))

# WORLD
world = World(
    seed=1337,
    chunk_size=16,
    render_distance=2,
    noise_scale=0.08,
    height_amplitude=7
)

# PLAYER
player = FPSPlayer(speed=6, jump_force=8, gravity=20, mouse_sens=100)

# DECOR
decor = DecorSpawner()

# INIT
world.ensure_chunks(player.position)
spawn_y = (world.terrain_height(0, 0) - world.height_amplitude / 2) + 3
spawn_point = Vec3(0, spawn_y, 0)
player.reset_to(spawn_point)
world.place_goal_once(player.position)

# COINS
COINS_TO_WIN = 5
coins_collected = 0
coins = []
coin_chunks = set()

coin_ui = Text(
    text=f"Coins: {coins_collected}/{COINS_TO_WIN}",
    position=(-0.65, 0.45),   # fix (não usa window.top_left)
    scale=1.5,
    origin=(0, 0)
)

hint_ui = None

def spawn_coin(wx, wz):
    y = (world.terrain_height(wx, wz) - world.height_amplitude / 2) + 1.2

    coin = Entity(
        model='icosphere',
        color=color.yellow,
        scale=0.25,
        position=(wx, y, wz),
        collider=None
    )

    coin.light = PointLight(
        parent=coin,
        color=color.yellow,
        intensity=10,
        range=8
    )

    coin.rotation_speed = random.uniform(60, 140)
    coins.append(coin)

def spawn_coins_for_chunk(cx, cz):
    if (cx, cz) in coin_chunks:
        return
    coin_chunks.add((cx, cz))

    if (len(coins) + coins_collected) >= (COINS_TO_WIN + 3):
        return

    if random.random() < 0.45:
        wx = random.randint(cx * world.chunk_size, cx * world.chunk_size + world.chunk_size - 1)
        wz = random.randint(cz * world.chunk_size, cz * world.chunk_size + world.chunk_size - 1)
        spawn_coin(wx, wz)

# MOBS
mobs = []
mob_chunks = set()

def spawn_mobs_for_chunk(cx, cz):
    if (cx, cz) in mob_chunks:
        return
    mob_chunks.add((cx, cz))

    for _ in range(random.choice([0, 1, 1, 2])):
        wx = random.randint(cx * world.chunk_size, cx * world.chunk_size + world.chunk_size - 1)
        wz = random.randint(cz * world.chunk_size, cz * world.chunk_size + world.chunk_size - 1)

        if (Vec3(wx, 0, wz) - Vec3(player.position.x, 0, player.position.z)).length() < 7:
            continue

        y = (world.terrain_height(wx, wz) - world.height_amplitude / 2) + 0.5
        mobs.append(Mob(position=(wx, y, wz), speed=1.6, chase_speed=3.2, aggro_range=12))

# =========================
#        PIRILAMPOS
# =========================
fireflies = []
firefly_chunks = set()

def spawn_firefly(wx, wz):
    base_y = (world.terrain_height(wx, wz) - world.height_amplitude / 2) + random.uniform(2.5, 2.0)

    f = Entity(
        model='sphere',
        scale=0.08,
        color=color.rgb(255, 255, 180),
        position=(wx + random.uniform(-0.4, 0.4), base_y, wz + random.uniform(-0.4, 0.4)),
        collider=None
    )

    f.light = PointLight(
        parent=f,
        color=color.rgb(255, 255, 180),
        intensity=2.0,
        range=4
    )

    f.base_pos = f.position
    f.t = random.uniform(0, 1000)
    f.bob_amp = random.uniform(0.15, 0.35)
    f.bob_speed = random.uniform(1.5, 2.6)
    f.wander_amp = random.uniform(0.4, 1.1)
    f.wander_speed = random.uniform(0.3, 0.7)
    f.flicker_speed = random.uniform(4.0, 7.0)

    fireflies.append(f)

def spawn_fireflies_for_chunk(cx, cz):
    if (cx, cz) in firefly_chunks:
        return
    firefly_chunks.add((cx, cz))

    count = random.choice([0, 1, 1, 2, 3])
    start_x = cx * world.chunk_size
    start_z = cz * world.chunk_size

    for _ in range(count):
        wx = random.randint(start_x, start_x + world.chunk_size - 1)
        wz = random.randint(start_z, start_z + world.chunk_size - 1)
        spawn_firefly(wx, wz)

def update_fireflies():
    for f in fireflies:
        f.t += time.dt

        f.position = f.base_pos + Vec3(
            math.sin(f.t * f.wander_speed) * f.wander_amp,
            math.sin(f.t * f.bob_speed) * f.bob_amp,
            math.cos(f.t * f.wander_speed) * f.wander_amp
        )

        flick = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(f.t * f.flicker_speed))
        f.light.intensity = 1.2 + 1.8 * flick

# GAME
game_won = False
win_label = None

def freeze_mobs():
    for m in mobs:
        m.collider = None

def update():
    global game_won, win_label, coins_collected, hint_ui

    changed = world.ensure_chunks(player.position)
    world.place_goal_once(player.position)

    if changed and world.current_chunk:
        cx, cz = world.current_chunk
        decor.spawn_for_chunk_once(world, cx, cz)
        spawn_mobs_for_chunk(cx, cz)
        spawn_coins_for_chunk(cx, cz)
        spawn_fireflies_for_chunk(cx, cz)  # pirilampos por chunk

    player.look_update()
    player.move_update()

    hit = world.ground_raycast(player.entity)
    player.physics_update(hit)

    if player.entity.y < -30:
        player.reset_to(spawn_point)

    if not game_won:
        for m in mobs:
            m.update_mob(player.entity)
            if (m.position - player.position).length() < 1.2:
                player.reset_to(spawn_point)
                break

    for c in coins[:]:
        c.rotation_y += c.rotation_speed * time.dt

        if (c.position - player.position).length() < 1.2:
            if hasattr(c, 'light') and c.light:
                destroy(c.light)
            destroy(c)
            coins.remove(c)

            coins_collected += 1
            coin_ui.text = f"Coins: {coins_collected}/{COINS_TO_WIN}"

            if coins_collected >= COINS_TO_WIN and hint_ui is None:
                hint_ui = Text("Go to the escape gate!", position=(-0.25, 0.35), scale=2, color=color.azure)

    update_fireflies()  # animação dos pirilampos

    if world.goal and not game_won and coins_collected >= COINS_TO_WIN:
        if (player.position - world.goal.position).length() < 2.0:
            game_won = True
            win_label = Text("YOU WIN!", scale=2, origin=(0, 0), color=color.yellow)
            freeze_mobs()

def input(key):
    global game_won, win_label, coins_collected, hint_ui

    player.input(key)

    if key == 'r':
        player.reset_to(spawn_point)
        game_won = False
        coins_collected = 0
        coin_ui.text = f"Coins: {coins_collected}/{COINS_TO_WIN}"

        if win_label:
            destroy(win_label)
            win_label = None

        if hint_ui:
            destroy(hint_ui)
            hint_ui = None

        for c in coins[:]:
            if hasattr(c, 'light') and c.light:
                destroy(c.light)
            destroy(c)
            coins.remove(c)

app.run()
