"""File Explorer Panel Component for LCARS GUI App."""

from PySide6.QtCore import QDir, QEvent, QModelIndex, QObject, QSize
from PySide6.QtWidgets import (
    QFileSystemModel,
    QHeaderView,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

# Icons are this many times the text line height, so they grow with the font
ICON_TO_TEXT_RATIO = 1.8

# Icons are this many times the text line height, so they grow with the font
ICON_TO_TEXT_RATIO = 1.8


class FileExplorerPanel(QWidget):
    """Declarative UI component leveraging Qt's built in filesystem model."""

    def __init__(self):
        """Initialize the file explorer panel with a tree view of the filesystem."""
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # instantiate the model
        self.model = QFileSystemModel()
        self.model.setRootPath(QDir.rootPath())

        # instantiate the view and bind the Model
        self.tree_view = QTreeView()
        self.tree_view.setModel(self.model)
        self.tree_view.setRootIndex(self.model.index(QDir.rootPath()))

        # apply baseline LCARS styling (can be moved to constants later)
        self.tree_view.setStyleSheet("""
            QTreeView {
                background-color: #000000;
                color: #FF9900;
                font-size: 16px;
                border: 2px solid #CC6699;
            }
            QTreeView::item {
                padding: 6px 4px;
            }
            QTreeView::item:hover {
                background-color: #332211;
            }
            QTreeView::item:selected {
                background-color: #FF9900;
                color: #000000;
            }
        """)
        # Name column takes the spare width; the others fit their contents
        header = self.tree_view.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in range(1, self.model.columnCount()):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        # Resize icons whenever the font changes (e.g. the UI scaler rescales it)
        self.tree_view.installEventFilter(self)
        self._update_icon_size()
        layout.addWidget(self.tree_view)
        # One click opens or closes a folder (bigger, easier target)
        self.tree_view.setExpandsOnDoubleClick(False)
        self.tree_view.clicked.connect(self._toggle_folder)

    def _toggle_folder(self, index: QModelIndex) -> None:
        """Open or close a folder with a single click.

        Args:
            index: The item that was clicked.
        """
        if self.model.isDir(index):
            self.tree_view.setExpanded(index, not self.tree_view.isExpanded(index))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Resize icons when the tree view's font changes.

        Args:
            watched: Object the event was sent to.
            event: The event being delivered.

        Returns:
            Always False so the event continues to the tree view.
        """
        if watched is self.tree_view and event.type() == QEvent.Type.FontChange:
            self._update_icon_size()
        return False

    def _update_icon_size(self) -> None:
        """Size icons and indentation from the current text height."""
        size = round(self.tree_view.fontMetrics().height() * ICON_TO_TEXT_RATIO)
        self.tree_view.setIconSize(QSize(size, size))
        self.tree_view.setIndentation(size)


# This was built by referencing the following Qt documentation:
# QFileSystemModel, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtGui/QFileSystemModel.html
# QTreeView integration with models, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QTreeView.html
