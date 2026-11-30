from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from core.coordinate import Coordinate
from core.framebuffer import FrameBuffer
from core.projection import Projection
from models.object_3d import Object3D
from models.bezier_surface import BezierSurface
from models.bspline_surface import BSplineSurface
from models.point import Point
from models.wireframe import Wireframe


class Canvas(QWidget):
    def __init__(self, controller) -> None:
        super().__init__()
        self.__controller = controller
        self.__framebuffer: FrameBuffer | None = None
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

        for obj, vp_coords in self.__controller.get_drawable_objects():
            self.__draw_object(obj, vp_coords, clip_rect)

        self.draw_frame()
        self.draw_orientation_reference()

        painter = QPainter(self)
        painter.drawImage(0, 0, framebuffer.image)
        painter.setPen(QPen(QColor(50, 50, 50), 1))
        for x, y, label in self.__orientation_labels:
            painter.drawText(x, y, label)

    def resizeEvent(self, event) -> None:
        self.__controller.resize_viewport(self.width(), self.height())
        self.__framebuffer = None
        super().resizeEvent(event)

    def draw_frame(self):
        viewport = self.__controller.viewport
        corners = (
            Coordinate(viewport.xvpmin, viewport.yvpmin), Coordinate(viewport.xvpmax, viewport.yvpmin),
            Coordinate(viewport.xvpmax, viewport.yvpmax), Coordinate(viewport.xvpmin, viewport.yvpmax),
        )
        self.__framebuffer.draw_polygon(list(corners), QColor(255, 0, 0), fill=False, use_zbuffer=False)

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

    def __ensure_framebuffer(self) -> None:
        if self.__framebuffer is None or self.__framebuffer.width != self.width() or self.__framebuffer.height != self.height():
            self.__framebuffer = FrameBuffer(self.width(), self.height())

    def __draw_object(self, obj, vp_coords: list[Coordinate],
                      clip_rect: tuple[int, int, int, int]) -> None:
        color = QColor(255, 0, 0)
        if isinstance(obj, Point):
            if vp_coords:
                p = vp_coords[0]
                self.__framebuffer.draw_pixel(round(p.x), round(p.y), color, z=p.z, clip_rect=clip_rect)
            return
        if isinstance(obj, Wireframe):
            self.__framebuffer.draw_polygon(vp_coords, color, fill=obj.filled, clip_rect=clip_rect)
            return
        if isinstance(obj, Object3D):
            if obj.visible_faces:
                base_color = QColor(220, 60, 60)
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
                    self.__framebuffer.draw_phong_polygon(
                        face, normals, base_color, ambient, diffuse, specular,
                        light_dir=light_dir, clip_rect=clip_rect
                    )
                return
            for start, end in obj.visible_edges:
                self.__framebuffer.draw_line(start, end, color, clip_rect=clip_rect)
            return
        if isinstance(obj, (BezierSurface, BSplineSurface)):
            for start, end in obj.visible_edges:
                self.__framebuffer.draw_line(start, end, color, clip_rect=clip_rect)
            return
        for start, end in zip(vp_coords, vp_coords[1:]):
            self.__framebuffer.draw_line(start, end, color, clip_rect=clip_rect)
