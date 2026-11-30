from enum import Enum

import numpy as np
from core.coordinate import Coordinate


class ProjectionType(Enum):
    PARALLEL = 1
    PERSPECTIVE = 2


class Projection:
    """
    Projections from world space to the projection plane (UV coordinates).

    The camera is the one already defined by the Window: the rotations in
    `window.view_angles` align the VPN with the Z axis (steps 2 and 3 of the
    perspective algorithm), and the Window center is the VRP/CW, which lies
    on the projection plane.

    For perspective, the center of projection (COP) is virtual: it sits on
    the VPN line through the CW, `window.cop_distance` (d) behind the
    projection plane. Moving the COP closer (small d) gives a wide-angle look
    (strong convergence); moving it away (large d) gives a telephoto look,
    approaching the parallel projection as d grows.

    [IAGen] Perspective methods (view_space(), perspective_edge()) generated
    with the help of an LLM (see AIGen.md).
    """

    # Avoid the singularity at the COP; primitives crossing it are omitted.
    MIN_DEPTH = 0.01

    @staticmethod
    def view_rotation_matrix(window) -> np.ndarray:
        """Returns the 3x3 rotation matrix aligning world axes with view space."""
        angle_x, angle_y, angle_z = np.deg2rad(window.view_angles)

        cosine_x, sine_x = np.cos(angle_x), np.sin(angle_x)
        cosine_y, sine_y = np.cos(angle_y), np.sin(angle_y)
        cosine_z, sine_z = np.cos(angle_z), np.sin(angle_z)

        rotation_x = np.array([[1, 0, 0], [0, cosine_x, sine_x], [0, -sine_x, cosine_x]])
        rotation_y = np.array([[cosine_y, 0, -sine_y], [0, 1, 0], [sine_y, 0, cosine_y]])
        rotation_z = np.array([[cosine_z, sine_z, 0], [-sine_z, cosine_z, 0], [0, 0, 1]])

        return rotation_x @ rotation_y @ rotation_z

    @staticmethod
    def view_space(coord: Coordinate, window) -> np.ndarray:
        """Rotates the world so the VPN is aligned with Z. Returns (x, y, z)."""
        return np.array([coord.x, coord.y, coord.z]) @ Projection.view_rotation_matrix(window)

    @staticmethod
    def view_space_all(coords: list[Coordinate], window) -> np.ndarray:
        """Rotates a sequence of world Coordinates into view space as an (N, 3) array."""
        pts = np.array([[c.x, c.y, c.z] for c in coords], dtype=float)
        return pts @ Projection.view_rotation_matrix(window)

    @staticmethod
    def project_faces(view_verts: np.ndarray, view_normals: np.ndarray,
                      faces: list[tuple[int, int, int]],
                      window) -> list[tuple[list[Coordinate], list[np.ndarray]]]:
        """Projects both sides of each face, preserving its view-space normals."""
        perspective = window.projection is ProjectionType.PERSPECTIVE
        center = window.center
        d = window.cop_distance
        cop = np.array([center.x, center.y, center.z + d], dtype=float)
        projected_faces: list[tuple[list[Coordinate], list[np.ndarray]]] = []

        for i0, i1, i2 in faces:
            v0, v1, v2 = view_verts[i0], view_verts[i1], view_verts[i2]
            face_normals = (view_normals[i0], view_normals[i1], view_normals[i2])

            if perspective:
                if any(cop[2] - p[2] < Projection.MIN_DEPTH for p in (v0, v1, v2)):
                    continue
                projected_faces.append((
                    [Projection.__project_perspective_point(p, center, d, cop[2]) for p in (v0, v1, v2)],
                    list(face_normals),
                ))
            else:
                projected_faces.append((
                    [Coordinate(float(p[0]), float(p[1]), float(-p[2])) for p in (v0, v1, v2)],
                    list(face_normals),
                ))

        return projected_faces

    @staticmethod
    def __project_perspective_point(point: np.ndarray, center: Coordinate,
                                    d: float, cop_z: float) -> Coordinate:
        depth = float(cop_z - point[2])
        return Coordinate(
            float(center.x + (point[0] - center.x) * d / depth),
            float(center.y + (point[1] - center.y) * d / depth),
            depth,
        )

    @staticmethod
    def parallel(coord: Coordinate, window) -> Coordinate:
        x, y, z = Projection.view_space(coord, window)

        return Coordinate(float(x), float(y), float(-z))

    @staticmethod
    def perspective_edge(start: np.ndarray, end: np.ndarray, window) -> list[Coordinate]:
        """
        Projects an edge, given by its endpoints in view space, using the
        slides' special case (Eq. 6.2): with the COP translated to the origin
        and the projection plane at z = d, xp = x / (z / d) and yp = y / (z / d).

        The result is expressed in the plane's own UV coordinates (around the
        Window center), so the usual normalization applies. Edges touching or
        crossing the COP are omitted to avoid the projection singularity.
        """
        center = window.center
        d = window.cop_distance

        # Viewing along -Z: depth grows from the COP towards the objects.
        depth_start = center.z + d - start[2]
        depth_end = center.z + d - end[2]

        if depth_start < Projection.MIN_DEPTH or depth_end < Projection.MIN_DEPTH:
            return []

        return [
            Coordinate(float(center.x + (point[0] - center.x) * d / depth),
                       float(center.y + (point[1] - center.y) * d / depth),
                       float(depth))
            for point, depth in ((start, depth_start), (end, depth_end))
        ]
