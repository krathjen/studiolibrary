# -*- coding: utf-8 -*-
"""Run with mayapy outside Maya so Qt owns the application."""

import tempfile
import time
import unittest
from unittest.mock import patch

from studiovendor.Qt import QtWidgets
import studiolibrary
from studiolibrary.widgets.formwidget import FormWidget
from studiolibrary import i18n
from studiolibrary.widgets import settings
from studiolibrary.librarywindow import LibraryWindow
from studiolibrarymaya.animitem import AnimItem


class TestTranslation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = temp.name
        for context in (
            patch.object(settings, "path", return_value=temp.name + "/widgets.json"),
            patch.object(settings, "_settings", None),
            patch.object(studiolibrary.config, "_config", dict(studiolibrary.config.read(studiolibrary.config.paths()), language="zh-CN")),
            patch.object(i18n, "_language", None),
            patch.object(i18n, "_checked", {}),
            patch.object(i18n, "_messagesById", {}),
        ):
            context.start()
            self.addCleanup(context.stop)

    def restart(self, language):
        studiolibrary.config.set("language", language)
        i18n._language = None
        i18n._messagesById = {}
        i18n._checked = {}

    def form(self, schema):
        form = FormWidget()
        with patch.object(form, "loadPersistentValues"):
            form.setSchema(schema)
        return form

    def test_save(self):
        with patch("mutils.currentFrameRange", return_value=(1, 20)):
            form = self.form(AnimItem("test.anim").saveSchema())
        self.assertEqual(form.widget("name").label().text(), "名称")
        form.setValue("name", "跑步_01")
        self.assertEqual(form.value("name"), "跑步_01")
        form.setValue("fileType", "mayaBinary")
        self.assertEqual(form.value("fileType"), "mayaBinary")
        self.assertEqual(form.widget("fileType").widget().currentText(),
                         "Maya 二进制 (.mb)")
        with patch("maya.cmds.ls", create=True, return_value=["ctrl"]):
            errors = AnimItem("test.anim").saveValidator(folder="folder", name="")
        form.setData("name", errors[0])
        self.assertEqual(form.errors(), ["请先输入名称。"])

    def test_load(self):
        item = AnimItem("test.anim")
        with patch.object(item, "transferObject"), patch("mutils.namespace.getAll", return_value=[]), \
                patch("mutils.Animation.fromPath") as read:
            read.return_value.startFrame.return_value = 1
            read.return_value.endFrame.return_value = 20
            item.transferObject().objectCount.return_value = 2
            item.transferObject().owner.return_value = "owner"
            item.transferObject().description.return_value = "Save"
            form = self.form(item.loadSchema())
        self.assertEqual(form.value("comment"), "Save")
        self.assertEqual(form.widget("connect").widget().text(), "连接")
        self.assertEqual(form.widget("currentTime").widget().text(), "从当前帧开始")
        form.setValue("option", "merge")
        self.assertEqual(form.value("option"), "merge")
        self.assertEqual(form.widget("option").widget().currentText(), "合并")
        form.setValue("namespaceOption", "From selection")
        self.assertEqual(form.value("namespaceOption"), "From selection")

    def test_menu(self):
        window = LibraryWindow()
        self.addCleanup(window.deleteLater)
        menu = window.menuBarWidget()
        action = menu.findAction("Filters")
        self.assertEqual(action.text(), "筛选")
        self.assertEqual(menu.findAction("Filters"), action)
        self.assertIsNotNone(menu.findToolButton("Filters"))

    def test_creation_time(self):
        now = int(time.time())
        self.assertEqual(studiolibrary.timeAgo(now), "刚刚")
        self.assertEqual(studiolibrary.timeAgo(now - 7200), "2 小时前")
        self.restart("en")
        self.assertEqual(studiolibrary.timeAgo(now), "just now")

    def test_fallback(self):
        self.assertEqual(i18n.tr("custom.title", "custom"), "custom")
        for language in ("en", "fr"):
            self.restart(language)
            self.assertEqual(i18n.tr("common.save", "Save"), "Save")

    def test_settings_menus(self):
        with patch.object(studiolibrary, "readSettings", return_value={"Save": {}}), \
                patch.object(studiolibrary, "defaultLibrary", return_value="Save"):
            window = LibraryWindow()
            self.addCleanup(window.deleteLater)
            window.TEMP_PATH_MENU_ENABLED = True
            with patch.object(window, "trashEnabled", return_value=True), \
                    patch.object(window, "trashFolderExists", return_value=False), \
                    patch.object(window, "setRecursiveSearchEnabled") as toggle:
                menu = window.createSettingsMenu()
                actions = {a.text(): a for a in menu.actions() if not a.isSeparator()}
                self.assertEqual(set(actions), {
                    "同步", "设置", "资源库", "显示菜单栏", "显示侧边栏", "显示预览",
                    "显示状态栏", "保存设置", "重置设置", "打开设置文件夹", "打开临时目录",
                    "显示回收站", "递归搜索子文件夹", "项目视图", "检查更新", "调试模式",
                    "反馈问题", "帮助"
                })
                self.assertFalse(actions["显示回收站"].isEnabled())
                recursive = actions["递归搜索子文件夹"]
                self.assertEqual(menu.findAction("Enable Recursive Search"), recursive)
                self.assertEqual(menu.findAction("settings.recursiveSearch"), recursive)
                self.assertEqual(menu.findAction("Item View"), actions["项目视图"])
                self.assertEqual(menu.findAction("Libraries"), actions["资源库"])
                recursive.trigger()
                toggle.assert_called_once_with(recursive.isChecked())
                libraries = actions["资源库"].menu()
                self.assertEqual(libraries.actions()[0].text(), "Save（默认）")
                view = actions["项目视图"].menu()
                self.assertEqual([a.label().text() for a in view.actions() if hasattr(a, "label")],
                                 ["视图设置", "大小", "边框", "间距", "标签选项"])
                view.actions()[-1].trigger()
                self.assertEqual(window.itemsWidget().labelDisplayOption(), "label under item")
                self.restart("en")
                english = window.createSettingsMenu()
                self.assertIn("Enable Recursive Search", [a.text() for a in english.actions()])

    def test_header_keys(self):
        window = LibraryWindow()
        self.addCleanup(window.deleteLater)
        tree = window.itemsWidget().treeWidget()
        column = tree.columnFromLabel("name")
        self.assertEqual(tree.headerItem().text(column), "名称")
        self.assertEqual(tree.labelFromColumn(column), "name")
        self.assertTrue(tree.isColumnHidden(tree.columnFromLabel("Custom Order")))
        self.assertIn("name", tree.columnSettings())
        self.assertNotIn("名称", tree.columnSettings())

    def test_dialog_button_identity(self):
        box = QtWidgets.QDialogButtonBox
        dialog = studiolibrary.widgets.createMessageBox(
            None, i18n.tr("item.renameTitle", "Rename item"), "Save", buttons=[
                (i18n.tr("item.rename", "Rename"), box.AcceptRole, "Rename"), box.Cancel
            ])
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.windowTitle(), "重命名项目")
        self.assertEqual(dialog.buttonBox().button(box.Cancel).text(), "取消")
        button = next(b for b in dialog.buttonBox().buttons() if b.text() == "重命名")
        dialog._clicked(button)
        self.assertEqual(dialog.clickedText(), "Rename")
        self.assertEqual(dialog._message.text(), "Save")

    def test_settings_language(self):
        self.restart("en")
        window = LibraryWindow()
        self.addCleanup(window.deleteLater)
        with patch.object(window, "path", return_value=self.directory), \
                patch.object(window, "saveSettings"), patch.object(window, "showToastMessage"):
            for save in (False, True):
                window.showSettingDialog()
                dialog = window._settingsWidget
                form = dialog._formWidget
                form.setValue("language", "zh_CN")
                self.assertEqual(form.widget("language").widget().currentText(), "简体中文")
                with patch.object(window._lightbox, "fadeOut", return_value=None):
                    (dialog.acceptButton() if save else dialog.rejectButton()).click()
                self.assertEqual(i18n.preference(), "zh_CN" if save else "en")
                self.assertEqual(i18n.language(), "en")
        self.restart("en")
        self.assertEqual(i18n.language(), "zh_CN")
        self.assertEqual(i18n.tr("settings.language", "Language"), "语言")

    def test_locale_and_format(self):
        for code in ("zh_Hans_CN", "zh-SG", "zh-CN"):
            self.restart(code)
            self.assertEqual(i18n.language(), "zh_CN")
        self.assertEqual(i18n.tr("libraries.default", "{name} (default)",
                                 name="Save {v2} 走路"), "Save {v2} 走路（默认）")
        for count in (0, 1, 2):
            self.assertEqual(i18n.trn("info.objects", count, "{count} Object", "{count} Objects"),
                             "{} 个对象".format(count))
        self.restart("zh_TW")
        self.assertEqual(i18n.language(), "en")
        self.restart("auto")
        with patch.object(i18n.QtCore, "QLocale") as locale:
            locale.system.return_value.name.return_value = "zh_CN"
            self.assertEqual(i18n.language(), "zh_CN")

    def test_corrupt_entry(self):
        with patch.object(i18n._messages, "readCatalog", return_value={
                "test.name": "{name.__class__}", "test.valid": "确定",
        }) as read, self.assertLogs(i18n.logger, "WARNING") as warnings:
            for _ in range(2):
                self.assertEqual(i18n.tr("test.name", "{name}", name="Save"), "Save")
                self.assertEqual(i18n.tr("test.valid", "OK"), "确定")
                self.assertEqual(i18n.trn("test.obj", 1, "Object", "Objects"), "Object")
            read.assert_called_once()
        self.assertEqual(len(warnings.output), 1)

    def test_missing_file(self):
        with patch.object(i18n._messages, "readCatalog", side_effect=IOError), \
                self.assertLogs(i18n.logger, "WARNING"):
            self.assertEqual(i18n.tr("common.apply", "Apply"), "Apply")

    def test_legacy_preferences(self):
        from studiolibrary.widgets import messagebox
        settings.set("PlayblastTipMessageBox", {"clickedButton": 1, "dontShowAgain": True})
        with patch.object(messagebox, "createMessageBox") as create:
            result = messagebox.MessageBox.question(
                None, "拍屏提示", "body", settingsKey="PlayblastTipMessageBox",
                enableDontShowCheckBox=True)
            self.assertEqual(result, 1)
            create.assert_not_called()

    def test_extension_labels(self):
        form = self.form([{"name": "custom", "title": "Save", "type": "enum",
                           "items": ["Save", "Load"], "default": "Save"}])
        self.assertEqual(form.widget("custom").label().text(), "Save")
        self.assertEqual(form.value("custom"), "Save")

    def test_colliding_labels(self):
        menu = studiolibrary.widgets.LibraryMenu()
        self.addCleanup(menu.deleteLater)
        first = menu.addCommand("test.first", "One")
        second = menu.addCommand("test.second", "Two")
        first.setText("Two")
        second.setText("Two")
        self.assertEqual(menu.findAction("Two"), second)
        self.assertEqual(menu.findAction("test.first"), first)

    def test_persistence_across_languages(self):
        from studiolibrarymaya.mirroritem import MirrorItem
        with patch("mutils.currentFrameRange", return_value=(1, 20)):
            form = self.form(AnimItem("test.anim").saveSchema())
            form.setValue("fileType", "mayaBinary")
            form.savePersistentValues()
            self.restart("en")
            reopened = FormWidget()
            reopened.setSchema(AnimItem("test.anim").saveSchema())
            self.assertEqual(reopened.value("fileType"), "mayaBinary")
            self.assertEqual(reopened.widget("fileType").widget().currentText(), "mayaBinary")
        self.restart("zh_CN")
        schema = MirrorItem("test.mirror").saveSchema()
        mirror = self.form(schema)
        self.assertEqual(mirror.widget("leftSide").label().text(), "左侧")
        self.assertEqual(mirror.value("mirrorPlane"), "YZ")
        self.assertNotIn("order", schema[0])

    def test_english_default_and_no_host_translator(self):
        studiolibrary.config._config.pop("language")
        with patch.object(i18n.QtCore.QCoreApplication, "installTranslator") as install:
            self.assertEqual(i18n.language(), "en")
            self.restart("zh_CN")
            for name in ("first", "second"):
                window = LibraryWindow(name=name)
                self.addCleanup(window.deleteLater)
                self.assertEqual(window.menuBarWidget().findAction("Settings").text(), "设置")
            install.assert_not_called()
