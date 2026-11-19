"""Level configurations and 3D-wall-to-2D-canvas coordinate conversion."""

from panda3d.core import Vec3
from config import CAPTURE_CAM_LOOK_AT, CAPTURE_HALF_WIDTH


def world_wall_to_2d(world_x, world_z, aspect_ratio):
    """Project a 3D point on the Y=15 wall plane into normalized aspect2d coordinates.

    Args:
        world_x (float): Horizontal X coordinate on the Y=15 back wall.
        world_z (float): Vertical Z coordinate on the Y=15 back wall.
        aspect_ratio (float): Current window width-to-height aspect ratio.

    Returns:
        Vec3: Position (x, 0, z) in Panda3D's aspect2d coordinate space.
    """
    x_2d = (world_x / CAPTURE_HALF_WIDTH) * aspect_ratio
    z_2d = ((world_z - CAPTURE_CAM_LOOK_AT.getZ()) / CAPTURE_HALF_WIDTH) * aspect_ratio
    return Vec3(x_2d, 0.0, z_2d)


# Each level dictionary defines:
#   name (str): Display title on the level-select screen and HUD.
#   hint (str): Gameplay tip shown in 3D staging mode.
#   light_pos (Vec3): World position of the directional shadow-caster rig.
#   light_look_at (Vec3): Target point determining the parallel shadow projection vector.
#   player_wall_start (tuple[float, float]): (world_x, world_z) spawn on the Y=15 wall.
#   goal_wall_pos (tuple[float, float]): (world_x, world_z) checkpoint on the Y=15 wall.
#   fixed (list[dict]): Static architecture shapes (mass=0).
#   rotating (list[dict], optional): Motorized kinematic turntables.
#   movable (list[dict]): Dynamic physics shapes spawned in the lit staging corner.
LEVELS = [
    {
        "name": "1: The Bridge Gap",
        "hint": "Grab shapes from the lit left corner and bridge the chasm between the cliffs.",
        "light_pos": Vec3(0.0, -2.0, 10.0),
        "light_look_at": Vec3(0.0, 15.0, 10.0),
        "player_wall_start": (-10.5, 8.2),
        "goal_wall_pos": (10.5, 7.2),
        "fixed": [
            {"type": "box", "pos": Vec3(-10.0, 9.0, 3.0), "scale": Vec3(3.2, 2.0, 3.0)},
            {"type": "box", "pos": Vec3(10.0, 9.0, 3.0), "scale": Vec3(3.2, 2.0, 3.0)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(4.2, 0.8, 0.35)},
            {"type": "box", "pos": Vec3(-21.2, -12.2, 1.25), "scale": Vec3(1.2, 1.2, 1.2)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 0.4), "scale": Vec3(2.2, 0.8, 0.35)},
        ],
    },
    {
        "name": "2: Angled Sun",
        "hint": "Upper-left light stretches shadows diagonally. Bring corner shapes to ramp the wall.",
        "light_pos": Vec3(-9.0, -2.0, 15.0),
        "light_look_at": Vec3(0.0, 15.0, 9.0),
        "player_wall_start": (-10.5, 5.5),
        "goal_wall_pos": (10.0, 7.5),
        "fixed": [
            {"type": "box", "pos": Vec3(-11.0, 11.0, 2.2), "scale": Vec3(3.0, 2.0, 2.2)},
            {"type": "box", "pos": Vec3(-1.5, 11.0, 5.8), "scale": Vec3(0.8, 2.0, 5.8)},
            {"type": "box", "pos": Vec3(8.5, 11.0, 3.5), "scale": Vec3(3.2, 2.0, 3.5)},
        ],
        "movable": [
            {"type": "wedge", "pos": Vec3(-21.2, -12.2, 1.45), "scale": Vec3(2.0, 1.0, 1.4)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 1.65), "scale": Vec3(1.5, 1.2, 1.6)},
            {"type": "sphere", "pos": Vec3(-19.0, -9.2, 1.35), "radius": 1.3},
        ],
    },
    {
        "name": "3: Rising Shadows",
        "hint": "Low light projects floating shadows upward. Build stepping stones from the corner.",
        "light_pos": Vec3(6.0, -3.0, 3.0),
        "light_look_at": Vec3(-1.0, 15.0, 11.0),
        "player_wall_start": (-9.5, 7.2),
        "goal_wall_pos": (11.2, 9.8),
        "fixed": [
            {"type": "box", "pos": Vec3(-8.5, 11.5, 1.5), "scale": Vec3(2.8, 1.8, 1.5)},
            {"type": "box", "pos": Vec3(1.5, 11.5, 3.5), "scale": Vec3(1.0, 1.5, 1.0)},
            {"type": "box", "pos": Vec3(12.5, 11.5, 4.8), "scale": Vec3(2.8, 1.8, 1.5)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(3.4, 0.8, 0.35)},
            {"type": "sphere", "pos": Vec3(-21.2, -12.2, 1.35), "radius": 1.3},
            {"type": "sphere", "pos": Vec3(-16.5, -12.2, 1.25), "radius": 1.2},
            {"type": "box", "pos": Vec3(-19.0, -9.2, 1.25), "scale": Vec3(1.2, 1.2, 1.2)},
        ],
    },
    {
        "name": "4: Under Overhang",
        "hint": "High-right light casts steep shadows. Use corner wedges & blocks below the overhang.",
        "light_pos": Vec3(10.0, -2.0, 15.0),
        "light_look_at": Vec3(-2.0, 15.0, 8.0),
        "player_wall_start": (-10.5, 5.2),
        "goal_wall_pos": (9.5, 8.2),
        "fixed": [
            {"type": "box", "pos": Vec3(-8.5, 11.5, 2.0), "scale": Vec3(3.0, 1.8, 2.0)},
            {"type": "box", "pos": Vec3(1.5, 11.5, 11.2), "scale": Vec3(3.6, 1.8, 1.2)},
            {"type": "box", "pos": Vec3(11.5, 11.5, 3.8), "scale": Vec3(3.0, 1.8, 3.8)},
        ],
        "movable": [
            {"type": "wedge", "pos": Vec3(-21.2, -12.2, 1.35), "scale": Vec3(2.0, 1.0, 1.3)},
            {"type": "wedge", "pos": Vec3(-16.5, -12.2, 1.35), "scale": Vec3(2.0, 1.0, 1.3)},
            {"type": "box", "pos": Vec3(-21.2, -9.2, 1.75), "scale": Vec3(1.1, 1.1, 1.7)},
            {"type": "sphere", "pos": Vec3(-16.5, -9.2, 1.15), "radius": 1.1},
        ],
    },
    {
        "name": "5: Twin Towers",
        "hint": "Two towering pillars guard the valley. Stack corner ramps and blocks to scale both.",
        "light_pos": Vec3(0.0, -2.0, 12.0),
        "light_look_at": Vec3(0.0, 15.0, 12.0),
        "player_wall_start": (-11.0, 4.8),
        "goal_wall_pos": (11.0, 4.8),
        "fixed": [
            {"type": "box", "pos": Vec3(-11.0, 10.0, 1.5), "scale": Vec3(2.5, 2.0, 1.5)},
            {"type": "box", "pos": Vec3(-3.8, 10.0, 4.8), "scale": Vec3(0.9, 2.0, 4.8)},
            {"type": "box", "pos": Vec3(3.8, 10.0, 5.5), "scale": Vec3(0.9, 2.0, 5.5)},
            {"type": "box", "pos": Vec3(11.0, 10.0, 1.5), "scale": Vec3(2.5, 2.0, 1.5)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(3.4, 0.9, 0.35)},
            {"type": "wedge", "pos": Vec3(-21.2, -12.2, 1.45), "scale": Vec3(2.0, 1.0, 1.4)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 1.85), "scale": Vec3(1.2, 1.2, 1.8)},
            {"type": "sphere", "pos": Vec3(-19.0, -9.2, 1.25), "radius": 1.2},
        ],
    },
    {
        "name": "6: Grazing Spotlight",
        "hint": "Side-grazing light stretches shadows wide. Build a staircase from the corner.",
        "light_pos": Vec3(-13.0, -1.0, 9.0),
        "light_look_at": Vec3(2.0, 15.0, 9.0),
        "player_wall_start": (-11.0, 6.5),
        "goal_wall_pos": (11.0, 11.5),
        "fixed": [
            {"type": "box", "pos": Vec3(-12.5, 11.0, 2.2), "scale": Vec3(2.8, 1.8, 2.2)},
            {"type": "box", "pos": Vec3(7.5, 11.0, 5.0), "scale": Vec3(2.8, 1.8, 5.0)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-21.2, -12.2, 1.55), "scale": Vec3(1.4, 1.4, 1.5)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 2.25), "scale": Vec3(1.4, 1.4, 2.2)},
            {"type": "wedge", "pos": Vec3(-19.0, -9.2, 1.65), "scale": Vec3(2.2, 1.2, 1.6)},
        ],
    },
    {
        "name": "7: Sky Archipelago",
        "hint": "Three sky islands over a deep abyss. Use the corner planks to connect all three.",
        "light_pos": Vec3(0.0, -3.0, 14.0),
        "light_look_at": Vec3(0.0, 15.0, 10.0),
        "player_wall_start": (-11.5, 10.2),
        "goal_wall_pos": (11.5, 10.2),
        "fixed": [
            {"type": "box", "pos": Vec3(-11.5, 11.0, 8.0), "scale": Vec3(2.0, 1.8, 0.8)},
            {"type": "box", "pos": Vec3(0.0, 11.0, 6.6), "scale": Vec3(1.2, 1.8, 0.8)},
            {"type": "box", "pos": Vec3(11.5, 11.0, 8.0), "scale": Vec3(2.0, 1.8, 0.8)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(3.8, 0.9, 0.35)},
            {"type": "box", "pos": Vec3(-21.2, -12.2, 1.45), "scale": Vec3(1.3, 1.3, 1.4)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 1.45), "scale": Vec3(1.3, 1.3, 1.4)},
            {"type": "box", "pos": Vec3(-19.0, -9.2, 0.4), "scale": Vec3(3.8, 0.9, 0.35)},
        ],
    },
    {
        "name": "8: The Grand Ascent",
        "hint": "Upward diagonal light projects ascending ledges. Combine all corner shapes to climb.",
        "light_pos": Vec3(-7.0, -3.0, 4.0),
        "light_look_at": Vec3(2.0, 15.0, 11.0),
        "player_wall_start": (-10.5, 7.6),
        "goal_wall_pos": (9.5, 13.8),
        "fixed": [
            {"type": "box", "pos": Vec3(-11.5, 11.5, 1.8), "scale": Vec3(2.8, 1.8, 1.8)},
            {"type": "box", "pos": Vec3(-2.0, 11.5, 5.2), "scale": Vec3(2.2, 1.8, 1.0)},
            {"type": "box", "pos": Vec3(7.5, 11.5, 9.0), "scale": Vec3(3.2, 1.8, 1.2)},
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(3.2, 0.9, 0.35)},
            {"type": "wedge", "pos": Vec3(-21.2, -12.2, 1.45), "scale": Vec3(2.1, 1.1, 1.4)},
            {"type": "box", "pos": Vec3(-16.5, -12.2, 1.55), "scale": Vec3(1.3, 1.3, 1.5)},
            {"type": "sphere", "pos": Vec3(-19.0, -9.2, 1.35), "radius": 1.3},
        ],
    },
    {
        "name": "9: Rotating Turntable",
        "hint": "Place corner blocks & wedges onto the spinning plate! Ride their moving shadows in 2D.",
        "light_pos": Vec3(0.0, -3.0, 11.0),
        "light_look_at": Vec3(0.0, 15.0, 9.0),
        "player_wall_start": (-11.0, 7.6),
        "goal_wall_pos": (11.0, 9.6),
        "fixed": [
            {"type": "box", "pos": Vec3(-11.0, 10.5, 3.2), "scale": Vec3(2.6, 1.8, 3.2)},
            {"type": "box", "pos": Vec3(11.0, 10.5, 4.2), "scale": Vec3(2.6, 1.8, 4.2)},
        ],
        "rotating": [
            {
                "pos": Vec3(0.0, 8.0, 3.6),
                "scale": Vec3(4.6, 4.6, 0.35),
                "speed": 38.0,
            },
        ],
        "movable": [
            {"type": "box", "pos": Vec3(-21.2, -12.2, 1.85), "scale": Vec3(1.3, 1.3, 1.8)},
            {"type": "wedge", "pos": Vec3(-16.5, -12.2, 1.45), "scale": Vec3(2.0, 1.1, 1.4)},
            {"type": "box", "pos": Vec3(-19.0, -15.5, 0.4), "scale": Vec3(3.4, 0.9, 0.35)},
            {"type": "box", "pos": Vec3(-19.0, -9.2, 1.25), "scale": Vec3(1.2, 1.2, 1.2)},
        ],
    },
]