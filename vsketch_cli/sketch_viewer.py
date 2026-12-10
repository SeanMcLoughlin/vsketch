import json
import pathlib
from typing import Any, Dict, Optional, Type

import vpype_viewer
from PySide6.QtCore import QThread
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import vsketch
from vsketch.randomize import randomize

from .config_widget import ConfigWidget
from .param_widget import ParamsWidget
from .seed_widget import SeedWidget
from .threads import DocumentSaverThread, FileWatcherThread, SketchRunnerThread
from .utils import (
    canonical_name,
    find_unique_path,
    get_config_path,
    load_sketch_class,
    print_error,
    read_params_from_svg,
)


class StatusLabel(QLabel):
    def succeeded(self):
        self.setText('<span style="color:green"><b>Done</b></span>')

    def loading(self):
        self.setText("Loading...")

    def failed(self):
        self.setText('<span style="color:red"><b>ERROR (see console)</b></span>')


class SideBarWidget(QWidget):
    def __init__(self, config_path: pathlib.Path, output_path: Optional[pathlib.Path] = None):
        super().__init__()

        self.seed_widget = SeedWidget()
        self.params_widget = ParamsWidget()
        self.config_widget = ConfigWidget(config_path, output_path)
        self.status_label = StatusLabel()
        self.like_btn = QPushButton("LIKE!")
        self.like_btn.setStyleSheet("padding: 15px; font-weight: bold;")
        self.like_btn.setEnabled(False)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.MinimumExpanding)

        layout = QVBoxLayout()
        layout.addWidget(self.seed_widget)
        layout.addWidget(self.params_widget)
        layout.addWidget(self.config_widget)
        layout.addWidget(spacer)
        layout.addWidget(self.status_label)
        layout.addWidget(self.like_btn)
        self.setLayout(layout)


