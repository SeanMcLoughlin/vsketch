import random

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QWidget,
)

_MAX_SEED = 2**31 - 1


class SeedWidget(QGroupBox):
    """Seed, Randomize, and the temperature that decides how much a new seed
    changes the parameters (0: only the seed changes)."""

    temperatureChanged = Signal(float)
    keepClicked = Signal()

    def __init__(self, *args, **kwargs):
        super().__init__("Seed", *args, **kwargs)

        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(0, _MAX_SEED)
        randomize_btn = QPushButton("Randomize")
        randomize_btn.clicked.connect(self.randomize_seed)  # type: ignore

        self.temperature_spin = QDoubleSpinBox()
        self.temperature_spin.setRange(0.0, 1.0)
        self.temperature_spin.setSingleStep(0.05)
        self.temperature_spin.setDecimals(2)
        self.temperature_spin.setToolTip(
            "<p>How much each seed changes the parameters.</p>"
            "<p><b>0</b>: only the seed changes; parameters stay as you set them.<br>"
            "<b>Low</b>: a few parameters move a little.<br>"
            "<b>1</b>: every parameter can move anywhere in its range.</p>"
            "<p>Parameters move away from the values you last set by hand, so you can "
            "always come back by setting this to 0. Locked parameters never move.</p>"
        )
        self.temperature_spin.valueChanged.connect(self.temperatureChanged)  # type: ignore
        keep_btn = QPushButton("Keep")
        keep_btn.setToolTip(
            "Keep the current parameter values: randomizing then starts from "
            "them instead of the values you last set by hand."
        )
        keep_btn.clicked.connect(self.keepClicked)  # type: ignore
        temperature_row = QWidget()
        row_layout = QHBoxLayout(temperature_row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(self.temperature_spin, 1)
        row_layout.addWidget(keep_btn)

        layout = QFormLayout()
        layout.addRow("Seed:", self.seed_spin)
        layout.addRow("", randomize_btn)
        layout.addRow("Temperature:", temperature_row)
        self.setLayout(layout)

    def randomize_seed(self):
        self.seed_spin.setValue(random.randint(0, _MAX_SEED))

    @property
    def temperature(self) -> float:
        return self.temperature_spin.value()
