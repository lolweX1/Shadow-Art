"""Entry point and main ShowBase coordinator for Shadow Architect."""

from direct.showbase.ShowBase import ShowBase
from panda3d.core import WindowProperties

from levels import LEVELS
from physics_2d import Platformer2DController
from scene_3d import Scene3DController
from ui_manager import UIManager


class LevelApp(ShowBase):
    """Coordinates game modes (MENU, 3D, 2D), input bindings, and per-frame update tasks."""

    def __init__(self):
        """Initialize Panda3D rendering, subsystems, input handlers, and task loop."""
        ShowBase.__init__(self)

        self.render.setShaderAuto()
        self.setBackgroundColor(0.05, 0.05, 0.05)
        self.disableMouse()

        self.game_mode = "MENU"
        self.current_level_idx = 0
        self.mouse_locked = False

        self.key_map = {
            "forward": False,
            "backward": False,
            "left": False,
            "right": False,
            "jump": False,
        }

        # Subsystems
        self.scene_3d = Scene3DController(self)
        self.platformer_2d = Platformer2DController(self)
        self.ui = UIManager(self)

        self._bind_keys()

        # Load Level 1 behind the Play Screen and open the menu
        self.scene_3d.build_level(0)
        self.show_play_screen()

        self.taskMgr.add(self._task_update_physics, "update_physics", sort=10)
        self.taskMgr.add(self._task_update_camera, "fps_camera_update", sort=15)
        self.taskMgr.add(self._task_sync_wall_image, "update_live_wall_image", sort=20)
        self.taskMgr.add(self._task_update_2d_player, "update_2d_player", sort=25)
        self.taskMgr.add(self._task_update_ray_visualizer, "update_ray_visualizer", sort=30)

    def _bind_keys(self):
        """Register keyboard and mouse event listeners."""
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
            self.accept(event, self._set_key, [key, state])

        self.accept("mouse1", self._on_left_click)
        self.accept("mouse1-up", self._on_left_release)
        self.accept("escape", self.unlock_mouse)
        self.accept("e", self.start_level)
        self.accept("r", self.exit_2d_level)
        self.accept("m", self.show_play_screen)
        self.accept("p", self._toggle_live_pip)

    def _set_key(self, key, state):
        self.key_map[key] = state

    def lock_mouse(self):
        """Hide the OS cursor and switch to relative mouse movement for FPS look."""
        props = WindowProperties()
        props.setCursorHidden(True)
        props.setMouseMode(WindowProperties.M_relative)
        self.win.requestProperties(props)
        self.mouse_locked = True

    def unlock_mouse(self):
        """Restore the visible OS cursor for clicking UI buttons."""
        props = WindowProperties()
        props.setCursorHidden(False)
        props.setMouseMode(WindowProperties.M_absolute)
        self.win.requestProperties(props)
        self.mouse_locked = False

    def _toggle_live_pip(self):
        if self.game_mode == "3D":
            self.ui.toggle_pip()

    def _on_left_click(self):
        if self.game_mode != "3D":
            return
        if not self.mouse_locked:
            self.lock_mouse()
            return
        self.scene_3d.on_left_click()

    def _on_left_release(self):
        self.scene_3d.on_left_release()

    # --- MODE TRANSITIONS ---
    def show_play_screen(self):
        """Return to the main Play Screen / Level Select overlay."""
        self.scene_3d.on_left_release()
        self.platformer_2d.cleanup_session()
        self.scene_3d.update_ray_visualizer(False)
        self.scene_3d.show_scene()
        self.scene_3d.reset_camera()
        self.unlock_mouse()
        self.game_mode = "MENU"
        self.ui.show_play_screen(LEVELS, self.select_level)

    def select_level(self, level_idx):
        """Load a level by index and enter 3D staging mode."""
        self.current_level_idx = level_idx % len(LEVELS)
        self.platformer_2d.cleanup_session()
        self.scene_3d.build_level(self.current_level_idx)
        self.enter_3d_mode()

    def enter_3d_mode(self):
        """Activate 3D object-staging mode."""
        self.scene_3d.show_scene()
        self.scene_3d.reset_camera()
        self.game_mode = "3D"
        self.lock_mouse()
        self.ui.show_3d_hud(
            self.current_level_idx,
            LEVELS,
            self.platformer_2d.wall_tex,
            self.start_level,
            self.show_play_screen,
        )

    def start_level(self):
        """Switch from 3D staging into live-physics 2D platforming mode."""
        if self.game_mode != "3D":
            return

        self.scene_3d.on_left_release()
        self.scene_3d.update_ray_visualizer(False)
        self.unlock_mouse()

        self.game_mode = "2D"
        lvl = LEVELS[self.current_level_idx]
        self.ui.show_2d_hud(lvl)
        self.platformer_2d.start_session(lvl)

    def exit_2d_level(self):
        """Exit 2D platforming and return to 3D staging mode."""
        if self.game_mode != "2D":
            return

        self.platformer_2d.cleanup_session()
        self.game_mode = "3D"
        self.lock_mouse()
        self.ui.show_3d_hud(
            self.current_level_idx,
            LEVELS,
            self.platformer_2d.wall_tex,
            self.start_level,
            self.show_play_screen,
        )

    # --- FRAME TASKS ---
    def _task_update_physics(self, task):
        dt = min(globalClock.getDt(), 0.05)
        self.scene_3d.update_physics(dt, is_3d_mode=(self.game_mode == "3D"))
        return task.cont

    def _task_update_camera(self, task):
        if self.game_mode == "3D":
            dt = min(globalClock.getDt(), 0.05)
            self.scene_3d.update_fps_camera(dt, self.mouse_locked, self.key_map)
        return task.cont

    def _task_sync_wall_image(self, task):
        self.platformer_2d.sync_wall_image()
        return task.cont

    def _task_update_2d_player(self, task):
        if self.game_mode == "2D":
            dt = min(globalClock.getDt(), 0.05)
            completed = self.platformer_2d.update(dt, self.key_map)
            if completed:
                self.ui.show_level_complete(
                    self.current_level_idx,
                    len(LEVELS),
                    self.select_level,
                    self.exit_2d_level,
                    self.show_play_screen,
                )
        return task.cont

    def _task_update_ray_visualizer(self, task):
        self.scene_3d.update_ray_visualizer(active=(self.game_mode == "3D"))
        return task.cont


if __name__ == "__main__":
    app = LevelApp()
    app.run()