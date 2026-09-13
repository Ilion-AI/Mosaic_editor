# -*- coding: utf-8 -*-
"""QA harness: boots the real MainWindow offscreen and intercepts dialogs.

Every modal interaction is replaced by a *policy* decision (accept / reject
/ random) so scenarios can drive the app through all confirmation flows
("save changes?", "overwrite cells?", file dialogs, color dialogs...)
without ever blocking.  Policy decisions are recorded into the run log.
"""
import glob
import json
import os
import random

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import (QApplication, QColorDialog, QDialog,
                             QFileDialog, QInputDialog, QMessageBox)

from mosaic_editor.core.pattern import Pattern
from mosaic_editor.core.project import Project

DIALOG_POLICY_MODES = ("accept", "reject", "random")

_ACCEPT_TEXTS = ("yes", "да", "overwrite", "перезаписать", "save",
                 "сохранить", "ok", "ок", "open", "открыть", "restore",
                 "восстановить", "apply", "применить", "create", "создать")
_REJECT_TEXTS = ("cancel", "отмена", "no", "нет", "close", "закрыть")


class Policy:
    """Decides dialog outcomes for a scenario."""

    def __init__(self, mode, rng, files):
        self.mode = mode
        self.rng = rng
        self.files = files          # dict with prepared paths
        self.decisions = []

    # -- coin ----------------------------------------------------------
    def coin(self, p_accept=0.8):
        if self.mode == "accept":
            return True
        if self.mode == "reject":
            return False
        return self.rng.random() < p_accept

    # -- dialogs -------------------------------------------------------
    def dialog(self, dlg):
        """Generic QDialog: prepare fields, accept/reject. Returns bool."""
        name = type(dlg).__name__
        prepared = []
        try:
            if name == "ReferenceDialog":
                if not dlg.path_edit.text().strip() and self.coin():
                    dlg.path_edit.setText(self.image_path())
                prepared.append("path")
            elif name == "PatternSaveDialog":
                dlg.name_edit.setText("qa_%04d" % self.rng.randint(0, 9999))
                prepared.append("name")
            elif name == "ExportDialog":
                if not dlg.path_edit.text().strip():
                    dlg.path_edit.setText(self.save_path(
                        "qa_export", dlg.fmt_combo.currentText().lower()))
                prepared.append("path")
            elif name == "NewProjectDialog":
                prepared.append("defaults")
            elif name == "AutosaveDialog":
                prepared.append("defaults")
        except Exception:
            pass
        ok = self.coin(0.85)
        self.decisions.append({"dialog": name, "accept": ok,
                               "prepared": prepared})
        return ok

    def message_button(self, box):
        """Pick a button for a QMessageBox per policy. Returns button/None."""
        buttons = box.buttons()
        if not buttons:
            return None
        if self.mode == "random":
            btn = self.rng.choice(buttons)
            self.decisions.append({"box": box.title() or box.text()[:32],
                                   "button": btn.text()})
            return btn
        want_accept = self.mode == "accept"
        fallback = None
        for b in buttons:
            t = b.text().lower()
            if any(t.find(a) >= 0 for a in _ACCEPT_TEXTS if a):
                if want_accept:
                    return b
                fallback = fallback or b
            if any(t.find(r) >= 0 for r in _REJECT_TEXTS if r):
                if not want_accept:
                    return b
                fallback = fallback or b
        self.decisions.append({"box": (box.title() or box.text()[:32]),
                               "button": (fallback or buttons[0]).text()})
        return fallback or buttons[0]

    # -- static dialogs --------------------------------------------------
    def save_path(self, stem="qa_project", ext="mosaic"):
        n = self.rng.randint(0, 9999)
        return os.path.join(self.files["dir"], "%s_%s.%s" % (stem, n, ext))

    def open_path(self):
        cands = sorted(glob.glob(
            os.path.join(self.files["dir"], "*.mosaic")))
        r = self.rng.random()
        if r < 0.1 or not cands:
            return ""                       # cancel
        if r < 0.2:
            return self.files["corrupt"]    # error path
        return self.rng.choice(cands)

    def image_path(self):
        return self.rng.choice(self.files["images"])

    def color(self):
        return QColor(self.rng.randint(0, 255), self.rng.randint(0, 255),
                      self.rng.randint(0, 255))

    def text(self, default="qa"):
        variants = [default, "qa_%d" % self.rng.randint(0, 9999),
                    "", "Русское_имя", "a" * 40]
        return self.rng.choice(variants)