class SketchViewer(vpype_viewer.QtViewer):
    def __init__(
        self, path: pathlib.Path, output_dir: Optional[pathlib.Path], *args: Any, **kwargs: Any
    ):
        super().__init__(*args, **kwargs)

        self._sketch_class: Optional[Type[vsketch.SketchClass]] = None
        self._sketch: Optional[vsketch.SketchClass] = None
        self._path = path.resolve(strict=True)  # make sure the path has no symlink
        self._output_dir = (
            output_dir if output_dir is not None else self._path.parent / "output"
        )
        self._param_set: Dict[str, Any] = {}
        self._seed: Optional[int] = None
        self._thread: Optional[QThread] = None
        self._redraw_pending = False
        # Values set by hand: randomization starts from these.
        self._anchors: Dict[str, Any] = {}

        # prepare file watcher thread
        self._watch_thread = FileWatcherThread(self._path)
        self._watch_thread.sketchFileChanged.connect(self.reload_sketch_class)

        self._sidebar = SideBarWidget(get_config_path(self._path), self._output_dir)
        self._sidebar.params_widget.paramUpdated.connect(self.redraw_sketch)  # type: ignore
        self._sidebar.params_widget.paramEdited.connect(self.set_anchor)  # type: ignore
        self._sidebar.seed_widget.temperatureChanged.connect(self.set_temperature)  # type: ignore
        self._sidebar.seed_widget.keepClicked.connect(self.keep_values)  # type: ignore
        self._sidebar.seed_widget.seed_spin.valueChanged.connect(self.set_seed)  # type: ignore
        self._seed = self._sidebar.seed_widget.seed_spin.value()
        self._sidebar.config_widget.saveConfig.connect(self.save_config)  # type: ignore
        self._sidebar.config_widget.loadConfig.connect(self.load_config)  # type: ignore
        self._sidebar.like_btn.clicked.connect(self.on_like)  # type: ignore

        scroller = QScrollArea()
        scroller.setWidget(self._sidebar)
        scroller.setWidgetResizable(True)
        sp = scroller.sizePolicy()
        sp.setHorizontalPolicy(QSizePolicy.Policy.Minimum)
        scroller.setSizePolicy(sp)
        self.add_side_widget(scroller)

        likeShortcut = QShortcut(QKeySequence("S"), self)
        likeShortcut.activated.connect(self.on_like)  # type: ignore

        randomizeShortcut = QShortcut(QKeySequence("R"), self)
        randomizeShortcut.activated.connect(  # type: ignore
            self._sidebar.seed_widget.randomize_seed
        )

        self._trigger_fit_to_viewport = True
        self.reload_sketch_class()

        self._watch_thread.start()

    def set_seed(self, seed: int) -> None:
        self._seed = seed
        self.randomize_params()
        self.redraw_sketch()

    def set_temperature(self, _temperature: float) -> None:
        self.randomize_params()
        self.redraw_sketch()

    def set_anchor(self, name: str) -> None:
        """A parameter was set by hand: randomize from its new value."""
        if self._sketch_class is not None:
            params = self._sketch_class.get_params()
            if name in params:
                self._anchors[name] = params[name].value

    def keep_values(self) -> None:
        """Make the current values the starting point for randomizing."""
        if self._sketch_class is not None:
            self._anchors = {n: p.value for n, p in self._sketch_class.get_params().items()}

    def randomize_params(self) -> None:
        """Set unlocked parameters from their anchors, the seed and the
        temperature, and show the new values."""
        if self._sketch_class is None or self._seed is None:
            return
        params = self._sketch_class.get_params()
        values = randomize(
            params,
            self._anchors,
            self._seed,
            self._sidebar.seed_widget.temperature,
            self._sidebar.params_widget.locked,
        )
        for name, value in values.items():
            params[name].set_value(value)
        self._sidebar.params_widget.update_from_param()

    def closeEvent(self, event):
        self._watch_thread.requestInterruption()
        self._watch_thread.wait()

    def save_config(self, path: str) -> None:
        if self._sketch is None:
            return

        param_set = self._sketch.param_set
        param_set["__seed__"] = self._seed
        with open(path, "w") as fp:
            json.dump(param_set, fp)

    def load_config(self, path: str) -> None:
        if path.lower().endswith(".svg"):
            try:
                param_set = read_params_from_svg(pathlib.Path(path))
            except (ValueError, SyntaxError) as err:
                print_error("Could not load parameters: ", str(err))
                return
        else:
            with open(path, "r") as fp:
                param_set = json.load(fp)
        seed = param_set.pop("__seed__", None)
        if seed is not None:
            self._seed = seed

        if self._sketch is not None:
            self._sketch.set_param_set(param_set)
            self._sidebar.params_widget.update_from_param()
            self.keep_values()
        self.redraw_sketch()

    def on_like(self) -> None:
        if self._sketch is None:
            return

        # find a unique path, and create the output dir if it does not
        # already exist
        base_name = canonical_name(self._path)
        self._output_dir.mkdir(exist_ok=True)
        path = find_unique_path(base_name + "_liked.svg", self._output_dir, always_number=True)

        self._sketch.ensure_finalized()

        # launch saving process in a thread
        params = dict(__seed__=self._sketch.vsk.random_seed, **self._sketch.param_set)
        # a config with the same name, loadable with the Configs box's "Load file..."
        with open(path.with_suffix(".json"), "w") as fp:
            json.dump(params, fp)
        thread = DocumentSaverThread(
            path,
            self._sketch.vsk.document,
            self,
            source=f"Vsketch with params {params}",
            post_finalize=self._sketch.post_finalize,
            sketch_vsk=self._sketch._vsk,
        )
        self._sidebar.setEnabled(False)
        self._sidebar.like_btn.setText("saving...")
        thread.completed.connect(self.on_like_completed)  # type: ignore
        thread.start()

    def on_like_completed(self) -> None:
        self._sidebar.setEnabled(True)
        self._sidebar.like_btn.setText("LIKE!")

    def reload_sketch_class(self) -> None:
        # extract sketch class from script file
        self._sketch_class = load_sketch_class(self._path)

        # update UI to reflect declared parameter while attempting to save their previous
        # values
        if self._sketch_class is not None:
            if self._sketch is not None:
                # attempt to restore previous set of parameters
                self._sketch_class.set_param_set(self._sketch.param_set)

            params = self._sketch_class.get_params()
            self._sidebar.params_widget.set_params(params)
            # keep anchors of known params; new ones start at their value
            self._anchors = {n: self._anchors.get(n, p.value) for n, p in params.items()}
        else:
            self._sidebar.params_widget.set_params({})

        # trigger redraw and updated status label
        self.redraw_sketch()

    def redraw_sketch(self) -> None:
        if self._sketch_class is None:
            self._sidebar.status_label.failed()
            self._sidebar.like_btn.setEnabled(False)
            return

        # Run one redraw at a time. Changes made while one runs (e.g. dragging
        # a slider or color picker) are coalesced into a single redraw when it
        # finishes, so redraws can't finish out of order and leave a stale
        # drawing up, nor pile up and compete for the CPU.
        if self._thread is not None:
            self._redraw_pending = True
            return
        self._thread = SketchRunnerThread(self._sketch_class, self._seed, parent=self)
        # noinspection PyUnresolvedReferences
        self._thread.completed.connect(self.redraw_sketch_completed)  # type: ignore
        # noinspection PyUnresolvedReferences
        self._thread.finished.connect(self._thread.deleteLater)  # type: ignore
        self._sidebar.status_label.loading()
        self._thread.start()

    def redraw_sketch_completed(self, sketch: vsketch.SketchClass) -> None:
        self._sketch = sketch
        self._thread = None
        if self._redraw_pending:
            self._redraw_pending = False
            self.redraw_sketch()

        if self._sketch is not None:
            self._sidebar.status_label.succeeded()
            self._sidebar.like_btn.setEnabled(True)
            self.set_document(self._sketch.vsk.document)

            if self._trigger_fit_to_viewport:
                self._viewer_widget.engine.fit_to_viewport()
                self._trigger_fit_to_viewport = False
        else:
            self._sidebar.status_label.failed()
            self._sidebar.like_btn.setEnabled(False)
            self.set_document(None)
