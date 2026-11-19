"""Live offscreen wall texture capture and 2D pixel-collision platformer physics."""

from panda3d.core import (
    CardMaker,
    PNMImage,
    SamplerState,
    Texture,
    Vec3,
    Vec4,
)

from config import (
    BRIGHTNESS_THRESHOLD,
    CAPTURE_CAM_HFOV,
    CAPTURE_CAM_LOOK_AT,
    CAPTURE_CAM_POS,
    GOAL_TRIGGER_RADIUS,
    GRAVITY_2D,
    JUMP_SPEED_2D,
    MAX_STEP_HEIGHT,
    MOVE_SPEED_2D,
    PHYSICS_SUBSTEPS,
    PIT_RESPAWN_Z,
    PLAYER_HALF_EXTENT,
    WALL_BUF_HEIGHT,
    WALL_CAM_MASK,
)
from levels import world_wall_to_2d


class Platformer2DController:
    """Streams live shadow textures from the back wall and simulates 2D platforming."""

    def __init__(self, app):
        """Set up the offscreen wall buffer, camera, and 2D player state.

        Args:
            app (ShowBase): The main Panda3D application instance.
        """
        self.app = app

        self.wall_tex = Texture("live_wall_tex")
        self.wall_tex.setMinfilter(SamplerState.FTLinear)
        self.wall_tex.setMagfilter(SamplerState.FTLinear)
        self.wall_tex.setWrapU(SamplerState.WMClamp)
        self.wall_tex.setWrapV(SamplerState.WMClamp)

        aspect = self.app.getAspectRatio()
        buf_h = WALL_BUF_HEIGHT
        buf_w = max(WALL_BUF_HEIGHT, int(round(buf_h * aspect)))
        self.wall_buffer = self.app.win.makeTextureBuffer(
            "wall_capture_buf", buf_w, buf_h, self.wall_tex, to_ram=True
        )
        self.wall_buffer.setClearColor(Vec4(1.0, 1.0, 1.0, 1.0))

        self.wall_cam = self.app.makeCamera(self.wall_buffer)
        self.wall_cam.reparentTo(self.app.render)
        self.wall_cam.setPos(CAPTURE_CAM_POS)
        self.wall_cam.lookAt(CAPTURE_CAM_LOOK_AT)
        wall_lens = self.wall_cam.node().getLens()
        wall_lens.setFov(CAPTURE_CAM_HFOV)
        wall_lens.setAspectRatio(aspect)
        self.wall_cam.node().setCameraMask(WALL_CAM_MASK)

        self.pnm_image = PNMImage()
        self.bg_canvas = None
        self.player_2d = None
        self.checkpoint_2d = None

        self.player_ext = PLAYER_HALF_EXTENT
        self.player_start_2d = Vec3(-0.75, 0.0, 0.6)
        self.player_pos_2d = Vec3(-0.75, 0.0, 0.6)
        self.checkpoint_pos_2d = Vec3(0.75, 0.0, -0.25)
        self.player_vel_y = 0.0
        self.is_grounded = False
        self.level_completed = False

    def sync_wall_image(self):
        """Copy the latest offscreen wall render texture from RAM into PNMImage."""
        if self.wall_tex.hasRamImage():
            self.wall_tex.store(self.pnm_image)

    def start_session(self, level_data):
        """Create the 2D canvas, checkpoint, and player nodes for the active level.

        Args:
            level_data (dict): Level specification containing start and goal coordinates.
        """
        self.cleanup_session()
        self.sync_wall_image()

        self.level_completed = False
        self.player_vel_y = 0.0
        self.is_grounded = False

        aspect = self.app.getAspectRatio()
        cm_bg = CardMaker("bg_canvas")
        cm_bg.setFrame(-aspect, aspect, -1.0, 1.0)
        self.bg_canvas = self.app.aspect2d.attachNewNode(cm_bg.generate())
        self.bg_canvas.setTexture(self.wall_tex)
        self.bg_canvas.setBin("background", 0)

        self.player_start_2d = world_wall_to_2d(*level_data["player_wall_start"], aspect)
        self.player_pos_2d = Vec3(self.player_start_2d)
        self.checkpoint_pos_2d = world_wall_to_2d(*level_data["goal_wall_pos"], aspect)

        cm_chk = CardMaker("checkpoint")
        cm_chk.setFrame(-0.05, 0.05, -0.05, 0.05)
        self.checkpoint_2d = self.app.aspect2d.attachNewNode(cm_chk.generate())
        self.checkpoint_2d.setPos(self.checkpoint_pos_2d)
        self.checkpoint_2d.setColor(0.1, 0.9, 0.2, 1.0)
        self.checkpoint_2d.setBin("fixed", 10)

        ext = self.player_ext
        cm_player = CardMaker("player")
        cm_player.setFrame(-ext, ext, -ext, ext)
        self.player_2d = self.app.aspect2d.attachNewNode(cm_player.generate())
        self.player_2d.setPos(self.player_pos_2d)
        self.player_2d.setColor(0.1, 0.4, 1.0, 1.0)
        self.player_2d.setBin("fixed", 10)

    def cleanup_session(self):
        """Remove all 2D canvas, player, and checkpoint nodes from aspect2d."""
        if self.bg_canvas:
            self.bg_canvas.removeNode()
            self.bg_canvas = None
        if self.player_2d:
            self.player_2d.removeNode()
            self.player_2d = None
        if self.checkpoint_2d:
            self.checkpoint_2d.removeNode()
            self.checkpoint_2d = None

    def is_point_free(self, x, z):
        """Return True if aspect2d coordinate (x, z) maps to walkable illuminated white space."""
        if self.pnm_image.getXSize() == 0 or self.pnm_image.getYSize() == 0:
            return True

        aspect = self.app.getAspectRatio()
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

        return brightness >= BRIGHTNESS_THRESHOLD

    def is_box_free(self, cx, cz):
        """Sample 9 center and perimeter points of the player square to prevent clipping."""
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

    def _resolve_moving_shadow_overlap(self, px, pz):
        """Push the player out of rotating or falling shadows that encroached on its box."""
        if self.is_box_free(px, pz):
            return px, pz

        # 1. Lift upward so the player rides on top of rising/rotating shadows
        for step_i in range(1, 35):
            dz = step_i * 0.003
            if self.is_box_free(px, pz + dz):
                pz += dz
                self.is_grounded = True
                if self.player_vel_y < 0.0:
                    self.player_vel_y = 0.0
                return px, pz

        # 2. Push sideways if swept laterally by a tall shadow wall
        for step_i in range(1, 35):
            dx = step_i * 0.003
            if self.is_box_free(px + dx, pz):
                return px + dx, pz
            if self.is_box_free(px - dx, pz):
                return px - dx, pz

        return px, pz

    def update(self, dt, key_map):
        """Step 2D platformer movement, collision, and goal detection.

        Args:
            dt (float): Clamped frame delta time in seconds.
            key_map (dict[str, bool]): Active directional and jump input flags.

        Returns:
            bool: True on the frame the player reaches the checkpoint, False otherwise.
        """
        if self.level_completed or not self.player_2d:
            return False

        sub_dt = dt / PHYSICS_SUBSTEPS

        move_x = 0.0
        if key_map["right"]:
            move_x += 1.0
        if key_map["left"]:
            move_x -= 1.0

        px = self.player_pos_2d.getX()
        pz = self.player_pos_2d.getZ()

        px, pz = self._resolve_moving_shadow_overlap(px, pz)

        if key_map["jump"] and self.is_grounded:
            self.player_vel_y = JUMP_SPEED_2D
            self.is_grounded = False

        for _ in range(PHYSICS_SUBSTEPS):
            if move_x != 0.0:
                dx = move_x * MOVE_SPEED_2D * sub_dt
                target_x = px + dx
                if self.is_box_free(target_x, pz):
                    px = target_x
                else:
                    step = 0.003
                    while step <= MAX_STEP_HEIGHT:
                        if self.is_box_free(target_x, pz + step):
                            px = target_x
                            pz += step
                            break
                        step += 0.003

            self.player_vel_y -= GRAVITY_2D * sub_dt
            dy = self.player_vel_y * sub_dt
            target_z = pz + dy

            if self.is_box_free(px, target_z):
                pz = target_z
                if self.is_grounded and self.player_vel_y <= 0.0:
                    snapped = False
                    drop = 0.003
                    while drop <= MAX_STEP_HEIGHT:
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

                if self.player_vel_y <= 0.0:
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

        # Respawn at level start if player falls off the bottom edge into a pit
        if pz - self.player_ext <= PIT_RESPAWN_Z:
            px = self.player_start_2d.getX()
            pz = self.player_start_2d.getZ()
            self.player_vel_y = 0.0
            self.is_grounded = False

        self.player_pos_2d.setX(px)
        self.player_pos_2d.setZ(pz)
        self.player_2d.setPos(self.player_pos_2d)

        dist_to_goal = (self.player_pos_2d - self.checkpoint_pos_2d).length()
        if dist_to_goal < GOAL_TRIGGER_RADIUS:
            self.level_completed = True
            return True

        return False