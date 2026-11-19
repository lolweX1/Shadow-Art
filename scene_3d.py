"""3D Bullet physics world, level geometry spawning, lighting rigs, and FPS controls."""

from panda3d.core import (
    AmbientLight,
    CardMaker,
    DirectionalLight,
    LineSegs,
    NodePath,
    PandaNode,
    Spotlight,
    Vec3,
    Vec4,
)
from panda3d.bullet import (
    BulletBoxShape,
    BulletConvexHullShape,
    BulletPlaneShape,
    BulletRigidBodyNode,
    BulletSphereShape,
    BulletWorld,
)

from config import (
    CORNER_CENTER,
    CORNER_LIGHT_POS,
    DEFAULT_CAM_LOOK_AT_3D,
    DEFAULT_CAM_POS_3D,
    GRAB_SPRING_GAIN,
    MOUSE_SENSITIVITY,
    MOVE_SPEED_3D,
    RAYCAST_MAX_DIST,
    SHADOW_CASTER_MASK,
    WALL_CAM_MASK,
    WALL_Y,
)
from levels import LEVELS
from meshes import make_box_node, make_wedge_node


class Scene3DController:
    """Manages the 3D staging environment, Bullet physics simulation, and FPS camera."""

    def __init__(self, app):
        """Initialize the 3D physics world, permanent walls/ground, and lighting rigs.

        Args:
            app (ShowBase): The main Panda3D application instance.
        """
        self.app = app

        self.world = BulletWorld()
        self.world.setGravity(Vec3(0.0, 0.0, -9.81))

        self.map_scene = NodePath(PandaNode("level"))
        self.map_scene.reparentTo(self.app.render)

        self.level_objects_np = self.map_scene.attachNewNode("level_objects")
        self.level_rigid_bodies = []
        self.rotating_plates = []

        self.target_holder = self.app.camera.attachNewNode("target_holder")
        self.held_node = None
        self.held_distance = 0.0
        self.ray_line_node = None
        self.light_beam_node = None

        self.cam_heading = 0.0
        self.cam_pitch = 0.0
        self.last_mouse_x = None
        self.last_mouse_y = None

        self._setup_environment()
        self._setup_lighting()

    def _setup_environment(self):
        """Create the permanent ground plane, staging corner pad, and white back wall."""
        ground_shape = BulletPlaneShape(Vec3(0.0, 0.0, 1.0), 0.0)
        ground_node = BulletRigidBodyNode("Ground")
        ground_node.addShape(ground_shape)
        ground_node.setFriction(1.5)
        ground_np = self.map_scene.attachNewNode(ground_node)
        ground_np.setPos(0.0, 0.0, 0.0)
        self.world.attachRigidBody(ground_node)

        cm_ground = CardMaker("ground_vis")
        cm_ground.setFrame(-35.0, 35.0, -35.0, 35.0)
        ground_vis = ground_np.attachNewNode(cm_ground.generate())
        ground_vis.setP(-90.0)
        ground_vis.setColor(0.18, 0.18, 0.18, 1.0)
        ground_vis.hide(SHADOW_CASTER_MASK)

        # Visual pad marking the supply corner for movable shapes
        cm_pad = CardMaker("corner_pad")
        cm_pad.setFrame(-5.5, 5.5, -5.0, 5.0)
        corner_pad = self.map_scene.attachNewNode(cm_pad.generate())
        corner_pad.setPos(CORNER_CENTER.getX(), CORNER_CENTER.getY(), 0.02)
        corner_pad.setP(-90.0)
        corner_pad.setColor(0.28, 0.30, 0.34, 1.0)
        corner_pad.hide(SHADOW_CASTER_MASK)
        corner_pad.hide(WALL_CAM_MASK)

        # Pure white projection wall (2D playfield surface)
        cm_wall = CardMaker("white_wall")
        cm_wall.setFrame(-35.0, 35.0, -5.0, 35.0)
        self.wall_vis = self.map_scene.attachNewNode(cm_wall.generate())
        self.wall_vis.setPos(0.0, WALL_Y, 0.0)
        self.wall_vis.setColor(1.0, 1.0, 1.0, 1.0)
        self.wall_vis.hide(SHADOW_CASTER_MASK)

    def _setup_lighting(self):
        """Create the main shadow-casting directional light and the corner spotlight."""
        self.shadow_light = DirectionalLight("uniform_wall_light")
        self.shadow_light.setColor(Vec4(1.2, 1.2, 1.2, 1.0))
        self.shadow_light.setCameraMask(SHADOW_CASTER_MASK)
        lens = self.shadow_light.getLens()
        lens.setFilmSize(50.0, 40.0)
        lens.setNearFar(1.0, 60.0)
        self.shadow_light.setShadowCaster(True, 2048, 2048)

        self.shadow_np = self.map_scene.attachNewNode(self.shadow_light)
        self.map_scene.setLight(self.shadow_np)

        # Yellow beacon sphere indicating the main light source position
        self.light_beacon = self.app.loader.loadModel("models/smiley")
        self.light_beacon.setScale(0.45)
        self.light_beacon.setColorScale(1.0, 0.9, 0.2, 1.0)
        self.light_beacon.setLightOff()
        self.light_beacon.hide(SHADOW_CASTER_MASK)
        self.light_beacon.hide(WALL_CAM_MASK)
        self.light_beacon.reparentTo(self.map_scene)

        # Overhead spotlight illuminating the movable shapes corner
        self.corner_spot = Spotlight("corner_spot_light")
        self.corner_spot.setColor(Vec4(1.5, 1.45, 1.3, 1.0))
        self.corner_spot.setExponent(10.0)
        self.corner_spot.setAttenuation(Vec3(1.0, 0.015, 0.001))
        spot_lens = self.corner_spot.getLens()
        spot_lens.setFov(68.0)
        spot_lens.setNearFar(1.0, 30.0)

        self.corner_spot_np = self.map_scene.attachNewNode(self.corner_spot)
        self.corner_spot_np.setPos(CORNER_LIGHT_POS)
        self.corner_spot_np.lookAt(CORNER_CENTER)
        self.map_scene.setLight(self.corner_spot_np)

        # Visual lamp hood, bulb, and light-cone rays
        self.corner_lamp_vis = self.map_scene.attachNewNode("corner_lamp_vis")
        self.corner_lamp_vis.hide(SHADOW_CASTER_MASK)
        self.corner_lamp_vis.hide(WALL_CAM_MASK)

        lamp_hood = make_box_node("lamp_hood", 0.7, 0.7, 0.25, color=(0.25, 0.25, 0.28, 1.0))
        lamp_hood.setPos(CORNER_LIGHT_POS + Vec3(0.0, 0.0, 0.35))
        lamp_hood.reparentTo(self.corner_lamp_vis)

        lamp_bulb = self.app.loader.loadModel("models/smiley")
        lamp_bulb.setScale(0.35)
        lamp_bulb.setColorScale(1.0, 0.95, 0.65, 1.0)
        lamp_bulb.setLightOff()
        lamp_bulb.setPos(CORNER_LIGHT_POS)
        lamp_bulb.reparentTo(self.corner_lamp_vis)

        cone = LineSegs("corner_light_cone")
        cone.setColor(1.0, 0.95, 0.6, 0.45)
        cone.setThickness(1.5)
        for ox, oy in [(-4.5, -4.0), (4.5, -4.0), (4.5, 4.0), (-4.5, 4.0)]:
            cone.moveTo(CORNER_LIGHT_POS)
            cone.drawTo(CORNER_CENTER + Vec3(ox, oy, 0.05))
        self.corner_lamp_vis.attachNewNode(cone.create()).setLightOff()

        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.06, 0.06, 0.06, 1.0))
        self.map_scene.setLight(self.map_scene.attachNewNode(ambient))

    def build_level(self, level_idx):
        """Clear previous level bodies and spawn fixed, rotating, and movable shapes.

        Args:
            level_idx (int): Index into LEVELS specifying which level to build.
        """
        self.held_node = None
        self.rotating_plates.clear()
        for rb in self.level_rigid_bodies:
            self.world.removeRigidBody(rb)
        self.level_rigid_bodies.clear()

        self.level_objects_np.removeNode()
        self.level_objects_np = self.map_scene.attachNewNode("level_objects")

        lvl = LEVELS[level_idx]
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
        self.light_beam_node.hide(WALL_CAM_MASK)

        for i, item in enumerate(lvl["fixed"]):
            self._spawn_shape(
                name=f"fixed_{i}",
                spec=item,
                mass=0.0,
                color=(0.35, 0.38, 0.42, 1.0),
            )

        for i, rot_spec in enumerate(lvl.get("rotating", [])):
            self._spawn_rotating_plate(name=f"rotating_plate_{i}", spec=rot_spec)

        for i, item in enumerate(lvl["movable"]):
            self._spawn_shape(
                name=f"movable_{i}",
                spec=item,
                mass=1.2,
                color=(0.82, 0.78, 0.70, 1.0),
            )

    def _spawn_rotating_plate(self, name, spec):
        """Spawn a motorized kinematic turntable that rotates continuously around Z."""
        pos = spec["pos"]
        s = spec["scale"]
        speed = spec.get("speed", 35.0)
        hx, hy, hz = s.getX(), s.getY(), s.getZ()

        node = BulletRigidBodyNode(name)
        node.setMass(0.0)
        node.setKinematic(True)
        node.setDeactivationEnabled(False)
        node.setFriction(3.0)
        node.addShape(BulletBoxShape(s))

        np = self.level_objects_np.attachNewNode(node)
        np.setPos(pos)

        plate_vis = make_box_node(f"{name}_vis", hx, hy, hz, color=(0.48, 0.56, 0.68, 1.0))
        plate_vis.reparentTo(np)

        bar_x = make_box_node(f"{name}_barx", hx * 0.96, 0.16, 0.08, color=(0.95, 0.75, 0.25, 1.0))
        bar_x.setPos(0.0, 0.0, hz + 0.05)
        bar_x.reparentTo(np)

        under_fin = make_box_node(f"{name}_fin", 0.22, hy * 0.9, 0.45, color=(0.35, 0.42, 0.52, 1.0))
        under_fin.setPos(0.0, 0.0, -hz - 0.35)
        under_fin.reparentTo(np)

        self.world.attachRigidBody(node)
        self.level_rigid_bodies.append(node)
        self.rotating_plates.append((np, node, speed))

    def _spawn_shape(self, name, spec, mass, color):
        """Spawn a box, wedge, or sphere rigid body into the level."""
        stype = spec["type"]
        pos = spec["pos"]

        node = BulletRigidBodyNode(name)
        node.setMass(mass)
        node.setFriction(2.5)
        node.setRestitution(0.05)
        if mass > 0.0:
            node.setDeactivationEnabled(False)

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
            vis = self.app.loader.loadModel("models/smiley")
            vis.setScale(r)
            vis.setColorScale(*color)
        else:
            return

        np = self.level_objects_np.attachNewNode(node)
        np.setPos(pos)
        vis.reparentTo(np)
        self.world.attachRigidBody(node)
        self.level_rigid_bodies.append(node)

    def reset_camera(self):
        """Reset the 3D camera position, orientation, and FOV for staging mode."""
        self.app.cam.node().getLens().setFov(90.0)
        self.app.camera.setPos(DEFAULT_CAM_POS_3D)
        self.app.camera.lookAt(DEFAULT_CAM_LOOK_AT_3D)
        self.cam_heading = self.app.camera.getH()
        self.cam_pitch = self.app.camera.getP()
        self.last_mouse_x = None
        self.last_mouse_y = None

    def show_scene(self):
        """Show the 3D scene and its lighting helper gizmos."""
        self.map_scene.show()
        self.light_beacon.show()
        self.corner_lamp_vis.show()
        if self.light_beam_node:
            self.light_beam_node.show()

    def get_center_raycast(self, max_dist=RAYCAST_MAX_DIST):
        """Cast a physics ray straight forward from the active 3D camera."""
        p_from = self.app.camera.getPos(self.app.render)
        p_to = p_from + self.app.camera.getQuat(self.app.render).getForward() * max_dist
        result = self.world.rayTestClosest(p_from, p_to)
        return result, p_from, p_to

    def on_left_click(self):
        """Grab a movable rigid body along the center raycast."""
        result, p_from, _ = self.get_center_raycast()
        if result.hasHit():
            node = result.getNode()
            if isinstance(node, BulletRigidBodyNode) and node.getMass() > 0.0:
                self.held_node = node
                hit_pos = result.getHitPos()
                self.held_distance = (hit_pos - p_from).length()
                self.target_holder.setPos(0.0, self.held_distance, 0.0)
                self.held_node.setActive(True)

    def on_left_release(self):
        """Release any currently held rigid body and zero its momentum."""
        if self.held_node:
            self.held_node.setLinearVelocity(Vec3(0.0, 0.0, 0.0))
            self.held_node.setAngularVelocity(Vec3(0.0, 0.0, 0.0))
            self.held_node = None

    def update_physics(self, dt, is_3d_mode):
        """Advance rotating plates, held-object spring tracking, and Bullet simulation."""
        for rot_np, rot_node, speed in self.rotating_plates:
            rot_np.setH((rot_np.getH() + speed * dt) % 360.0)
            rot_node.setActive(True)

        if is_3d_mode and self.held_node:
            np = NodePath(self.held_node)
            target_pos = self.target_holder.getPos(self.app.render)
            current_pos = np.getPos(self.app.render)

            delta = target_pos - current_pos
            self.held_node.setLinearVelocity(delta * GRAB_SPRING_GAIN)
            self.held_node.setAngularVelocity(self.held_node.getAngularVelocity() * 0.9)
            self.held_node.setActive(True)

        self.world.doPhysics(dt)

    def update_fps_camera(self, dt, mouse_locked, key_map):
        """Update first-person mouse look and WASD movement in 3D mode."""
        if mouse_locked and self.app.mouseWatcherNode.has_mouse():
            md = self.app.win.getPointer(0)
            x, y = md.getX(), md.getY()

            if self.last_mouse_x is None:
                self.last_mouse_x = x
                self.last_mouse_y = y

            dx = x - self.last_mouse_x
            dy = y - self.last_mouse_y

            self.cam_heading -= dx * MOUSE_SENSITIVITY
            self.cam_pitch = max(-89.0, min(89.0, self.cam_pitch - dy * MOUSE_SENSITIVITY))
            self.app.camera.setHpr(self.cam_heading, self.cam_pitch, 0.0)

            props = self.app.win.getProperties()
            center_x = props.getXSize() // 2
            center_y = props.getYSize() // 2
            self.app.win.movePointer(0, center_x, center_y)
            self.last_mouse_x = center_x
            self.last_mouse_y = center_y

        move_vec = Vec3(0.0, 0.0, 0.0)
        if key_map["forward"]:
            move_vec += self.app.camera.getQuat().getForward()
        if key_map["backward"]:
            move_vec -= self.app.camera.getQuat().getForward()
        if key_map["right"]:
            move_vec += self.app.camera.getQuat().getRight()
        if key_map["left"]:
            move_vec -= self.app.camera.getQuat().getRight()

        move_vec.setZ(0.0)
        if move_vec.length_squared() > 0.0:
            move_vec.normalize()
            self.app.camera.setPos(self.app.camera.getPos() + move_vec * MOVE_SPEED_3D * dt)

    def update_ray_visualizer(self, active):
        """Draw or remove the red raycast line extending from the 3D camera."""
        if self.ray_line_node:
            self.ray_line_node.removeNode()
            self.ray_line_node = None

        if active:
            result, p_from, p_to = self.get_center_raycast()
            hit_end = result.getHitPos() if result.hasHit() else p_to

            lines = LineSegs("ray_line")
            lines.setColor(1.0, 0.1, 0.1, 1.0)
            lines.setThickness(2.0)
            lines.moveTo(p_from)
            lines.drawTo(hit_end)

            self.ray_line_node = self.app.render.attachNewNode(lines.create())
            self.ray_line_node.hide(WALL_CAM_MASK)