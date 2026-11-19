"""DirectGUI menus, level selection grid, 3D/2D HUDs, and live PiP wall preview."""

from direct.gui.DirectGui import DirectButton, DirectFrame, OnscreenText
from panda3d.core import CardMaker, TextNode


class UIManager:
    """Builds and manages all 2D GUI overlays across Menu, 3D Staging, and 2D Play modes."""

    def __init__(self, app):
        """Initialize UI node tracking references.

        Args:
            app (ShowBase): The main Panda3D application instance.
        """
        self.app = app
        self.menu_frame = None
        self.hud_3d_text = None
        self.start_btn = None
        self.menu_btn_3d = None
        self.pip_frame = None
        self.hud_2d_text = None
        self.win_ui_nodes = []
        self.show_live_pip = True

    def clear_all(self):
        """Destroy all active DirectGUI frames, buttons, and OnscreenText labels."""
        for attr in (
            "menu_frame",
            "hud_3d_text",
            "start_btn",
            "menu_btn_3d",
            "pip_frame",
            "hud_2d_text",
        ):
            widget = getattr(self, attr)
            if widget:
                widget.destroy()
                setattr(self, attr, None)

        for node in self.win_ui_nodes:
            node.destroy()
        self.win_ui_nodes.clear()

    def show_play_screen(self, levels, on_select_level):
        """Display the main title screen and 3-column level selection grid.

        Args:
            levels (list[dict]): All available level configurations.
            on_select_level (Callable[[int], None]): Callback invoked with chosen level index.
        """
        self.clear_all()

        self.menu_frame = DirectFrame(
            frameColor=(0.04, 0.04, 0.07, 0.88),
            frameSize=(-1.18, 1.18, -0.82, 0.82),
            pos=(0.0, 0.0, 0.0),
        )

        OnscreenText(
            parent=self.menu_frame,
            text="SHADOW ARCHITECT",
            pos=(0.0, 0.58),
            scale=0.11,
            fg=(1.0, 0.95, 0.4, 1.0),
            align=TextNode.ACenter,
        )

        OnscreenText(
            parent=self.menu_frame,
            text="Fetch shapes from the lit corner, place them in front of the wall, and press E!",
            pos=(0.0, 0.44),
            scale=0.044,
            fg=(0.85, 0.85, 0.9, 1.0),
            align=TextNode.ACenter,
        )

        DirectButton(
            parent=self.menu_frame,
            text="PLAY",
            scale=0.095,
            pos=(0.0, 0.0, 0.24),
            frameColor=(0.15, 0.65, 0.25, 1.0),
            text_fg=(1.0, 1.0, 1.0, 1.0),
            command=on_select_level,
            extraArgs=[0],
        )

        OnscreenText(
            parent=self.menu_frame,
            text="SELECT LEVEL",
            pos=(0.0, 0.05),
            scale=0.048,
            fg=(0.75, 0.8, 0.95, 1.0),
            align=TextNode.ACenter,
        )

        col_xs = (-0.72, 0.0, 0.72)
        for idx, lvl in enumerate(levels):
            col = idx % 3
            row = idx // 3
            x_pos = col_xs[col]
            y_pos = -0.07 - row * 0.14
            DirectButton(
                parent=self.menu_frame,
                text=lvl["name"],
                scale=0.042,
                pos=(x_pos, 0.0, y_pos),
                frameColor=(0.2, 0.25, 0.35, 1.0),
                text_fg=(1.0, 1.0, 1.0, 1.0),
                command=on_select_level,
                extraArgs=[idx],
            )

        OnscreenText(
            parent=self.menu_frame,
            text="3D: WASD Move | Mouse Look | Hold Left-Click to Move Shapes | P: Toggle Live Wall Preview | E: Play 2D\n"
            "2D (Live Physics): A/D Move | Space Jump | R: Return to 3D | M: Menu",
            pos=(0.0, -0.73),
            scale=0.035,
            fg=(0.7, 0.7, 0.75, 1.0),
            align=TextNode.ACenter,
        )

    def show_3d_hud(self, level_idx, levels, wall_tex, on_start_2d, on_open_menu):
        """Render the 3D staging HUD, action buttons, and live wall PiP preview."""
        self.clear_all()
        lvl = levels[level_idx]
        aspect = self.app.getAspectRatio()

        self.hud_3d_text = OnscreenText(
            text=f"Level {lvl['name']} ({level_idx + 1}/{len(levels)})\n"
            f"{lvl['hint']}\n"
            f"[E] Play 2D (Live Physics)  |  [P] Toggle Wall Preview  |  [M] Menu  |  [Esc] Cursor",
            pos=(-aspect + 0.05, 0.92),
            scale=0.042,
            fg=(1.0, 1.0, 1.0, 1.0),
            align=TextNode.ALeft,
        )

        self.start_btn = DirectButton(
            text="Start Level (E)",
            scale=0.075,
            pos=(0.0, 0.0, -0.88),
            command=on_start_2d,
        )

        self.menu_btn_3d = DirectButton(
            text="Menu (M)",
            scale=0.058,
            pos=(aspect - 0.20, 0.0, 0.90),
            command=on_open_menu,
        )

        pip_h = 0.24
        pip_w = pip_h * aspect
        self.pip_frame = DirectFrame(
            frameColor=(0.15, 0.18, 0.25, 0.95),
            frameSize=(-pip_w - 0.015, pip_w + 0.015, -pip_h - 0.055, pip_h + 0.015),
            pos=(aspect - pip_w - 0.05, 0.0, 0.56),
        )
        cm_pip = CardMaker("live_pip_card")
        cm_pip.setFrame(-pip_w, pip_w, -pip_h, pip_h)
        pip_card = self.pip_frame.attachNewNode(cm_pip.generate())
        pip_card.setTexture(wall_tex)

        OnscreenText(
            parent=self.pip_frame,
            text="LIVE 2D WALL PREVIEW (P)",
            pos=(0.0, -pip_h - 0.042),
            scale=0.032,
            fg=(0.85, 0.9, 1.0, 1.0),
            align=TextNode.ACenter,
        )
        if not self.show_live_pip:
            self.pip_frame.hide()

    def toggle_pip(self):
        """Toggle visibility of the live 2D wall preview window in 3D mode."""
        self.show_live_pip = not self.show_live_pip
        if self.pip_frame:
            if self.show_live_pip:
                self.pip_frame.show()
            else:
                self.pip_frame.hide()

    def show_2d_hud(self, level_data):
        """Render the top instruction banner for 2D live-physics platforming mode."""
        self.clear_all()
        aspect = self.app.getAspectRatio()
        self.hud_2d_text = OnscreenText(
            text=f"Level {level_data['name']} (LIVE PHYSICS)  |  A/D: Move  |  Space: Jump  |  R: Edit in 3D  |  M: Menu",
            pos=(-aspect + 0.05, 0.92),
            scale=0.042,
            fg=(0.15, 0.15, 0.2, 1.0),
            align=TextNode.ALeft,
        )

    def show_level_complete(
        self, level_idx, total_levels, on_select_level, on_back_3d, on_open_menu
    ):
        """Display the victory modal with Next Level, Return to 3D, and Menu actions."""
        panel = DirectFrame(
            frameColor=(0.05, 0.08, 0.06, 0.88),
            frameSize=(-0.75, 0.75, -0.45, 0.45),
            pos=(0.0, 0.0, 0.0),
        )
        self.win_ui_nodes.append(panel)

        is_last = level_idx >= total_levels - 1
        title_str = f"ALL {total_levels} LEVELS COMPLETE!" if is_last else "LEVEL COMPLETE!"

        OnscreenText(
            parent=panel,
            text=title_str,
            pos=(0.0, 0.22),
            scale=0.09,
            fg=(0.25, 1.0, 0.35, 1.0),
            align=TextNode.ACenter,
        )

        next_idx = 0 if is_last else level_idx + 1
        next_label = "Play Again (Level 1)" if is_last else "Next Level"

        DirectButton(
            parent=panel,
            text=next_label,
            scale=0.07,
            pos=(0.0, 0.0, -0.02),
            frameColor=(0.15, 0.65, 0.25, 1.0),
            text_fg=(1.0, 1.0, 1.0, 1.0),
            command=on_select_level,
            extraArgs=[next_idx],
        )

        DirectButton(
            parent=panel,
            text="Back to 3D (R)",
            scale=0.055,
            pos=(-0.3, 0.0, -0.26),
            command=on_back_3d,
        )

        DirectButton(
            parent=panel,
            text="Main Menu (M)",
            scale=0.055,
            pos=(0.3, 0.0, -0.26),
            command=on_open_menu,
        )