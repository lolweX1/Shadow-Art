import os
import subprocess
from direct.showbase.ShowBase import ShowBase
from direct.gui.DirectGui import DirectButton, DirectFrame, OnscreenText
from panda3d.core import (
    Vec3,
    Vec4,
    BitMask32,
    NodePath,
    PandaNode,
    DirectionalLight,
    Spotlight,
    CardMaker,
    WindowProperties,
    AmbientLight,
    TextNode,
    PNMImage,
    LineSegs,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
)
from panda3d.bullet import (
    BulletWorld,
    BulletPlaneShape,
    BulletBoxShape,
    BulletSphereShape,
    BulletConvexHullShape,
    BulletRigidBodyNode,
)

base: ShowBase

SHADOW_CASTER_MASK = BitMask32.bit(1)
CORNER_CENTER = Vec3(-19.0, -12.5, 0.0)


def make_box_node(name, hx, hy, hz, color=(0.7, 0.7, 0.7, 1.0)):
    """Creates a closed, outward-facing 3D box mesh for reliable shadow casting."""
    vformat = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, vformat, Geom.UHStatic)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)

    faces = [
        ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
        ((0, 1, 0), [(hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz)]),
        ((1, 0, 0), [(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)]),
        ((-1, 0, 0), [(-hx, hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz)]),
        ((0, 0, 1), [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
        ((0, 0, -1), [(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
    ]

    idx = 0
    for n, verts in faces:
        for v in verts:
            vertex.addData3(*v)
            normal.addData3(*n)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode(name)
    node.addGeom(geom)
    np = NodePath(node)
    np.setColor(*color)
    np.setTwoSided(True)
    return np


def make_wedge_node(name, hx, hy, hz, color=(0.65, 0.65, 0.65, 1.0)):
    """Creates a closed 3D wedge/ramp sloping up from -X to +X."""
    vformat = GeomVertexFormat.getV3n3()
    vdata = GeomVertexData(name, vformat, Geom.UHStatic)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    tris = GeomTriangles(Geom.UHStatic)

    blf = (-hx, -hy, -hz)
    brf = (hx, -hy, -hz)
    trf = (hx, -hy, hz)
    blb = (-hx, hy, -hz)
    brb = (hx, hy, -hz)
    trb = (hx, hy, hz)

    idx = 0

    def add_quad(n, v0, v1, v2, v3):
        nonlocal idx
        for v in (v0, v1, v2, v3):
            vertex.addData3(*v)
            normal.addData3(*n)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    def add_tri(n, v0, v1, v2):
        nonlocal idx
        for v in (v0, v1, v2):
            vertex.addData3(*v)
            normal.addData3(*n)
        tris.addVertices(idx, idx + 1, idx + 2)
        idx += 3

    slope_n = Vec3(-hz, 0, hx)
    slope_n.normalize()
    add_quad((slope_n.x, slope_n.y, slope_n.z), blf, trf, trb, blb)
    add_quad((0, 0, -1), blb, brb, brf, blf)
    add_quad((1, 0, 0), brf, brb, trb, trf)
    add_tri((0, -1, 0), blf, brf, trf)
    add_tri((0, 1, 0), brb, blb, trb)

    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode(name)
    node.addGeom(geom)
    np = NodePath(node)
    np.setColor(*color)
    np.setTwoSided(True)
    return np


LEVELS = [
    {
        "name": "Level 1: The Bridge Gap",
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
        "name": "Level 2: Angled Sun",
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
        "name": "Level 3: Rising Shadows",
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
        "name": "Level 4: Under the Overhang",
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
        "name": "Level 5: Twin Towers",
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
        "name": "Level 6: Grazing Spotlight",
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
        "name": "Level 7: Floating Archipelago",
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
        "name": "Level 8: The Grand Ascent",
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
]


class LevelApp(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        self.render.setShaderAuto()
        self.setBackgroundColor(0.05, 0.05, 0.05)

        self.game_mode = "MENU"
        self.current_level_idx = 0

        # 1. Physics Setup
        self.world = BulletWorld()
        self.world.setGravity(Vec3(0, 0, -9.81))

        self.disableMouse()
        self.camera.setPos(0, -18, 6.5)
        self.camera.lookAt(-4, 4, 4.5)

        self.cam_heading = 0.0
        self.cam_pitch = 0.0
        self.move_speed = 11.0
        self.mouse_sensitivity = 0.15

        self.map_scene = NodePath(PandaNode("level"))
        self.map_scene.reparentTo(self.render)

        self.level_objects_np = self.map_scene.attachNewNode("level_objects")
        self.level_rigid_bodies = []

        self.target_holder = self.camera.attachNewNode("target_holder")
        self.held_node = None
        self.held_distance = 0.0
        self.mouse_locked = False

        self.key_map = {
            "forward": False,
            "backward": False,
            "left": False,
            "right": False,
            "jump": False,
        }
        self.bind_keys()

        self.ray_line_node = None

        # 2. Permanent 3D Ground
        ground_shape = BulletPlaneShape(Vec3(0, 0, 1), 0)
        ground_node = BulletRigidBodyNode("Ground")
        ground_node.addShape(ground_shape)
        ground_np = self.map_scene.attachNewNode(ground_node)
        ground_np.setPos(0, 0, 0)
        self.world.attachRigidBody(ground_node)

        cm_ground = CardMaker("ground_vis")
        cm_ground.setFrame(-35, 35, -35, 35)
        ground_vis = ground_np.attachNewNode(cm_ground.generate())
        ground_vis.setP(-90)
        ground_vis.setColor(0.18, 0.18, 0.18, 1)
        ground_vis.hide(SHADOW_CASTER_MASK)

        # Corner Staging Pad (marks the movable-shape supply corner away from the screen)
        cm_pad = CardMaker("corner_pad")
        cm_pad.setFrame(-5.5, 5.5, -5.0, 5.0)
        corner_pad = self.map_scene.attachNewNode(cm_pad.generate())
        corner_pad.setPos(CORNER_CENTER.getX(), CORNER_CENTER.getY(), 0.02)
        corner_pad.setP(-90)
        corner_pad.setColor(0.28, 0.30, 0.34, 1.0)
        corner_pad.hide(SHADOW_CASTER_MASK)

        # 3. Large White Back Wall (Screen)
        cm_wall = CardMaker("white_wall")
        cm_wall.setFrame(-35, 35, -5, 35)
        self.wall_vis = self.map_scene.attachNewNode(cm_wall.generate())
        self.wall_vis.setPos(0, 15, 0)
        self.wall_vis.setColor(1, 1, 1, 1)
        self.wall_vis.hide(SHADOW_CASTER_MASK)

        # 4. Main Shadow-Casting Light & Visual Beacon
        self.shadow_light = DirectionalLight("uniform_wall_light")
        self.shadow_light.setColor(Vec4(1.2, 1.2, 1.2, 1.0))
        self.shadow_light.setCameraMask(SHADOW_CASTER_MASK)
        lens = self.shadow_light.getLens()
        lens.setFilmSize(50, 40)
        lens.setNearFar(1.0, 60.0)
        self.shadow_light.setShadowCaster(True, 2048, 2048)

        self.shadow_np = self.map_scene.attachNewNode(self.shadow_light)
        self.map_scene.setLight(self.shadow_np)

        # Visible yellow sphere + beam showing main wall-light position & angle
        self.light_beacon = self.loader.loadModel("models/smiley")
        self.light_beacon.setScale(0.45)
        self.light_beacon.setColorScale(1.0, 0.9, 0.2, 1.0)
        self.light_beacon.setLightOff()
        self.light_beacon.hide(SHADOW_CASTER_MASK)
        self.light_beacon.reparentTo(self.map_scene)
        self.light_beam_node = None

        # 5. Overhead Corner Spotlight Shining Down on the Movable Shapes Corner
        corner_light_pos = Vec3(CORNER_CENTER.getX(), CORNER_CENTER.getY(), 13.0)
        self.corner_spot = Spotlight("corner_spot_light")
        self.corner_spot.setColor(Vec4(1.5, 1.45, 1.3, 1.0))
        self.corner_spot.setExponent(10.0)
        self.corner_spot.setAttenuation(Vec3(1.0, 0.015, 0.001))
        spot_lens = self.corner_spot.getLens()
        spot_lens.setFov(68)
        spot_lens.setNearFar(1.0, 30.0)

        self.corner_spot_np = self.map_scene.attachNewNode(self.corner_spot)
        self.corner_spot_np.setPos(corner_light_pos)
        self.corner_spot_np.lookAt(CORNER_CENTER)
        self.map_scene.setLight(self.corner_spot_np)

        # Overhead lamp fixture + light cone rays above the corner
        self.corner_lamp_vis = self.map_scene.attachNewNode("corner_lamp_vis")
        self.corner_lamp_vis.hide(SHADOW_CASTER_MASK)

        lamp_hood = make_box_node("lamp_hood", 0.7, 0.7, 0.25, color=(0.25, 0.25, 0.28, 1.0))
        lamp_hood.setPos(corner_light_pos + Vec3(0, 0, 0.35))
        lamp_hood.reparentTo(self.corner_lamp_vis)

        lamp_bulb = self.loader.loadModel("models/smiley")
        lamp_bulb.setScale(0.35)
        lamp_bulb.setColorScale(1.0, 0.95, 0.65, 1.0)
        lamp_bulb.setLightOff()
        lamp_bulb.setPos(corner_light_pos)
        lamp_bulb.reparentTo(self.corner_lamp_vis)

        cone = LineSegs("corner_light_cone")
        cone.setColor(1.0, 0.95, 0.6, 0.45)
        cone.setThickness(1.5)
        for ox, oy in [(-4.5, -4.0), (4.5, -4.0), (4.5, 4.0), (-4.5, 4.0)]:
            cone.moveTo(corner_light_pos)
            cone.drawTo(CORNER_CENTER + Vec3(ox, oy, 0.05))
        self.corner_lamp_vis.attachNewNode(cone.create()).setLightOff()

        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.06, 0.06, 0.06, 1.0))
        self.map_scene.setLight(self.map_scene.attachNewNode(ambient))

        # 6. UI Elements
        self.menu_frame = None
        self.hud_3d_text = None
        self.start_btn = None
        self.menu_btn_3d = None
        self.hud_2d_text = None
        self.win_ui_nodes = []

        # 7. 2D Canvas & Physics State
        self.pnm_image = None
        self.bg_canvas = None
        self.player_2d = None
        self.checkpoint_2d = None

        self.player_ext = 0.035
        self.player_start_2d = Vec3(-0.75, 0, 0.6)
        self.player_pos_2d = Vec3(-0.75, 0, 0.6)
        self.player_vel_y = 0.0
        self.gravity_2d = 4.2
        self.jump_speed = 1.45
        self.speed_2d = 0.85
        self.is_grounded = False
        self.checkpoint_pos_2d = Vec3(0.75, 0, -0.25)
        self.level_completed = False

        self.saved_cam_pos = self.camera.getPos()
        self.saved_cam_hpr = self.camera.getHpr()
        self.saved_cam_fov = self.cam.node().getLens().getHfov()

        # Load Level 1 behind the Play Screen and open Menu
        self.build_level_geometry(0)
        self.show_play_screen()

        self.taskMgr.add(self.update_physics, "update_physics")
        self.taskMgr.add(self.fps_camera_update, "fps_camera_update")
        self.taskMgr.add(self.update_2d_player, "update_2d_player")
        self.taskMgr.add(self.update_ray_visualizer, "update_ray_visualizer")

    def convert_blend_to_glb(self, blend_path, glb_path):
        if not os.path.exists(glb_path) and os.path.exists(blend_path):
            os.makedirs(os.path.dirname(glb_path), exist_ok=True)
            cmd = [
                "blender",
                "-b",
                blend_path,
                "--python-expr",
                f"import bpy; bpy.ops.export_scene.gltf(filepath='{glb_path}')",
            ]
            try:
                subprocess.run(cmd, check=True)
            except Exception:
                pass

    def lock_mouse(self):
        props = WindowProperties()
        props.setCursorHidden(True)
        props.setMouseMode(WindowProperties.M_relative)
        self.win.requestProperties(props)
        self.mouse_locked = True

    def unlock_mouse(self):
        props = WindowProperties()
        props.setCursorHidden(False)
        props.setMouseMode(WindowProperties.M_absolute)
        self.win.requestProperties(props)
        self.mouse_locked = False

    def bind_keys(self):
        events = [
            ("arrow_up", "forward", True),
            ("arrow_up-up", "forward", False),
            ("w", "forward", True),
            ("w-up", "forward", False),
            ("arrow_down", "backward", True),
            ("arrow_down-up", "backward", False),
            ("s", "backward", True),
            ("s-up", "backward", False),
            ("arrow_left", "left", True),
            ("arrow_left-up", "left", False),
            ("a", "left", True),
            ("a-up", "left", False),
            ("arrow_right", "right", True),
            ("arrow_right-up", "right", False),
            ("d", "right", True),
            ("d-up", "right", False),
            ("space", "jump", True),
            ("space-up", "jump", False),
        ]
        for event, key, state in events:
            self.accept(event, self.set_key, [key, state])

        self.accept("mouse1", self.on_left_click)
        self.accept("mouse1-up", self.on_left_release)
        self.accept("escape", self.unlock_mouse)
        self.accept("e", self.start_level)
        self.accept("r", self.exit_2d_level)
        self.accept("m", self.show_play_screen)

    def set_key(self, key, state):
        self.key_map[key] = state

    # --- UI & LEVEL MANAGEMENT ---
    def clear_all_ui(self):
        if self.menu_frame:
            self.menu_frame.destroy()
            self.menu_frame = None
        if self.hud_3d_text:
            self.hud_3d_text.destroy()
            self.hud_3d_text = None
        if self.start_btn:
            self.start_btn.destroy()
            self.start_btn = None
        if self.menu_btn_3d:
            self.menu_btn_3d.destroy()
            self.menu_btn_3d = None
        if self.hud_2d_text:
            self.hud_2d_text.destroy()
            self.hud_2d_text = None
        for node in self.win_ui_nodes:
            node.destroy()
        self.win_ui_nodes.clear()

    def clear_2d_scene(self):
        if self.bg_canvas:
            self.bg_canvas.removeNode()
            self.bg_canvas = None
        if self.player_2d:
            self.player_2d.removeNode()
            self.player_2d = None
        if self.checkpoint_2d:
            self.checkpoint_2d.removeNode()
            self.checkpoint_2d = None

    def show_play_screen(self):
        """Displays the main Play Screen and 2-column Level Select overlay."""
        self.held_node = None
        self.clear_2d_scene()
        self.clear_all_ui()

        if self.ray_line_node:
            self.ray_line_node.removeNode()
            self.ray_line_node = None

        self.map_scene.show()
        self.camera.setPos(0, -18, 6.5)
        self.camera.lookAt(-4, 4, 4.5)
        self.unlock_mouse()
        self.game_mode = "MENU"

        self.menu_frame = DirectFrame(
            frameColor=(0.04, 0.04, 0.07, 0.88),
            frameSize=(-1.15, 1.15, -0.82, 0.82),
            pos=(0, 0, 0),
        )

        OnscreenText(
            parent=self.menu_frame,
            text="SHADOW ARCHITECT",
            pos=(0, 0.58),
            scale=0.11,
            fg=(1.0, 0.95, 0.4, 1.0),
            align=TextNode.ACenter,
        )

        OnscreenText(
            parent=self.menu_frame,
            text="Fetch shapes from the lit corner, place them in front of the wall, and press E!",
            pos=(0, 0.44),
            scale=0.044,
            fg=(0.85, 0.85, 0.9, 1.0),
            align=TextNode.ACenter,
        )

        DirectButton(
            parent=self.menu_frame,
            text="PLAY",
            scale=0.095,
            pos=(0, 0, 0.24),
            frameColor=(0.15, 0.65, 0.25, 1.0),
            text_fg=(1, 1, 1, 1),
            command=self.select_level,
            extraArgs=[0],
        )

        OnscreenText(
            parent=self.menu_frame,
            text="SELECT LEVEL",
            pos=(0, 0.05),
            scale=0.048,
            fg=(0.75, 0.8, 0.95, 1.0),
            align=TextNode.ACenter,
        )

        for idx, lvl in enumerate(LEVELS):
            col = idx % 2
            row = idx // 2
            x_pos = -0.52 if col == 0 else 0.52
            y_pos = -0.07 - row * 0.13
            DirectButton(
                parent=self.menu_frame,
                text=lvl["name"],
                scale=0.048,
                pos=(x_pos, 0, y_pos),
                frameColor=(0.2, 0.25, 0.35, 1.0),
                text_fg=(1, 1, 1, 1),
                command=self.select_level,
                extraArgs=[idx],
            )

        OnscreenText(
            parent=self.menu_frame,
            text="3D: WASD Move | Mouse Look | Hold Left-Click to Move Shapes | E: Start 2D\n"
            "2D: A/D Move | Space Jump | R: Return to 3D | M: Menu",
            pos=(0, -0.73),
            scale=0.036,
            fg=(0.7, 0.7, 0.75, 1.0),
            align=TextNode.ACenter,
        )

    def select_level(self, level_idx):
        self.current_level_idx = level_idx % len(LEVELS)
        self.clear_2d_scene()
        self.clear_all_ui()
        self.build_level_geometry(self.current_level_idx)
        self.enter_3d_mode()

    def build_level_geometry(self, level_idx):
        """Clears previous level bodies and spawns fixed & movable shapes + light for level_idx."""
        self.held_node = None
        for rb in self.level_rigid_bodies:
            self.world.removeRigidBody(rb)
        self.level_rigid_bodies.clear()

        self.level_objects_np.removeNode()
        self.level_objects_np = self.map_scene.attachNewNode("level_objects")

        lvl = LEVELS[level_idx]

        # Configure main shadow-casting light position & direction for this level
        l_pos = lvl["light_pos"]
        l_look = lvl["light_look_at"]
        self.shadow_np.setPos(l_pos)
        self.shadow_np.lookAt(l_look)
        self.light_beacon.setPos(l_pos)

        if self.light_beam_node:
            self.light_beam_node.removeNode()
            self.light_beam_node = None

        beam = LineSegs("light_beam")
        beam.setColor(1.0, 0.9, 0.2, 0.65)
        beam.setThickness(2.0)
        beam.moveTo(l_pos)
        beam.drawTo(l_look)
        self.light_beam_node = self.map_scene.attachNewNode(beam.create())
        self.light_beam_node.setLightOff()
        self.light_beam_node.hide(SHADOW_CASTER_MASK)

        # Spawn Fixed Shapes near the wall (mass = 0)
        for i, item in enumerate(lvl["fixed"]):
            self._spawn_shape(
                name=f"fixed_{i}",
                spec=item,
                mass=0.0,
                color=(0.35, 0.38, 0.42, 1.0),
            )

        # Spawn Movable Shapes in the lit corner away from the screen (mass > 0)
        for i, item in enumerate(lvl["movable"]):
            self._spawn_shape(
                name=f"movable_{i}",
                spec=item,
                mass=1.2,
                color=(0.82, 0.78, 0.70, 1.0),
            )

    def _spawn_shape(self, name, spec, mass, color):
        stype = spec["type"]
        pos = spec["pos"]

        node = BulletRigidBodyNode(name)
        node.setMass(mass)

        if stype == "box":
            s = spec["scale"]
            node.addShape(BulletBoxShape(s))
            vis = make_box_node(f"{name}_vis", s.getX(), s.getY(), s.getZ(), color=color)
        elif stype == "wedge":
            s = spec["scale"]
            hx, hy, hz = s.getX(), s.getY(), s.getZ()
            hull = BulletConvexHullShape()
            for pt in [
                Vec3(-hx, -hy, -hz),
                Vec3(hx, -hy, -hz),
                Vec3(hx, -hy, hz),
                Vec3(-hx, hy, -hz),
                Vec3(hx, hy, -hz),
                Vec3(hx, hy, hz),
            ]:
                hull.addPoint(pt)
            node.addShape(hull)
            vis = make_wedge_node(f"{name}_vis", hx, hy, hz, color=color)
        elif stype == "sphere":
            r = spec["radius"]
            node.addShape(BulletSphereShape(r))
            vis = self.loader.loadModel("models/smiley")
            vis.setScale(r)
            vis.setColorScale(*color)
        else:
            return

        np = self.level_objects_np.attachNewNode(node)
        np.setPos(pos)
        vis.reparentTo(np)
        self.world.attachRigidBody(node)
        self.level_rigid_bodies.append(node)

    def enter_3d_mode(self):
        self.clear_all_ui()
        self.map_scene.show()
        self.light_beacon.show()
        self.corner_lamp_vis.show()
        if self.light_beam_node:
            self.light_beam_node.show()

        self.cam.node().getLens().setFov(90)
        self.camera.setPos(0, -18, 6.5)
        self.camera.lookAt(-4, 4, 4.5)
        self.cam_heading = self.camera.getH()
        self.cam_pitch = self.camera.getP()

        self.game_mode = "3D"
        self.lock_mouse()

        lvl = LEVELS[self.current_level_idx]
        aspect = self.getAspectRatio()

        self.hud_3d_text = OnscreenText(
            text=f"{lvl['name']} ({self.current_level_idx + 1}/{len(LEVELS)})\n"
            f"{lvl['hint']}\n"
            f"[E] Cast Shadows & Play 2D  |  [M] Menu  |  [Esc] Unlock Cursor",
            pos=(-aspect + 0.05, 0.92),
            scale=0.044,
            fg=(1, 1, 1, 1),
            align=TextNode.ALeft,
        )

        self.start_btn = DirectButton(
            text="Start Level (E)",
            scale=0.075,
            pos=(0, 0, -0.88),
            command=self.start_level,
        )

        self.menu_btn_3d = DirectButton(
            text="Menu (M)",
            scale=0.06,
            pos=(aspect - 0.22, 0, 0.9),
            command=self.show_play_screen,
        )

    def world_wall_to_2d(self, world_x, world_z):
        """Maps a 3D coordinate on the Y=15 wall plane to aspect2d coordinates."""
        aspect = self.getAspectRatio()
        x_2d = (world_x / 21.0) * aspect
        z_2d = ((world_z - 12.5) / 21.0) * aspect
        return Vec3(x_2d, 0, z_2d)

    # --- 2D LEVEL GENERATOR & CAMERA SCAN ---
    def start_level(self):
        if self.game_mode != "3D":
            return

        if self.ray_line_node:
            self.ray_line_node.removeNode()
            self.ray_line_node = None

        if self.hud_3d_text:
            self.hud_3d_text.hide()
        if self.start_btn:
            self.start_btn.hide()
        if self.menu_btn_3d:
            self.menu_btn_3d.hide()
        self.light_beacon.hide()
        self.corner_lamp_vis.hide()
        if self.light_beam_node:
            self.light_beam_node.hide()

        self.saved_cam_pos = self.camera.getPos()
        self.saved_cam_hpr = self.camera.getHpr()
        self.saved_cam_fov = self.cam.node().getLens().getHfov()

        self.cam.node().getLens().setFov(90)
        self.camera.setPos(0, -6, 12.5)
        self.camera.lookAt(0, 15, 12.5)
        self.graphicsEngine.renderFrame()
        self.graphicsEngine.renderFrame()

        tex = base.win.getScreenshot()
        if not tex:
            self.enter_3d_mode()
            return

        self.pnm_image = PNMImage()
        tex.store(self.pnm_image)

        self.map_scene.hide()
        self.clear_all_ui()

        self.unlock_mouse()
        self.game_mode = "2D"
        self.level_completed = False
        self.player_vel_y = 0.0
        self.is_grounded = False

        aspect = self.getAspectRatio()
        cm_bg = CardMaker("bg_canvas")
        cm_bg.setFrame(-aspect, aspect, -1.0, 1.0)
        self.bg_canvas = aspect2d.attachNewNode(cm_bg.generate())
        self.bg_canvas.setTexture(tex)
        self.bg_canvas.setBin("background", 0)

        lvl = LEVELS[self.current_level_idx]
        self.player_start_2d = self.world_wall_to_2d(*lvl["player_wall_start"])
        self.player_pos_2d = Vec3(self.player_start_2d)
        self.checkpoint_pos_2d = self.world_wall_to_2d(*lvl["goal_wall_pos"])

        cm_chk = CardMaker("checkpoint")
        cm_chk.setFrame(-0.05, 0.05, -0.05, 0.05)
        self.checkpoint_2d = aspect2d.attachNewNode(cm_chk.generate())
        self.checkpoint_2d.setPos(self.checkpoint_pos_2d)
        self.checkpoint_2d.setColor(0.1, 0.9, 0.2, 1.0)
        self.checkpoint_2d.setBin("fixed", 10)

        ext = self.player_ext
        cm_player = CardMaker("player")
        cm_player.setFrame(-ext, ext, -ext, ext)
        self.player_2d = aspect2d.attachNewNode(cm_player.generate())
        self.player_2d.setPos(self.player_pos_2d)
        self.player_2d.setColor(0.1, 0.4, 1.0, 1.0)
        self.player_2d.setBin("fixed", 10)

        self.hud_2d_text = OnscreenText(
            text=f"{lvl['name']}  |  A/D: Move  |  Space: Jump  |  R: Edit in 3D  |  M: Menu",
            pos=(-aspect + 0.05, 0.92),
            scale=0.044,
            fg=(0.15, 0.15, 0.2, 1.0),
            align=TextNode.ALeft,
        )

    def exit_2d_level(self):
        if self.game_mode != "2D":
            return

        self.clear_2d_scene()
        self.clear_all_ui()

        self.cam.node().getLens().setFov(self.saved_cam_fov)
        self.camera.setPos(self.saved_cam_pos)
        self.camera.setHpr(self.saved_cam_hpr)

        self.map_scene.show()
        self.light_beacon.show()
        self.corner_lamp_vis.show()
        if self.light_beam_node:
            self.light_beam_node.show()

        self.game_mode = "3D"
        self.lock_mouse()

        lvl = LEVELS[self.current_level_idx]
        aspect = self.getAspectRatio()

        self.hud_3d_text = OnscreenText(
            text=f"{lvl['name']} ({self.current_level_idx + 1}/{len(LEVELS)})\n"
            f"{lvl['hint']}\n"
            f"[E] Cast Shadows & Play 2D  |  [M] Menu  |  [Esc] Unlock Cursor",
            pos=(-aspect + 0.05, 0.92),
            scale=0.044,
            fg=(1, 1, 1, 1),
            align=TextNode.ALeft,
        )

        self.start_btn = DirectButton(
            text="Start Level (E)",
            scale=0.075,
            pos=(0, 0, -0.88),
            command=self.start_level,
        )

        self.menu_btn_3d = DirectButton(
            text="Menu (M)",
            scale=0.06,
            pos=(aspect - 0.22, 0, 0.9),
            command=self.show_play_screen,
        )

    def show_level_complete_ui(self):
        panel = DirectFrame(
            frameColor=(0.05, 0.08, 0.06, 0.88),
            frameSize=(-0.75, 0.75, -0.45, 0.45),
            pos=(0, 0, 0),
        )
        self.win_ui_nodes.append(panel)

        is_last = self.current_level_idx >= len(LEVELS) - 1
        title_str = "ALL LEVELS COMPLETE!" if is_last else "LEVEL COMPLETE!"

        OnscreenText(
            parent=panel,
            text=title_str,
            pos=(0, 0.22),
            scale=0.095,
            fg=(0.25, 1.0, 0.35, 1.0),
            align=TextNode.ACenter,
        )

        if not is_last:
            DirectButton(
                parent=panel,
                text="Next Level",
                scale=0.07,
                pos=(0, 0, -0.02),
                frameColor=(0.15, 0.65, 0.25, 1.0),
                text_fg=(1, 1, 1, 1),
                command=self.select_level,
                extraArgs=[self.current_level_idx + 1],
            )
        else:
            DirectButton(
                parent=panel,
                text="Play Again (Level 1)",
                scale=0.07,
                pos=(0, 0, -0.02),
                frameColor=(0.15, 0.65, 0.25, 1.0),
                text_fg=(1, 1, 1, 1),
                command=self.select_level,
                extraArgs=[0],
            )

        DirectButton(
            parent=panel,
            text="Back to 3D (R)",
            scale=0.055,
            pos=(-0.3, 0, -0.26),
            command=self.exit_2d_level,
        )

        DirectButton(
            parent=panel,
            text="Main Menu (M)",
            scale=0.055,
            pos=(0.3, 0, -0.26),
            command=self.show_play_screen,
        )

    # --- 2D PIXEL COLLISION & PHYSICS ---
    def is_point_free(self, x, z):
        if not self.pnm_image:
            return True

        aspect = self.getAspectRatio()
        if x < -aspect or x > aspect or z < -1.0 or z > 1.0:
            return False

        width = self.pnm_image.getXSize()
        height = self.pnm_image.getYSize()

        u = (x + aspect) / (2.0 * aspect)
        v = (1.0 - z) / 2.0

        img_x = max(0, min(width - 1, int(u * (width - 1))))
        img_y = max(0, min(height - 1, int(v * (height - 1))))

        r = self.pnm_image.getRed(img_x, img_y)
        g = self.pnm_image.getGreen(img_x, img_y)
        b = self.pnm_image.getBlue(img_x, img_y)
        brightness = (r + g + b) / 3.0

        return brightness >= 0.55

    def is_box_free(self, cx, cz):
        ext = self.player_ext * 0.95
        sample_offsets = (
            (0.0, 0.0),
            (-ext, -ext),
            (0.0, -ext),
            (ext, -ext),
            (-ext, 0.0),
            (ext, 0.0),
            (-ext, ext),
            (0.0, ext),
            (ext, ext),
        )
        for ox, oz in sample_offsets:
            if not self.is_point_free(cx + ox, cz + oz):
                return False
        return True

    def update_2d_player(self, task):
        if self.game_mode != "2D" or self.level_completed:
            return task.cont

        dt = min(globalClock.getDt(), 0.05)
        sub_steps = 4
        sub_dt = dt / sub_steps

        move_x = 0.0
        if self.key_map["right"]:
            move_x += 1.0
        if self.key_map["left"]:
            move_x -= 1.0

        if self.key_map["jump"] and self.is_grounded:
            self.player_vel_y = self.jump_speed
            self.is_grounded = False

        px = self.player_pos_2d.getX()
        pz = self.player_pos_2d.getZ()
        max_step = 0.025

        for _ in range(sub_steps):
            if move_x != 0.0:
                dx = move_x * self.speed_2d * sub_dt
                target_x = px + dx
                if self.is_box_free(target_x, pz):
                    px = target_x
                else:
                    step = 0.003
                    while step <= max_step:
                        if self.is_box_free(target_x, pz + step):
                            px = target_x
                            pz += step
                            break
                        step += 0.003

            self.player_vel_y -= self.gravity_2d * sub_dt
            dy = self.player_vel_y * sub_dt
            target_z = pz + dy

            if self.is_box_free(px, target_z):
                pz = target_z
                if self.is_grounded and self.player_vel_y <= 0:
                    snapped = False
                    drop = 0.003
                    while drop <= max_step:
                        if not self.is_box_free(px, pz - drop):
                            pz -= drop - 0.003
                            self.player_vel_y = 0.0
                            snapped = True
                            break
                        drop += 0.003
                    if not snapped:
                        self.is_grounded = False
                else:
                    self.is_grounded = False
            else:
                lo, hi = 0.0, dy
                for _ in range(6):
                    mid = 0.5 * (lo + hi)
                    if self.is_box_free(px, pz + mid):
                        lo = mid
                    else:
                        hi = mid
                pz += lo

                if self.player_vel_y <= 0:
                    self.is_grounded = True
                    if move_x == 0.0:
                        slide = 0.004
                        if self.is_box_free(px + slide, pz - slide):
                            px += slide
                            pz -= slide
                        elif self.is_box_free(px - slide, pz - slide):
                            px -= slide
                            pz -= slide
                self.player_vel_y = 0.0

        # Respawn if player falls off the bottom edge into a pit
        if pz - self.player_ext <= -0.97:
            px = self.player_start_2d.getX()
            pz = self.player_start_2d.getZ()
            self.player_vel_y = 0.0
            self.is_grounded = False

        self.player_pos_2d.setX(px)
        self.player_pos_2d.setZ(pz)
        self.player_2d.setPos(self.player_pos_2d)

        dist_to_goal = (self.player_pos_2d - self.checkpoint_pos_2d).length()
        if dist_to_goal < 0.085:
            self.level_completed = True
            self.show_level_complete_ui()

        return task.cont

    # --- 3D UTILITIES ---
    def update_ray_visualizer(self, task):
        if self.ray_line_node:
            self.ray_line_node.removeNode()
            self.ray_line_node = None

        if self.game_mode == "3D":
            result, p_from, p_to = self.get_center_raycast()
            hit_end = result.getHitPos() if result.hasHit() else p_to

            lines = LineSegs("ray_line")
            lines.setColor(1.0, 0.1, 0.1, 1.0)
            lines.setThickness(2.0)
            lines.moveTo(p_from)
            lines.drawTo(hit_end)

            self.ray_line_node = self.render.attachNewNode(lines.create())

        return task.cont

    def get_center_raycast(self, max_dist=100.0):
        p_from = self.camera.getPos(self.render)
        p_to = p_from + self.camera.getQuat(self.render).getForward() * max_dist
        result = self.world.rayTestClosest(p_from, p_to)
        return result, p_from, p_to

    def on_left_click(self):
        if self.game_mode != "3D":
            return

        if not self.mouse_locked:
            self.lock_mouse()
            return

        result, p_from, _ = self.get_center_raycast()
        if result.hasHit():
            node = result.getNode()
            if isinstance(node, BulletRigidBodyNode) and node.getMass() > 0:
                self.held_node = node
                hit_pos = result.getHitPos()
                self.held_distance = (hit_pos - p_from).length()
                self.target_holder.setPos(0, self.held_distance, 0)
                self.held_node.setActive(True)

    def on_left_release(self):
        if self.held_node:
            self.held_node.setLinearVelocity(Vec3(0, 0, 0))
            self.held_node.setAngularVelocity(Vec3(0, 0, 0))
            self.held_node = None

    def update_physics(self, task):
        dt = globalClock.getDt()

        if self.game_mode == "3D" and self.held_node:
            np = NodePath(self.held_node)
            target_pos = self.target_holder.getPos(self.render)
            current_pos = np.getPos(self.render)

            delta = target_pos - current_pos
            velocity = delta * 15.0
            self.held_node.setLinearVelocity(velocity)
            self.held_node.setAngularVelocity(self.held_node.getAngularVelocity() * 0.9)

        self.world.doPhysics(dt)
        return task.cont

    def fps_camera_update(self, task):
        dt = globalClock.getDt()

        if self.game_mode == "3D" and self.mouse_locked and base.mouseWatcherNode.has_mouse():
            md = base.win.getPointer(0)
            x = md.getX()
            y = md.getY()

            if not hasattr(self, "last_mouse_x"):
                self.last_mouse_x = x
                self.last_mouse_y = y

            dx = x - self.last_mouse_x
            dy = y - self.last_mouse_y

            self.cam_heading -= dx * self.mouse_sensitivity
            self.cam_pitch = max(-89.0, min(89.0, self.cam_pitch - dy * self.mouse_sensitivity))

            self.camera.setHpr(self.cam_heading, self.cam_pitch, 0)

            props = base.win.getProperties()
            center_x = props.getXSize() // 2
            center_y = props.getYSize() // 2
            base.win.movePointer(0, center_x, center_y)
            self.last_mouse_x = center_x
            self.last_mouse_y = center_y

        if self.game_mode == "3D":
            move_vec = Vec3(0, 0, 0)
            if self.key_map["forward"]:
                move_vec += self.camera.getQuat().getForward()
            if self.key_map["backward"]:
                move_vec -= self.camera.getQuat().getForward()
            if self.key_map["right"]:
                move_vec += self.camera.getQuat().getRight()
            if self.key_map["left"]:
                move_vec -= self.camera.getQuat().getRight()

            move_vec.setZ(0)
            if move_vec.length_squared() > 0:
                move_vec.normalize()
                self.camera.setPos(self.camera.getPos() + move_vec * self.move_speed * dt)

        return task.cont


if __name__ == "__main__":
    app = LevelApp()
    app.run()