class Harness:
    """One booted application instance bound to a policy."""

    def __init__(self, policy_mode, seed, workdir, screenshot_dir=None):
        self.seed = seed
        self.rng = random.Random(seed)
        self.workdir = os.path.abspath(workdir)
        self.screenshot_dir = screenshot_dir or os.path.join(self.workdir,
                                                             "shots")
        os.makedirs(self.workdir, exist_ok=True)
        os.makedirs(self.screenshot_dir, exist_ok=True)
        # isolate the app from the real user data / repo dirs: every writable
        # location (appdata, pattern library, autosave, recent files) is
        # redirected into the scenario workdir
        os.environ["MOSAIC_APPDATA"] = os.path.join(self.workdir, "appdata")
        os.environ["MOSAIC_APP_DIR"] = os.path.join(self.workdir, "appdir")
        self.files = self._prepare_files()
        self.policy = Policy(policy_mode, self.rng, self.files)

        self.app = QApplication.instance() or QApplication(["qa"])
        self._install_dialog_hooks()

        from mosaic_editor.ui.main_window import MainWindow
        self.win = MainWindow()
        self.win.resize(1280, 800)
        self.win.show()
        self.pump(6)
        self.coverage = {}
        self.error_count = 0
        self.shot_count = 0

    # ------------------------------------------------------------------
    def _prepare_files(self):
        files = {"dir": self.workdir}
        # reference images
        imgs = []
        for ext, fill in (("png", 0xFF3366CC), ("bmp", 0xFFCC6633)):
            img = QImage(24, 16, QImage.Format.Format_RGB32)
            img.fill(fill)
            p = os.path.join(self.workdir, "ref." + ext)
            img.save(p)
            imgs.append(p)
        files["images"] = imgs
        # corrupt project
        files["corrupt"] = os.path.join(self.workdir, "corrupt.mosaic")
        with open(files["corrupt"], "w", encoding="utf-8") as f:
            f.write("this is not a database")
        # one valid project
        proj = Project()
        proj.new_project("QA seed", 40, 30, 12)
        proj.data.set_cell(2, 2, (200, 10, 10))
        proj.save(os.path.join(self.workdir, "seed.mosaic"))
        # exportable pattern file
        pat = Pattern("qa_imported", {(9, 9, 9): [[0, 0], [1, 0], [1, 1]]},
                      width=2, height=2)
        ppath = os.path.join(self.workdir, "pattern_import.json")
        with open(ppath, "w", encoding="utf-8") as f:
            json.dump(pat.to_json(), f)
        files["pattern"] = ppath
        files["export"] = os.path.join(self.workdir, "qa_out.png")
        return files

    # ------------------------------------------------------------------
    def _install_dialog_hooks(self):
        policy = self.policy

        # --- QDialog subclasses (custom dialogs) -----------------------
        orig_dialog_exec = QDialog.exec

        def dialog_exec(dialog, *a, **k):
            if policy.dialog(dialog):
                dialog.accept()
                return dialog.result()
            dialog.reject()
            return dialog.result()

        QDialog.exec = dialog_exec  # type: ignore[assignment]

        # --- QMessageBox --------------------------------------------------
        def msg_exec(box, *a, **k):
            btn = policy.message_button(box)
            box._policy_button = btn
            box.done(1 if btn is not None else 0)
            return box.result()

        def msg_clicked(box):
            return getattr(box, "_policy_button", None)

        def msg_static(icon, *a, **k):
            # QMessageBox.information/warning/critical/question(...) statics
            ret = getattr(QMessageBox, "StandardButton").Ok
            if a and a[0] is not None:
                pass
            policy.decisions.append({"static": True, "icon": str(icon)})
            return ret

        QMessageBox.exec = msg_exec                  # type: ignore
        QMessageBox.clickedButton = msg_clicked      # type: ignore
        QMessageBox.information = staticmethod(      # type: ignore
            lambda *a, **k: msg_static("information", *a, **k))
        QMessageBox.warning = staticmethod(          # type: ignore
            lambda *a, **k: msg_static("warning", *a, **k))
        QMessageBox.critical = staticmethod(         # type: ignore
            lambda *a, **k: msg_static("critical", *a, **k))

        def msg_question(*a, **k):
            # our code compares against Yes
            return (getattr(QMessageBox, "StandardButton").Yes
                    if policy.coin(0.6)
                    else getattr(QMessageBox, "StandardButton").No)

        QMessageBox.question = staticmethod(msg_question)  # type: ignore

        # --- QFileDialog ------------------------------------------------
        def get_save(*a, **k):
            ext = "mosaic"
            flt = k.get("filter") or (a[3] if len(a) > 3 else "") or ""
            if "png" in flt:
                ext = "png"
            elif "jpg" in flt:
                ext = "jpg"
            elif "bmp" in flt:
                ext = "bmp"
            return policy.save_path("qa_save", ext), ""

        def get_open(*a, **k):
            flt = k.get("filter") or (a[3] if len(a) > 3 else "") or ""
            if "json" in flt:
                return (policy.files["pattern"]
                        if policy.coin(0.9) else ""), ""
            if "mosaic" in flt:
                return policy.open_path(), ""
            if "Images" in flt:
                return (policy.image_path()
                        if policy.coin(0.9) else ""), ""
            return policy.open_path(), ""

        QFileDialog.getSaveFileName = staticmethod(get_save)  # type: ignore
        QFileDialog.getOpenFileName = staticmethod(get_open)  # type: ignore

        # --- QInputDialog -------------------------------------------------
        QInputDialog.getText = staticmethod(                  # type: ignore
            lambda *a, **k: (policy.text(
                a[3] if len(a) > 3 and isinstance(a[3], str) else "qa"),
                True))
        QInputDialog.getItem = staticmethod(                  # type: ignore
            lambda *a, **k: ((a[3][0] if len(a) > 3 and a[3] else ""), True))

        # --- QColorDialog ---------------------------------------------------
        QColorDialog.getColor = staticmethod(                 # type: ignore
            lambda *a, **k: policy.color())

    # ------------------------------------------------------------------
    def pump(self, n=3):
        for _ in range(n):
            self.app.processEvents()

    def snapshot(self):
        p = self.win.project
        sel = self.win.scene.selection_overlay.rect()
        return {
            "tool": p.active_tool,
            "cells": p.data.total_cells(),
            "colors": len(p.data.used_colors()),
            "canvas": [p.data.width, p.data.height],
            "selection": [sel.x(), sel.y(), sel.width(), sel.height()]
            if sel else None,
            "paste": bool(self.win.paste),
            "modified": p.modified,
            "file": bool(p.file_path),
            "ref": p.reference is not None,
            "patterns": sum(len(c.get("patterns", []))
                            for c in self.win.library.categories()),
        }

    def screenshot(self, tag="shot"):
        self.shot_count += 1
        path = os.path.join(self.screenshot_dir,
                            "%s_%03d.png" % (tag, self.shot_count))
        try:
            self.win.grab().save(path)
            return path
        except Exception:
            return None

    def mark(self, action, ok):
        rec = self.coverage.setdefault(action, {"runs": 0, "errors": 0})
        rec["runs"] += 1
        if not ok:
            rec["errors"] += 1

    def close(self):
        try:
            self.win.project.autosave.shutdown()
        except Exception:
            pass


# cell coordinate helpers shared by actions -----------------------------
def cell_to_viewport(view, cx, cy):
    from PyQt6.QtCore import QPointF
    return view.mapFromScene(QPointF(cx + 0.5, cy + 0.5))


def rand_cell(rng, w, h):
    return (rng.randrange(0, w), rng.randrange(0, h))
