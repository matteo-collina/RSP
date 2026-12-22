"""
Custom dialog windows for the application.
"""

import os
import platform
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QPushButton, QVBoxLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap

from config.settings import ABOUT_TEXT, METASHAPE_PLUGIN_SOURCE_DIR
from src.core import gopro_qr, metashape_plugin


def _gray_array_to_qimage(img) -> QImage:
    """Convert a contiguous 2D uint8 grayscale numpy array to a detached QImage."""
    h, w = img.shape
    return QImage(img.data, w, h, img.strides[0], QImage.Format.Format_Grayscale8).copy()


class GoProDialog(QDialog):
    """Dialog generating and displaying GoPro Labs setup QR codes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GoPro QR Code")
        if parent:
            self.setWindowIcon(parent.windowIcon())
        self.setModal(True)

        self._current_command = ""
        self.setup_ui()

    def setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 16)
        layout.setSpacing(12)

        # Camera model & White Balance selectors
        controls_form = QFormLayout()
        controls_form.setSpacing(8)
        controls_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.camera_combo = QComboBox()
        for profile in gopro_qr.CAMERA_PROFILES:
            self.camera_combo.addItem(profile.label, profile.id)
        self.camera_combo.currentIndexChanged.connect(self._update_qr)

        self.wb_combo = QComboBox()
        for wb in gopro_qr.WHITE_BALANCE_OPTIONS:
            self.wb_combo.addItem(wb.label, wb.id)
        self.wb_combo.currentIndexChanged.connect(self._update_qr)

        camera_label = QLabel("Camera Model:")
        camera_label.setObjectName("sectionLabel")
        wb_label = QLabel("White Balance:")
        wb_label.setObjectName("sectionLabel")

        controls_form.addRow(camera_label, self.camera_combo)
        controls_form.addRow(wb_label, self.wb_combo)
        layout.addLayout(controls_form)

        # QR code display on a high-contrast white card for reliable scanning
        qr_row = QHBoxLayout()
        qr_row.addStretch()
        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setStyleSheet(
            "background-color: #FFFFFF; border-radius: 12px; padding: 10px;"
        )
        qr_row.addWidget(self.qr_label)
        qr_row.addStretch()
        layout.addLayout(qr_row)

        # Reminder note
        reminder_label = QLabel(gopro_qr.GOPRO_REMINDER_TEXT)
        reminder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        reminder_label.setWordWrap(True)
        reminder_label.setStyleSheet(
            "background-color: rgba(255, 255, 255, 0.04);"
            "border: 1px solid rgba(255, 255, 255, 0.08);"
            "border-radius: 10px;"
            "padding: 10px 12px;"
        )
        layout.addWidget(reminder_label)

        # Bottom action buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save QR Code...")
        save_button.clicked.connect(self._save_qr_code)
        ok_button = QPushButton("OK")
        ok_button.setObjectName("processButton")
        ok_button.clicked.connect(self.accept)
        button_layout.addWidget(save_button)
        button_layout.addStretch()
        button_layout.addWidget(ok_button)
        layout.addLayout(button_layout)

        self.setMinimumWidth(520)
        self._update_qr()
        self._fit_height()

    def _selected_ids(self):
        return self.camera_combo.currentData(), self.wb_combo.currentData()

    def _fit_height(self):
        """Ensure wrapped labels never clip at the dialog's width."""
        width = max(self.width(), self.minimumWidth())
        height = self.layout().totalHeightForWidth(width)
        if height > 0:
            self.resize(width, height)

    def _update_qr(self):
        """Regenerate the QR pixmap for the active camera and white balance."""
        camera_id, wb_id = self._selected_ids()
        command = gopro_qr.build_command(camera_id, wb_id)
        self._current_command = command

        qr_array = gopro_qr.generate_qr_image(command, target_size=360)
        pixmap = QPixmap.fromImage(_gray_array_to_qimage(qr_array))
        self.qr_label.setPixmap(pixmap)

    def _save_qr_code(self):
        """Export a high-resolution PNG of the currently selected QR code."""
        camera_id, wb_id = self._selected_ids()
        default_name = gopro_qr.default_export_filename(camera_id, wb_id)
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save GoPro QR Code",
            default_name,
            "PNG Image (*.png);;All Files (*)",
        )
        if not file_path:
            return
        if not file_path.lower().endswith(".png"):
            file_path += ".png"

        # Render at high resolution for crisp printing/lamination; save via
        # QImage so Unicode file paths work reliably on all platforms.
        qr_array = gopro_qr.generate_qr_image(self._current_command, target_size=800)
        qimage = _gray_array_to_qimage(qr_array)
        if qimage.save(file_path, "PNG"):
            show_message_box(self, "QR Code Saved", f"QR code saved to:\n{file_path}")
        else:
            show_message_box(self, "Save Failed", f"Could not save QR code to:\n{file_path}", "critical")


