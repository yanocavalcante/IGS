import numpy as np

from core.coordinate import Coordinate
from models.graphic_obj import GraphicObject
from models.obj_type import ObjectType


class Object3D(GraphicObject):
    def __init__(self, name: str, id: int, type: ObjectType, coords: list[Coordinate],
                 edges: list[tuple[int, int]], faces: list[tuple[int, int, int]] | None = None):
        if len(coords) < 2:
            raise ValueError("A 3D object needs at least two vertices.")
        if not edges:
            raise ValueError("A 3D object needs at least one edge.")

        super().__init__(name, id, type, coords)
        self.__edges = edges
        self.__faces: list[tuple[int, int, int]] = list(faces) if faces else []
        self.__visible_edges: list[list[Coordinate]] = []
        self.__visible_faces: list[tuple[list[Coordinate], list[np.ndarray]]] = []
        self.__face_normals: np.ndarray = np.empty((0, 3), dtype=float)
        self.__vertex_normals: np.ndarray = np.empty((0, 3), dtype=float)
        self.recompute_normals()

    @property
    def edges(self) -> list[tuple[int, int]]:
        return self.__edges

    @property
    def faces(self) -> list[tuple[int, int, int]]:
        return self.__faces

    @property
    def face_normals(self) -> np.ndarray:
        return self.__face_normals

    @property
    def vertex_normals(self) -> np.ndarray:
        return self.__vertex_normals

    @property
    def visible_edges(self) -> list[list[Coordinate]]:
        return self.__visible_edges

    @visible_edges.setter
    def visible_edges(self, value: list[list[Coordinate]]) -> None:
        self.__visible_edges = value

    @property
    def visible_faces(self) -> list[tuple[list[Coordinate], list[np.ndarray]]]:
        return self.__visible_faces

    @visible_faces.setter
    def visible_faces(self, value: list[tuple[list[Coordinate], list[np.ndarray]]]) -> None:
        self.__visible_faces = value

    def recompute_normals(self) -> None:
        """Computes unit face normals and averaged vertex normals in world space."""
        if not self.__faces:
            self.__face_normals = np.empty((0, 3), dtype=float)
            self.__vertex_normals = np.empty((0, 3), dtype=float)
            return

        pts = np.array([[c.x, c.y, c.z] for c in self.coords], dtype=float)
        tris = np.array(self.__faces, dtype=int)
        raw = np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]])
        lengths = np.linalg.norm(raw, axis=1, keepdims=True)
        self.__face_normals = np.divide(raw, lengths, out=np.zeros_like(raw), where=lengths > 1e-12)

        vertex_sums = np.zeros_like(pts)
        np.add.at(vertex_sums, tris[:, 0], self.__face_normals)
        np.add.at(vertex_sums, tris[:, 1], self.__face_normals)
        np.add.at(vertex_sums, tris[:, 2], self.__face_normals)
        v_lengths = np.linalg.norm(vertex_sums, axis=1, keepdims=True)
        self.__vertex_normals = np.divide(
            vertex_sums, v_lengths, out=np.zeros_like(vertex_sums), where=v_lengths > 1e-12
        )

    def draw(self, painter, vp_coords: list[Coordinate]) -> None:
        for p1, p2 in self.__visible_edges:
            painter.drawLine(round(p1.x), round(p1.y), round(p2.x), round(p2.y))
