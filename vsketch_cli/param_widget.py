import html
import math
import re
from typing import Any, Dict, Mapping

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QWidget,
)

import vsketch

_MAX_INT = (2**31) - 1
_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class ChoiceParamWidget(QComboBox):
    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param
        if param.choices is not None:
            for choice in param.choices:
                self.addItem(str(choice), choice)
        self.setCurrentText(str(param.value))
        self.currentTextChanged.connect(self.update_param)  # type: ignore

    def update_param(self) -> None:
        self._param.set_value_with_validation(self.currentData())
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()  # type: ignore

    def update_from_param(self) -> None:
        self.setCurrentText(str(self._param.value))


class IntParamWidget(QSpinBox):
    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param

        if param.step is not None:
            self.setSingleStep(int(param.step))
        self.setRange(
            int(param.min) if param.min is not None else -_MAX_INT,
            int(param.max) if param.max is not None else _MAX_INT,
        )

        self.setValue(int(param.value))
        self.valueChanged.connect(self.update_param)  # type: ignore

    def update_param(self) -> None:
        self._param.set_value_with_validation(self.value())
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()  # type: ignore

    def update_from_param(self) -> None:
        self.setValue(int(self._param.value))


class FloatParamWidget(QDoubleSpinBox):
    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param
        val = float(param.value)
        if param.decimals is not None:
            decimals = param.decimals
        elif val == 0.0:
            decimals = 1
        else:
            decimals = max(1, 1 - math.floor(math.log10(abs(val))))
        self.setDecimals(decimals)
        if param.step is not None:
            self.setSingleStep(param.step)
        else:
            self.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
            self.setSingleStep(val / 10)
        self.setRange(
            float(param.min) if param.min is not None else -1e100,
            float(param.max) if param.max is not None else 1e100,
        )

        self.setValue(val)
        self.valueChanged.connect(self.update_param)  # type: ignore

    def update_param(self):
        self._param.set_value_with_validation(self.value())
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()

    def update_from_param(self) -> None:
        self.setValue(float(self._param.value))


class TextParamWidget(QTextEdit):
    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param

        self.setText(str(param.value))
        self.textChanged.connect(self.update_param)  # type: ignore

    def update_param(self):
        self._param.set_value_with_validation(self.toPlainText())  # type: ignore
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()

    def update_from_param(self) -> None:
        self.setText(str(self._param.value))


class ColorParamWidget(QWidget):
    """Swatch button plus hex field for string params holding a ``#rrggbb``
    color. The swatch opens a color dialog that updates the sketch live;
    cancelling it restores the previous color."""

    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param

        self._swatch = QPushButton()
        self._swatch.setFixedWidth(40)
        self._swatch.clicked.connect(self.open_dialog)  # type: ignore
        self._edit = QLineEdit()
        self._edit.editingFinished.connect(self.update_from_text)  # type: ignore

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._swatch)
        layout.addWidget(self._edit)
        self.setLayout(layout)

        self.update_from_param()

    def open_dialog(self) -> None:
        original = str(self._param.value)
        dialog = QColorDialog(QColor(original), self)
        dialog.currentColorChanged.connect(  # type: ignore
            lambda color: self.set_color(color.name())
        )
        if not dialog.exec():
            self.set_color(original)
        else:
            self.set_color(dialog.selectedColor().name())
        dialog.deleteLater()

    def update_from_text(self) -> None:
        text = self._edit.text().strip()
        if _HEX_COLOR.match(text):
            self.set_color(text)
        else:
            self.update_from_param()

    def set_color(self, color: str) -> None:
        if color.lower() == str(self._param.value).lower():
            return
        self._param.set_value_with_validation(color)
        self.update_from_param()
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()  # type: ignore

    def update_from_param(self) -> None:
        color = str(self._param.value)
        self._edit.setText(color)
        self._swatch.setStyleSheet(f"background-color: {color}; border: 1px solid #888;")


class BoolParamWidget(QCheckBox):
    value_changed = Signal()

    def __init__(self, param: vsketch.Param, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._param = param

        self.setChecked(bool(param.value))
        self.stateChanged.connect(self.update_param)  # type: ignore

    def update_param(self):
        self._param.set_value_with_validation(self.isChecked())
        # noinspection PyUnresolvedReferences
        self.value_changed.emit()

    def update_from_param(self) -> None:
        self.setChecked(bool(self._param.value))


def _tooltip(description: str) -> str:
    """Description as rich text, so Qt word-wraps the tooltip. Blank lines
    separate paragraphs."""
    paragraphs = [p.strip() for p in description.strip().split("\n\n") if p.strip()]
    return "".join(f"<p>{html.escape(' '.join(p.split()))}</p>" for p in paragraphs)


def _beautify(name: str) -> str:
    """Concert variable name to a user friendly string."""
    return name.replace("_", " ").title()


class ParamsWidget(QGroupBox):
    paramUpdated = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__("Parameters", *args, **kwargs)

        self._widgets: Dict[str, Any] = {}

        # layout
        self._layout = QFormLayout()
        self.setLayout(self._layout)

    def set_params(self, params: Mapping[str, vsketch.Param]) -> None:
        # clean up
        while self._layout.rowCount() > 0:
            self._layout.removeRow(0)
        self._widgets.clear()

        # hide if empty
        self.setVisible(len(params) > 0)

        # create new widgets
        for name, param in params.items():
            if param.choices is not None:
                widget: Any = ChoiceParamWidget(param)
            elif param.type is int:
                widget = IntParamWidget(param)
            elif param.type is float:
                widget = FloatParamWidget(param)
            elif param.type is bool:
                widget = BoolParamWidget(param)
            elif param.type is str and _HEX_COLOR.match(str(param.value)):
                widget = ColorParamWidget(param)
            else:
                widget = TextParamWidget(param)

            # noinspection PyUnresolvedReferences
            widget.value_changed.connect(self.emitParamUpdated)  # type: ignore

            # update the widget
            self._widgets[name] = widget
            text = _beautify(name)
            if param.unit != "":
                text += f" ({param.unit})"
            label = QLabel(text + ":")
            description = getattr(param, "description", "")
            if description:
                tip = _tooltip(description)
                label.setToolTip(tip)
                widget.setToolTip(tip)
            self._layout.addRow(label, widget)

    def update_from_param(self):
        for widget in self._widgets.values():
            widget.blockSignals(True)
            widget.update_from_param()
            widget.blockSignals(False)

    # def set_param_set(self, param_set: Mapping[str, Any]) -> None:
    #     for name, value in param_set.items():
    #         if name in self._widgets and hasattr(self._widgets[name], "set_value"):
    #             self._widgets[name].set_value(value)

    def emitParamUpdated(self) -> None:
        # noinspection PyUnresolvedReferences
        self.paramUpdated.emit()  # type: ignore