class AboutDialog(QDialog):
    """About dialog showing application information."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About")
        self.setWindowIcon(parent.windowIcon() if parent else None)
        self.setModal(True)
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout(self)
        
        # Add about text
        text_label = QLabel(ABOUT_TEXT)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setWordWrap(True)
        layout.addWidget(text_label)
        
        # Add OK button
        button_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(ok_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Set dialog size
        self.resize(400, 300)


class PluginInstallDialog(QDialog):
    """Install RSP Metashape Plugin: copies the RSP Metashape plugin into Metashape
    Pro's startup scripts folder for this OS (see src/core/metashape_plugin.py)."""

    _OS_NAMES = {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Install RSP Metashape Plugin")
        self.setWindowIcon(parent.windowIcon() if parent else None)
        self.setModal(True)

        self.setup_ui()

    def setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout(self)

        system = platform.system()
        heading = QLabel("Install RSP Metashape Plugin")
        heading_font = heading.font()
        heading_font.setBold(True)
        heading.setFont(heading_font)
        layout.addWidget(heading)

        layout.addWidget(QLabel(f"Detected operating system: {self._OS_NAMES.get(system, system)}"))

        layout.addWidget(QLabel("Metashape scripts folder:"))
        folder_row = QHBoxLayout()
        default_dir = metashape_plugin.default_scripts_dir()
        self.folder_edit = QLineEdit(str(default_dir) if default_dir else "")
        self.folder_edit.setPlaceholderText("Choose Metashape's scripts folder")
        browse_button = QPushButton("Browse...")
        browse_button.clicked.connect(self.browse_folder)
        folder_row.addWidget(self.folder_edit)
        folder_row.addWidget(browse_button)
        layout.addLayout(folder_row)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        button_layout = QHBoxLayout()
        self.install_button = QPushButton("Install")
        self.install_button.setObjectName("processButton")
        self.install_button.clicked.connect(self.install)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        button_layout.addWidget(self.install_button)
        layout.addLayout(button_layout)

        self.setMinimumWidth(560)
        self._fit_height()

    def _fit_height(self):
        """Grow to the height the word-wrapped labels need at the current
        width; sizeHint() alone measures them at a wider width and clips."""
        width = max(self.width(), self.minimumWidth())
        self.resize(width, self.layout().totalHeightForWidth(width))

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Metashape scripts folder",
                                                  self.folder_edit.text())
        if folder:
            self.folder_edit.setText(folder)

    def install(self):
        target_dir = self.folder_edit.text().strip()
        if not target_dir:
            show_message_box(self, "No Folder", "Please choose Metashape's scripts folder.", "warning")
            return

        try:
            notes = metashape_plugin.install_plugin(METASHAPE_PLUGIN_SOURCE_DIR, target_dir)
        except (OSError, FileNotFoundError) as e:
            show_message_box(self, "Installation Failed", f"Could not install the plugin:\n{e}", "critical")
            return

        message = "\n".join(
            [f"RSP plugin installed in:\n{target_dir}"]
            + notes
            + ["Restart Metashape to see the RSP menu."]
        )
        self.status_label.setText(message)
        self._fit_height()
        show_message_box(self, "Plugin Installed", message)


def show_message_box(parent, title, message, icon_type="information"):
    """Show a message box with the specified parameters."""
    if icon_type == "information":
        QMessageBox.information(parent, title, message)
    elif icon_type == "warning":
        QMessageBox.warning(parent, title, message)
    elif icon_type == "critical":
        QMessageBox.critical(parent, title, message)
    elif icon_type == "question":
        return QMessageBox.question(parent, title, message)
