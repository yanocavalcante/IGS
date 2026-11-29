from math import floor

from PyQt6.QtGui import QColor, QImage


class FrameBuffer:
    def __init__(self, width: int, height: int, background: QColor | None = None) -> None:
        self.__image = QImage(max(1, width), max(1, height), QImage.Format.Format_RGB32)
        self.clear(background or QColor(200, 200, 200))

    @property
    def image(self) -> QImage:
        return self.__image

    @property
    def width(self) -> int:
        return self.__image.width()

    @property
    def height(self) -> int:
        return self.__image.height()

    def clear(self, color: QColor) -> None:
        self.__image.fill(color)

    def draw_pixel(self, x: int, y: int, color: QColor) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.__image.setPixelColor(x, y, color)

    def draw_line(self, start, end, color: QColor) -> None:
        """Bresenham's algorithm."""
        x0, y0 = round(start.x), round(start.y)
        x1, y1 = round(end.x), round(end.y)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        step_x = 1 if x0 < x1 else -1
        step_y = 1 if y0 < y1 else -1
        error = dx + dy

        while True:
            self.draw_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            twice_error = 2 * error
            if twice_error >= dy:
                error += dy
                x0 += step_x
            if twice_error <= dx:
                error += dx
                y0 += step_y

    def draw_aligned_trapezoid(self, top_left, top_right, bottom_left, bottom_right, color: QColor) -> None:
        if top_left.y != top_right.y or bottom_left.y != bottom_right.y:
            raise ValueError("An aligned trapezoid needs horizontal bases.")
        self.__fill_polygon_scanlines([top_left, top_right, bottom_right, bottom_left], color)

    def draw_polygon(self, points, color: QColor, fill: bool = True) -> None:
        if len(points) < 2:
            return
        if fill and len(points) >= 3:
            self.__fill_polygon_scanlines(points, color)

        for start, end in zip(points, points[1:]):
            self.draw_line(start, end, color)
        if len(points) >= 3:
            self.draw_line(points[-1], points[0], color)

    def __draw_span(self, start_x: int, end_x: int, y: int, color: QColor) -> None:
        for x in range(start_x, end_x + 1):
            self.draw_pixel(x, y, color)

    def __fill_polygon_scanlines(self, points, color: QColor) -> None:
        scanlines: dict[int, list[tuple[float, float]]] = {}
        for start, end in zip(points, points[1:] + points[:1]):
            if start.y == end.y:
                continue

            # The equations use a lower-left origin. QImage uses a top-left one,
            # so only the y axis is reflected while edge values are calculated.
            start_y, end_y = self.height - start.y, self.height - end.y
            if start_y < end_y:
                start, end = end, start
                start_y, end_y = end_y, start_y

            delta_y = start_y - end_y
            delta_x = end.x - start.x
            delta_z = end.z - start.z
            x_increment = delta_x / delta_y
            z_increment = delta_z / delta_y
            scan_y = floor(start_y)

            # Eq. 10.1: initializes the edge at floor(y2), including its x and z offsets.
            x = start.x - (start_y - scan_y) * x_increment
            z = start.z - (start_y - scan_y) * z_increment
            while scan_y > end_y:
                screen_y = self.height - scan_y
                scanlines.setdefault(screen_y, []).append((x, z))

                # Eq. 10.2: advances the edge tracker to the next lower scanline.
                x += x_increment
                z += z_increment
                scan_y -= 1

        z_horizontal_increment = self.__horizontal_z_increment(points)
        
        for screen_y, intersections in scanlines.items():
            intersections.sort(key=lambda intersection: intersection[0])
            for (left_x, left_z), (right_x, _) in zip(intersections[::2], intersections[1::2]):
                first_x = floor(left_x)

                # Eq. 10.4: adjusts the edge z to the first pixel of the scanline.
                z = left_z - (left_x - first_x) * z_horizontal_increment
                for x in range(first_x, floor(right_x) + 1):
                    self.draw_pixel(x, screen_y, color)
                    # Eq. 10.3: increments z between horizontally adjacent pixels.
                    z += z_horizontal_increment

    @staticmethod
    def __horizontal_z_increment(points) -> float:
        """Returns -xn / zn (Eq. 10.3), or zero for a vertical normal."""
        origin = points[0]
        for index in range(1, len(points) - 1):
            first, second = points[index], points[index + 1]
            ux, uy, uz = first.x - origin.x, first.y - origin.y, first.z - origin.z
            vx, vy, vz = second.x - origin.x, second.y - origin.y, second.z - origin.z
            normal_x = uy * vz - uz * vy
            normal_z = ux * vy - uy * vx
            if abs(normal_z) > 1e-9:
                return -normal_x / normal_z
        return 0.0
