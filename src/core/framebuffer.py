from math import floor

import numpy as np
from PyQt6.QtGui import QColor, QImage


class FrameBuffer:
    def __init__(self, width: int, height: int, background: QColor | None = None) -> None:
        w, h = max(1, width), max(1, height)
        self.__color_buffer = np.empty((h, w, 4), dtype=np.uint8)
        self.__image = QImage(
            self.__color_buffer.data, w, h, w * 4, QImage.Format.Format_RGB32
        )
        self.__zbuffer = np.full((h, w), np.inf, dtype=float)
        self.clear(background or QColor(200, 200, 200))

    @property
    def image(self) -> QImage:
        return self.__image

    @property
    def zbuffer(self) -> np.ndarray:
        return self.__zbuffer

    @property
    def width(self) -> int:
        return self.__image.width()

    @property
    def height(self) -> int:
        return self.__image.height()

    def clear(self, color: QColor) -> None:
        self.__color_buffer[:] = (color.blue(), color.green(), color.red(), 255)
        self.__zbuffer.fill(np.inf)

    def draw_pixel(self, x: int, y: int, color: QColor, z: float | None = None,
                   clip_rect: tuple[int, int, int, int] | None = None) -> None:
        self.__write_pixel(x, y, (color.blue(), color.green(), color.red(), 255), z, clip_rect)

    def __write_pixel(self, x: int, y: int, bgra: tuple[int, int, int, int], z: float | None,
                      clip_rect: tuple[int, int, int, int] | None = None) -> None:
        min_x, min_y, max_x, max_y = self.__bounds(clip_rect)
        if min_x <= x <= max_x and min_y <= y <= max_y:
            if z is None or z <= self.__zbuffer[y, x]:
                if z is not None:
                    self.__zbuffer[y, x] = z
                self.__color_buffer[y, x] = bgra

    def __bounds(self, clip_rect: tuple[int, int, int, int] | None) -> tuple[int, int, int, int]:
        if clip_rect is None:
            return 0, 0, self.width - 1, self.height - 1
        min_x, min_y, max_x, max_y = clip_rect
        return max(0, min_x), max(0, min_y), min(self.width - 1, max_x), min(self.height - 1, max_y)

    def draw_line(self, start, end, color: QColor, use_zbuffer: bool = True,
                  clip_rect: tuple[int, int, int, int] | None = None) -> None:
        """Bresenham's algorithm with optional linear z interpolation for Z-buffering."""
        x0, y0 = round(start.x), round(start.y)
        x1, y1 = round(end.x), round(end.y)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        step_x = 1 if x0 < x1 else -1
        step_y = 1 if y0 < y1 else -1
        error = dx + dy

        steps = max(abs(x1 - x0), abs(y1 - y0))
        z = start.z
        z_step = (end.z - start.z) / steps if (use_zbuffer and steps > 0) else 0.0
        bgra = (color.blue(), color.green(), color.red(), 255)

        while True:
            self.__write_pixel(x0, y0, bgra, z if use_zbuffer else None, clip_rect)
            if x0 == x1 and y0 == y1:
                return
            twice_error = 2 * error
            if twice_error >= dy:
                error += dy
                x0 += step_x
            if twice_error <= dx:
                error += dx
                y0 += step_y
            z += z_step

    def draw_aligned_trapezoid(self, top_left, top_right, bottom_left, bottom_right, color: QColor) -> None:
        if top_left.y != top_right.y or bottom_left.y != bottom_right.y:
            raise ValueError("An aligned trapezoid needs horizontal bases.")
        self.__fill_polygon_scanlines([top_left, top_right, bottom_right, bottom_left], color)

    def draw_polygon(self, points, color: QColor, fill: bool = True, use_zbuffer: bool = True,
                     draw_edges: bool = True, clip_rect: tuple[int, int, int, int] | None = None) -> None:
        if len(points) < 2:
            return
        if fill and len(points) >= 3:
            self.__fill_polygon_scanlines(points, color, clip_rect=clip_rect)

        if not draw_edges:
            return
        for start, end in zip(points, points[1:]):
            self.draw_line(start, end, color, use_zbuffer=use_zbuffer, clip_rect=clip_rect)
        if len(points) >= 3:
            self.draw_line(points[-1], points[0], color, use_zbuffer=use_zbuffer, clip_rect=clip_rect)

    def draw_phong_polygon(
        self,
        points,
        normals,
        base_color: QColor,
        ambient: float,
        diffuse: float,
        specular: float,
        light_dir: tuple[float, float, float] = (0.37904902, 0.53066863, 0.75809804),
        view_dir: tuple[float, float, float] = (0.0, 0.0, 1.0),
        shininess: int = 32,
        clip_rect: tuple[int, int, int, int] | None = None,
    ) -> None:
        """Rasterizes a polygon with Z-buffering and per-pixel Phong shading."""
        if len(points) < 3:
            return

        # Edge intersections carry depth and normals interpolated along each edge.
        min_x, min_y, max_x, max_y = self.__bounds(clip_rect)
        scanlines = self.__collect_scanlines(points, normals, min_y, max_y)
        z_horizontal_increment = self.__horizontal_z_increment(points)

        # Unit light and view vectors make dot products depend only on direction.
        lx, ly, lz = light_dir
        l_len = (lx * lx + ly * ly + lz * lz) ** 0.5
        if l_len > 1e-12:
            lx, ly, lz = lx / l_len, ly / l_len, lz / l_len
        vx, vy, vz = view_dir
        v_len = (vx * vx + vy * vy + vz * vz) ** 0.5
        if v_len > 1e-12:
            vx, vy, vz = vx / v_len, vy / v_len, vz / v_len
        base_r, base_g, base_b = base_color.red(), base_color.green(), base_color.blue()

        for screen_y, intersections in scanlines.items():
            # Sorted intersection pairs delimit the interior spans of this row.
            intersections.sort(key=lambda intersection: intersection[0])
            z_row = self.__zbuffer[screen_y]
            color_row = self.__color_buffer[screen_y]
            for left, right in zip(intersections[::2], intersections[1::2]):
                left_x, left_z, left_nx, left_ny, left_nz = left
                right_x, _, right_nx, right_ny, right_nz = right
                start_x = max(min_x, floor(left_x))
                end_x = min(max_x, floor(right_x))
                if start_x > end_x:
                    continue

                span_dx = right_x - left_x
                # Shift depth from the exact edge to the first pixel after clipping.
                z_start = left_z - (left_x - start_x) * z_horizontal_increment
                count = end_x - start_x + 1

                if count > 4:
                    # Process longer spans in NumPy, shading only pixels that pass the Z test.
                    offsets = np.arange(count, dtype=float)
                    zs = z_start + offsets * z_horizontal_increment
                    z_slice = z_row[start_x:end_x + 1]
                    mask = zs <= z_slice
                    if not mask.any():
                        continue
                    z_slice[mask] = zs[mask]

                    if span_dx > 1e-9:
                        ts = np.clip((start_x + offsets[mask] - left_x) / span_dx, 0.0, 1.0)
                    else:
                        ts = 0.0
                    nx = left_nx + ts * (right_nx - left_nx)
                    ny = left_ny + ts * (right_ny - left_ny)
                    nz = left_nz + ts * (right_nz - left_nz)
                    # Interpolated normals must be normalized again before lighting.
                    inv_len = 1.0 / np.sqrt(np.maximum(nx * nx + ny * ny + nz * nz, 1e-18))
                    nx *= inv_len
                    ny *= inv_len
                    nz *= inv_len

                    ndotl = np.maximum(0.0, nx * lx + ny * ly + nz * lz)
                    # Phong uses R = 2(N·L)N - L; shininess controls the highlight width.
                    rdotv = np.maximum(
                        0.0,
                        (2.0 * ndotl * nx - lx) * vx
                        + (2.0 * ndotl * ny - ly) * vy
                        + (2.0 * ndotl * nz - lz) * vz,
                    )
                    spec = np.where(ndotl > 0.0, rdotv ** shininess, 0.0) * specular
                    diff = ambient + diffuse * ndotl

                    # Ambient and diffuse tint the base color; specular adds white in BGRA order.
                    vis_colors = np.empty((int(mask.sum()), 4), dtype=np.uint8)
                    vis_colors[:, 0] = np.clip(base_b * diff + 255.0 * spec, 0.0, 255.0)
                    vis_colors[:, 1] = np.clip(base_g * diff + 255.0 * spec, 0.0, 255.0)
                    vis_colors[:, 2] = np.clip(base_r * diff + 255.0 * spec, 0.0, 255.0)
                    vis_colors[:, 3] = 255
                    color_row[start_x:end_x + 1][mask] = vis_colors
                else:
                    # Short spans use the same lighting per pixel, avoiding array setup overhead.
                    z = z_start
                    for x in range(start_x, end_x + 1):
                        if z <= z_row[x]:
                            z_row[x] = z
                            t = min(1.0, max(0.0, (x - left_x) / span_dx)) if span_dx > 1e-9 else 0.0
                            nx = left_nx + t * (right_nx - left_nx)
                            ny = left_ny + t * (right_ny - left_ny)
                            nz = left_nz + t * (right_nz - left_nz)
                            n_len = (nx * nx + ny * ny + nz * nz) ** 0.5
                            if n_len > 1e-9:
                                nx, ny, nz = nx / n_len, ny / n_len, nz / n_len
                            ndotl = max(0.0, nx * lx + ny * ly + nz * lz)
                            if ndotl > 0.0:
                                rdotv = max(
                                    0.0,
                                    (2.0 * ndotl * nx - lx) * vx
                                    + (2.0 * ndotl * ny - ly) * vy
                                    + (2.0 * ndotl * nz - lz) * vz,
                                )
                                spec = specular * (rdotv ** shininess)
                            else:
                                spec = 0.0
                            diff = ambient + diffuse * ndotl
                            color_row[x] = (
                                min(255, int(base_b * diff + 255.0 * spec)),
                                min(255, int(base_g * diff + 255.0 * spec)),
                                min(255, int(base_r * diff + 255.0 * spec)),
                                255,
                            )
                        z += z_horizontal_increment

    def __collect_scanlines(self, points, normals, min_y: int, max_y: int) -> dict[int, list[tuple]]:
        scanlines: dict[int, list[tuple]] = {}
        height = self.height
        n_pts = len(points)
        for i in range(n_pts):
            nxt = (i + 1) % n_pts
            start, end = points[i], points[nxt]
            if start.y == end.y:
                continue

            start_y, end_y = height - start.y, height - end.y
            if normals is not None:
                start_n, end_n = normals[i], normals[nxt]
                if start_y < end_y:
                    start, end = end, start
                    start_y, end_y = end_y, start_y
                    start_n, end_n = end_n, start_n
            elif start_y < end_y:
                start, end = end, start
                start_y, end_y = end_y, start_y

            delta_y = start_y - end_y
            x_increment = (end.x - start.x) / delta_y
            z_increment = (end.z - start.z) / delta_y
            scan_y = floor(start_y)
            offset = start_y - scan_y

            # Eq. 10.1: initializes the edge at floor(y2), including its x and z offsets.
            x = start.x + offset * x_increment
            z = start.z + offset * z_increment

            if normals is not None:
                nx_inc = float(end_n[0] - start_n[0]) / delta_y
                ny_inc = float(end_n[1] - start_n[1]) / delta_y
                nz_inc = float(end_n[2] - start_n[2]) / delta_y
                nx = float(start_n[0]) + offset * nx_inc
                ny = float(start_n[1]) + offset * ny_inc
                nz = float(start_n[2]) + offset * nz_inc
                while scan_y > end_y:
                    screen_y = height - scan_y
                    if screen_y > max_y:
                        break
                    if screen_y >= min_y:
                        scanlines.setdefault(screen_y, []).append((x, z, nx, ny, nz))
                    x += x_increment
                    z += z_increment
                    nx += nx_inc
                    ny += ny_inc
                    nz += nz_inc
                    scan_y -= 1
            else:
                while scan_y > end_y:
                    screen_y = height - scan_y
                    if screen_y > max_y:
                        break
                    if screen_y >= min_y:
                        scanlines.setdefault(screen_y, []).append((x, z))
                    # Eq. 10.2: advances the edge tracker to the next lower scanline.
                    x += x_increment
                    z += z_increment
                    scan_y -= 1
        return scanlines

    def __fill_polygon_scanlines(self, points, color: QColor,
                                 clip_rect: tuple[int, int, int, int] | None = None) -> None:
        min_x, min_y, max_x, max_y = self.__bounds(clip_rect)
        scanlines = self.__collect_scanlines(points, None, min_y, max_y)
        z_horizontal_increment = self.__horizontal_z_increment(points)
        bgra = (color.blue(), color.green(), color.red(), 255)

        for screen_y, intersections in scanlines.items():
            intersections.sort(key=lambda intersection: intersection[0])
            z_row = self.__zbuffer[screen_y]
            color_row = self.__color_buffer[screen_y]
            for (left_x, left_z), (right_x, _) in zip(intersections[::2], intersections[1::2]):
                start_x = max(min_x, floor(left_x))
                end_x = min(max_x, floor(right_x))
                if start_x > end_x:
                    continue

                # Eq. 10.4: adjusts the edge z to the first visible pixel of the scanline.
                z = left_z - (left_x - start_x) * z_horizontal_increment
                for x in range(start_x, end_x + 1):
                    if z <= z_row[x]:
                        z_row[x] = z
                        color_row[x] = bgra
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
