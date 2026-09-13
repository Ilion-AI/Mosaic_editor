# -*- coding: utf-8 -*-
"""Menu bar construction (ТЗ 4.2)."""
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QMenu, QMenuBar

from .. import config
from ..i18n import LANGUAGE_NAMES, tr


def build_menu_bar(window):
    """(Re)build the whole menu bar from MainWindow actions."""
    actions = window.actions
    mb = window.menuBar()
    mb.clear()

    # -- File ----------------------------------------------------------
    m_file = mb.addMenu(tr("menu.file"))
    m_file.addAction(actions["new"])
    m_file.addAction(actions["open"])
    m_file.addAction(actions["save"])
    m_file.addAction(actions["save_as"])
    m_file.addSeparator()
    m_file.addAction(actions["import_ref"])
    m_file.addAction(actions["export_img"])
    m_file.addSeparator()
    window.recent_menu = m_file.addMenu(tr("file.recent"))
    window.rebuild_recent_menu()
    m_file.addSeparator()
    m_file.addAction(actions["exit"])

    # -- Edit ------------------------------------------------------------
    m_edit = mb.addMenu(tr("menu.edit"))
    m_edit.addAction(actions["undo"])
    m_edit.addAction(actions["redo"])
    m_edit.addSeparator()
    m_edit.addAction(actions["cut"])
    m_edit.addAction(actions["copy"])
    m_edit.addAction(actions["paste"])
    m_edit.addAction(actions["delete_sel"])
    m_edit.addSeparator()
    m_edit.addAction(actions["select_all"])
    m_edit.addAction(actions["deselect"])

    # -- View --------------------------------------------------------------
    m_view = mb.addMenu(tr("menu.view"))
    m_view.addAction(actions["zoom_in"])
    m_view.addAction(actions["zoom_out"])
    m_view.addAction(actions["zoom_100"])
    m_view.addAction(actions["fit"])
    m_view.addSeparator()
    m_view.addAction(actions["show_grid"])
    m_view.addAction(actions["show_ref"])
    m_view.addAction(actions["show_numbers"])
    m_view.addAction(actions["show_center"])
    m_view.addAction(actions["show_symbols"])
    m_view.addSeparator()
    m_view.addAction(window.color_dock.toggleViewAction())
    m_view.addAction(window.patterns_dock.toggleViewAction())
    m_view.addAction(actions["toggle_toolbar"])

    # -- Grid ------------------------------------------------------------
    m_grid = mb.addMenu(tr("menu.grid"))
    m_grid.addAction(actions["grid_settings"])
    m_grid.addAction(actions["canvas_size"])

    # -- Tools ---------------------------------------------------------------
    m_tools = mb.addMenu(tr("menu.tools"))
    for tool in config.ACTIVE_TOOLS:
        m_tools.addAction(actions["tool_" + tool])

    # -- Patterns ------------------------------------------------------------
    m_pat = mb.addMenu(tr("menu.patterns"))
    m_pat.addAction(actions["save_pattern"])
    m_pat.addAction(actions["manage_library"])
    m_pat.addAction(actions["import_pattern"])

    # -- Settings --------------------------------------------------------------
    m_set = mb.addMenu(tr("menu.settings"))
    lang_menu = m_set.addMenu(tr("settings.language"))
    group = QActionGroup(window)
    for lang in ("en", "ru"):
        act = QAction(LANGUAGE_NAMES[lang], window, checkable=True)
        act.setChecked(window.project.language == lang)
        act.triggered.connect(lambda _=False, l=lang: window.switch_language(l))
        group.addAction(act)
        lang_menu.addAction(act)
    m_set.addSeparator()
    m_set.addAction(actions["autosave_settings"])
    m_set.addAction(actions["palette_mgr"])
    m_set.addSeparator()
    m_set.addAction(actions["hotkeys"])

    # -- Help -----------------------------------------------------------------
    m_help = mb.addMenu(tr("menu.help"))
    m_help.addAction(actions["hotkeys"])
    m_help.addAction(actions["about"])
