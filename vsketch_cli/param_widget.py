import html
from decimal import Decimal
import math
import re
from typing import Any, Dict, Mapping

from PySide6.QtCore import Qt, Signal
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
    QVBoxLayout,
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
        if param.step is not None:
            # Show every digit the step can produce: a step of 0.05 needs 2
            # decimals even when the value (e.g. 1.0) alone would show only 1.
            step_decimals = max(0, -Decimal(str(param.step)).normalize().as_tuple().exponent)
            decimals = max(decimals, step_decimals)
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


class Section(QWidget):
    """A titled, collapsible block of parameter rows."""

    toggled = Signal(str, bool)  # title, collapsed

    def __init__(self, title: str, collapsed: bool):
        super().__init__()
        self.title = title
        self.count = 0
        self.locked = 0
        self.header = QToolButton()
        self.header.setCheckable(True)
        self.header.setChecked(not collapsed)
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.header.setStyleSheet("QToolButton { border: none; font-weight: bold; text-align: left; }")
        self.header.toggled.connect(self._on_toggled)  # type: ignore
        self.form = QFormLayout()
        self.body = QWidget()
        self.body.setLayout(self.form)
        self.body.setVisible(not collapsed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.header)
        layout.addWidget(self.body)
        self.refresh()

    def _on_toggled(self, expanded: bool) -> None:
        self.body.setVisible(expanded)
        self.refresh()
        self.toggled.emit(self.title, not expanded)  # type: ignore

    def refresh(self) -> None:
        self.header.setArrowType(
            Qt.ArrowType.DownArrow if self.header.isChecked() else Qt.ArrowType.RightArrow
        )
        text = f"{self.title}  ({self.count})"
        if self.locked:
            text += f"  \U0001f512{self.locked}"
        self.header.setText(text)


class ParamsWidget(QGroupBox):
    paramUpdated = Signal()
    # A parameter changed by hand (edited, reset or locked), by name.
    paramEdited = Signal(str)

    def __init__(self, *args, **kwargs):
        super().__init__("Parameters", *args, **kwargs)

        self._widgets: Dict[str, Any] = {}
        self._resets: Dict[str, Any] = {}
        self._locks: Dict[str, Any] = {}
        self._sections: Dict[str, Section] = {}
        self._lock_section: Dict[str, str] = {}
        # Sections left collapsed, kept across sketch reloads.
        self._collapsed: set = set()

        # layout: an Unlock all bar, then the sections
        self._layout = QVBoxLayout()
        self.setLayout(self._layout)
        self.unlock_btn = QPushButton("Unlock all")
        self.unlock_btn.setToolTip("Unlock every locked parameter, so Randomize can change them again")
        self.unlock_btn.clicked.connect(self.unlock_all)  # type: ignore
        self._layout.addWidget(self.unlock_btn)
        self._body = QVBoxLayout()
        self._body.setContentsMargins(0, 0, 0, 0)
        self._layout.addLayout(self._body)

    def unlock_all(self) -> None:
        for lock in self._locks.values():
            lock.setChecked(False)

    def _update_locked(self) -> None:
        for section in self._sections.values():
            section.locked = 0
        for name in self.locked:
            self._sections[self._lock_section[name]].locked += 1
        for section in self._sections.values():
            section.refresh()
        n = len(self.locked)
        self.unlock_btn.setText(f"Unlock all ({n})" if n else "Unlock all")
        self.unlock_btn.setEnabled(n > 0)

    def _on_section_toggled(self, title: str, collapsed: bool) -> None:
        (self._collapsed.add if collapsed else self._collapsed.discard)(title)

    def set_params(self, params: Mapping[str, vsketch.Param]) -> None:
        # clean up
        while self._body.count():
            item = self._body.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._widgets.clear()
        self._resets.clear()
        self._locks.clear()
        self._sections.clear()
        self._lock_section.clear()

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
            title = getattr(param, "group", "")
            if title not in self._sections:
                section = Section(title or "", title in self._collapsed)
                section.toggled.connect(self._on_section_toggled)  # type: ignore
                if not title:  # ungrouped parameters sit outside any section
                    section.header.setVisible(False)
                self._sections[title] = section
                self._body.addWidget(section)
            section = self._sections[title]
            section.form.addRow(label, field)
            section.count += 1
            self._lock_section[name] = title
            if name in self._locks:
                self._locks[name].toggled.connect(lambda _on: self._update_locked())  # type: ignore
        # ungrouped parameters first
        if "" in self._sections:
            self._body.removeWidget(self._sections[""])
            self._body.insertWidget(0, self._sections[""])
        self._update_locked()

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
