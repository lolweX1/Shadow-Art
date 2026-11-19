"""Global configuration constants and physics tuning parameters for Shadow Architect."""

from panda3d.core import BitMask32, Vec3

# Camera visibility bitmasks
SHADOW_CASTER_MASK = BitMask32.bit(1)
WALL_CAM_MASK = BitMask32.bit(2)

# World geometry & staging corner coordinates
WALL_Y = 15.0
CORNER_CENTER = Vec3(-19.0, -12.5, 0.0)
CORNER_LIGHT_POS = Vec3(-19.0, -12.5, 13.0)

# Offscreen 2D capture camera settings (aligned perpendicular to the Y=15 wall)
CAPTURE_CAM_POS = Vec3(0.0, -6.0, 12.5)
CAPTURE_CAM_LOOK_AT = Vec3(0.0, 15.0, 12.5)
CAPTURE_CAM_HFOV = 90.0
# Distance from Y=-6 to Y=15 is 21.0; at 90 deg HFOV, half-width at wall is 21.0 * tan(45 deg)
CAPTURE_HALF_WIDTH = 21.0

# 3D camera & object manipulation tuning
DEFAULT_CAM_POS_3D = Vec3(0.0, -18.0, 6.5)
DEFAULT_CAM_LOOK_AT_3D = Vec3(-2.0, 4.0, 4.5)
MOVE_SPEED_3D = 11.0
MOUSE_SENSITIVITY = 0.15
GRAB_SPRING_GAIN = 15.0
RAYCAST_MAX_DIST = 100.0

# 2D live texture buffer & pixel-collision physics tuning
WALL_BUF_HEIGHT = 360
BRIGHTNESS_THRESHOLD = 0.55
PLAYER_HALF_EXTENT = 0.035
GRAVITY_2D = 4.2
JUMP_SPEED_2D = 1.45
MOVE_SPEED_2D = 0.85
PHYSICS_SUBSTEPS = 4
MAX_STEP_HEIGHT = 0.025
GOAL_TRIGGER_RADIUS = 0.085
PIT_RESPAWN_Z = -0.97