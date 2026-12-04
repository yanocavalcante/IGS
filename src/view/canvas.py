from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from core.coordinate import Coordinate
from core.framebuffer import FrameBuffer
from core.projection import Projection
from models.object_3d import Object3D


class Canvas(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.__controller = controller
        self.__framebuffer = FrameBuffer(self.width(), self.height())
        self.__orientation_labels: list[tuple[int, int, str]] = []

    def paintEvent(self, event) -> None:
        self.__ensure_framebuffer()
        framebuffer = self.__framebuffer
        framebuffer.clear(QColor(200, 200, 200))
        viewport = self.__controller.viewport
        clip_rect = (
            round(viewport.xvpmin), round(viewport.yvpmin),
            round(viewport.xvpmax), round(viewport.yvpmax),
        )

        for obj in self.__controller.get_drawable_objects():
            self.__draw_object(obj, clip_rect)

        self.draw_frame()
        self.draw_orientation_reference()

        painter = QPainter(self)
        painter.drawImage(0, 0, framebuffer.image)
        painter.setPen(QPen(QColor(50, 50, 50), 1))
        for x, y, label in self.__orientation_labels:
            painter.drawText(x, y, label)

    def resizeEvent(self, event) -> None:
        self.__controller.resize_viewport(self.width(), self.height())
        self.__ensure_framebuffer()
        super().resizeEvent(event)

    def draw_frame(self):
        viewport = self.__controller.viewport
        corners = (
            Coordinate(viewport.xvpmin, viewport.yvpmin), Coordinate(viewport.xvpmax, viewport.yvpmin),
            Coordinate(viewport.xvpmax, viewport.yvpmax), Coordinate(viewport.xvpmin, viewport.yvpmax),
        )
        for start, end in zip(corners, corners[1:] + corners[:1]):
            self.__framebuffer.draw_line(start, end, QColor(255, 0, 0), use_zbuffer=False)

    def draw_orientation_reference(self) -> None:
        """Draws the world axes projected by the current camera orientation. Implemented using Generative AI"""
        viewport = self.__controller.viewport
        origin_x = viewport.xvpmin + 45
        origin_y = viewport.yvpmax - 45
        axis_length = 28
        axes = (
            ("X", Coordinate(1, 0, 0), QColor(220, 60, 60)),
            ("Y", Coordinate(0, 1, 0), QColor(50, 150, 70)),
            ("Z", Coordinate(0, 0, 1), QColor(60, 100, 220)),
        )

        self.__orientation_labels = [(round(origin_x - 28), round(origin_y - 34), "View axes")]

        for label, axis, color in axes:
            projected = Projection.parallel(axis, self.__controller.window)
            magnitude = (projected.x ** 2 + projected.y ** 2) ** 0.5
            if magnitude < 1e-9:
                continue

            end_x = origin_x + axis_length * projected.x / magnitude
            end_y = origin_y - axis_length * projected.y / magnitude
            self.__framebuffer.draw_line(
                Coordinate(origin_x, origin_y), Coordinate(end_x, end_y), color, use_zbuffer=False
            )
            self.__orientation_labels.append((round(end_x + 3), round(end_y - 3), label))

    def __ensure_framebuffer(self):
        if self.__framebuffer.width != self.width() or self.__framebuffer.height != self.height():
            self.__framebuffer = FrameBuffer(self.width(), self.height())

    def __draw_object(self, obj, clip_rect: tuple[int, int, int, int]) -> None:
        color = obj.color

        if isinstance(obj, Object3D) and obj.visible_faces:
            base_color = color
            ambient = self.__controller.ambient_intensity
            diffuse = self.__controller.diffuse_intensity
            specular = self.__controller.specular_intensity
            if self.__controller.world_light:
                world_up = Coordinate(0.0, 1.0, 0.0)
                view_up = Projection.view_space(world_up, self.__controller.window)
                n = float((view_up[0]**2 + view_up[1]**2 + view_up[2]**2) ** 0.5)
                light_dir = (float(view_up[0]/n), float(view_up[1]/n), float(view_up[2]/n))
            else:
                light_dir = (0.37904902, 0.53066863, 0.75809804)
            for face, normals in obj.visible_faces:
                self.__framebuffer.draw_phong_polygon(face, normals, base_color, ambient, diffuse, specular, light_dir=light_dir, clip_rect=clip_rect)

            return

        for start, end in obj.visible_edges:
            self.__framebuffer.draw_line(start, end, color, clip_rect=clip_rect)
