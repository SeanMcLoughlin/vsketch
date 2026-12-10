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
    QToolButton,
    QWidget,
)

import vsketch
from vsketch.randomize import describe as describe_random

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


_LABEL = re.compile(r"^([^:<>]{1,30}):\s")


def _tooltip(description: str) -> str:
    """Description as rich text, so Qt word-wraps the tooltip. Blank lines
    separate paragraphs, single newlines break lines, and a short label at
    the start of a line ("Small:", "dither:") is shown in bold."""
    paragraphs = []
    for para in description.strip().split("\n\n"):
        lines = []
        for line in para.split("\n"):
            line = html.escape(" ".join(line.split()))
            lines.append(_LABEL.sub(r"<b>\1</b>: ", line))
        if any(lines):
            paragraphs.append("<p>" + "<br>".join(l for l in lines if l) + "</p>")
    return "".join(paragraphs)


def _beautify(name: str) -> str:
    """Concert variable name to a user friendly string."""
    return name.replace("_", " ").title()


class ParamsWidget(QGroupBox):
    paramUpdated = Signal()
    # A parameter changed by hand (edited, reset or locked), by name.
    paramEdited = Signal(str)

    def __init__(self, *args, **kwargs):
        super().__init__("Parameters", *args, **kwargs)

        self._widgets: Dict[str, Any] = {}
        self._resets: Dict[str, Any] = {}
        self._locks: Dict[str, Any] = {}

        # layout
        self._layout = QFormLayout()
        self.setLayout(self._layout)

    def set_params(self, params: Mapping[str, vsketch.Param]) -> None:
        # clean up
        while self._layout.rowCount() > 0:
            self._layout.removeRow(0)
        self._widgets.clear()
        self._resets.clear()
        self._locks.clear()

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

            # reset button: back to the declared value, greyed out while there
            reset = QToolButton()
            reset.setText("\u21ba")
            reset.setAutoRaise(True)
            reset.setToolTip(f"Reset to the default value ({param.default})")
            reset.clicked.connect(lambda _=False, n=name: self.reset_param(n))  # type: ignore
            # noinspection PyUnresolvedReferences
            widget.value_changed.connect(lambda n=name: self._update_reset(n))  # type: ignore
            # noinspection PyUnresolvedReferences
            widget.value_changed.connect(lambda n=name: self.paramEdited.emit(n))  # type: ignore
            self._resets[name] = (param, reset)
            self._update_reset(name)
            field = QWidget()
            field_layout = QHBoxLayout(field)
            field_layout.setContentsMargins(0, 0, 0, 0)
            field_layout.addWidget(widget, 1)
            field_layout.addWidget(reset)
            # lock: keep this parameter out of randomization
            if describe_random(param) != "never randomized":
                lock = QToolButton()
                lock.setCheckable(True)
                lock.setAutoRaise(True)
                lock.setText("\U0001f513")
                lock.setToolTip("Lock: Randomize leaves this parameter alone")
                lock.toggled.connect(lambda on, n=name: self._on_lock(n, on))  # type: ignore
                self._locks[name] = lock
                field_layout.addWidget(lock)

            # update the widget
            self._widgets[name] = widget
            text = _beautify(name)
            if param.unit != "":
                text += f" ({param.unit})"
            label = QLabel(text + ":")
            description = getattr(param, "description", "")
            description += "\n\nRandomize: " + describe_random(param) + "."
            if description:
                tip = _tooltip(description)
                label.setToolTip(tip)
                widget.setToolTip(tip)
            self._layout.addRow(label, field)

    def update_from_param(self):
        for name, widget in self._widgets.items():
            widget.blockSignals(True)
            widget.update_from_param()
            widget.blockSignals(False)
            self._update_reset(name)

    def reset_param(self, name: str) -> None:
        """Put a param back to its declared value and redraw."""
        param, _ = self._resets[name]
        param.set_value(param.default)
        widget = self._widgets[name]
        widget.blockSignals(True)
        widget.update_from_param()
        widget.blockSignals(False)
        self._update_reset(name)
        self.paramEdited.emit(name)
        self.emitParamUpdated()

    @property
    def locked(self) -> set:
        return {name for name, lock in self._locks.items() if lock.isChecked()}

    def _on_lock(self, name: str, on: bool) -> None:
        self._locks[name].setText("\U0001f512" if on else "\U0001f513")
        if on:
            # locking keeps the value you see
            self.paramEdited.emit(name)

    def _update_reset(self, name: str) -> None:
        param, reset = self._resets[name]
        reset.setEnabled(param.value != param.default)

    # def set_param_set(self, param_set: Mapping[str, Any]) -> None:
    #     for name, value in param_set.items():
    #         if name in self._widgets and hasattr(self._widgets[name], "set_value"):
    #             self._widgets[name].set_value(value)

    def emitParamUpdated(self) -> None:
        # noinspection PyUnresolvedReferences
        self.paramUpdated.emit()  # type: ignore
