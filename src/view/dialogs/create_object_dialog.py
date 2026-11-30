from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)
from PyQt6.QtGui import QColor

from view.dialogs.line_dialog import LineDialog
from view.dialogs.point_dialog import PointDialog
from view.dialogs.wireframe_dialog import WireframeDialog
from view.dialogs.curve_dialog import CurveDialog
from view.dialogs.bspline_dialog import BSplineDialog
from view.dialogs.object_3d_dialog import Object3DDialog
from view.dialogs.bezier_surface_dialog import BezierSurfaceDialog
from view.dialogs.bspline_surface_dialog import BSplineSurfaceDialog

_COORD_DIALOGS = {
    "Point": PointDialog,
    "Line": LineDialog,
    "Wireframe": WireframeDialog,
    "Curve": CurveDialog,
    "B-Spline": BSplineDialog,
    "3D Object": Object3DDialog,
    "Bézier Surface": BezierSurfaceDialog,
    "B-Spline Surface": BSplineSurfaceDialog,
}

_COLORS = {
    "Red": QColor(220, 60, 60),
    "Blue": QColor(60, 100, 220),
    "Green": QColor(50, 150, 70),
    "Yellow": QColor(230, 180, 40),
    "Purple": QColor(150, 80, 180),
}

class CreateObjectDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Create New Object")

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.__name = QLineEdit()
        self.__name.setPlaceholderText("e.g. MyFirstObject")
        form.addRow("Name:", self.__name)

        self.__type = QComboBox()
        self.__type.addItems(list(_COORD_DIALOGS.keys()))
        form.addRow("Type:", self.__type)

        self.__color = QComboBox()
        self.__color.addItems(list(_COLORS.keys()))
        form.addRow("Color:", self.__color)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(buttons)

        self.__result: dict | None = None

    def get_object_dict(self) -> dict | None:
        if self.exec() != QDialog.DialogCode.Accepted:
            return None

        name = self.__name.text().strip()
        obj_type = self.__type.currentText()

        if not name:
            QMessageBox.warning(self, "IGS", "Set a name for the new object!")
            return None

        coord_dialog_class = _COORD_DIALOGS[obj_type]
        coord_dialog = coord_dialog_class(self.parent())

        if coord_dialog.exec() != QDialog.DialogCode.Accepted:
            return None

        result = {
            "Name": name,
            "Type": obj_type,
            "Coords": coord_dialog.get_coords(),
            "Color": _COLORS[self.__color.currentText()],
        }
        if obj_type == "3D Object":
            result["Edges"] = coord_dialog.get_edges()
        elif obj_type == "B-Spline Surface":
            result["Rows"], result["Cols"] = coord_dialog.get_dimensions()
        return result
