from abc import ABC, abstractmethod
from PyQt6.QtGui import QColor
from core.coordinate import Coordinate
from models.obj_type import ObjectType


class GraphicObject(ABC):
    @abstractmethod
    def __init__(self, name: str, id: int, type: ObjectType, coords: list[Coordinate]) -> None:
        self.__name = name
        self.__id = id
        self.__type = type
        self.__coords = coords
        self.__norm_coords = coords
        self.__color = QColor(255, 0, 0)

    @property
    def name(self) -> str:
        return self.__name

    @property
    def id(self) -> int:
        return self.__id

    @property
    def type(self) -> ObjectType:
        return self.__type

    @property
    def coords(self) -> list[Coordinate]:
        return self.__coords

    @coords.setter
    def coords(self, coords):
        self.__coords = coords

    @property
    def norm_coords(self) -> list[Coordinate]:
        return self.__norm_coords

    @norm_coords.setter
    def norm_coords(self, norm_coords):
        self.__norm_coords = norm_coords

    @property
    def color(self) -> QColor:
        return self.__color

    @color.setter
    def color(self, color: QColor) -> None:
        self.__color = QColor(color)

    @abstractmethod
    def draw(self, painter, vp_coords: list[Coordinate]) -> None:
        ...

    def center(self):
        sumX = 0
        sumY = 0
        for coord in self.coords:
            sumX += coord.x
            sumY += coord.y

        cx = sumX / len(self.coords)
        cy = sumY / len(self.coords)

        return cx, cy

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.__id}, name={self.__name!r})"
