# -*- coding: utf-8 -*-
"""Animation item round trips in an initialized Maya session."""

import os
import shutil
import tempfile
import unittest

import maya.cmds as cmds
import studiolibrary
from studiolibrarymaya import animitem


class TestUnicodeAnimation(unittest.TestCase):

    def setUp(self):
        if not cmds.about(batch=True):
            self.skipTest("Run in Maya standalone with an empty test scene")
        self.root = tempfile.mkdtemp().replace("\\", "/")
        self.addCleanup(shutil.rmtree, self.root)
        self.addCleanup(studiolibrary.config.set, "tempPath",
                        studiolibrary.config.get("tempPath"))
        studiolibrary.config.set("tempPath", self.root + "/temp")
        self.node = cmds.createNode("transform")
        self.addCleanup(cmds.delete, self.node)
        for frame in (1, 10):
            cmds.setKeyframe(self.node, at="tx", t=frame, v=frame)

    def checkRoundTrip(self, name, fileType):
        path = self.root + "/" + name + ".anim"
        os.makedirs(os.path.dirname(path))
        library = studiolibrary.Library(self.root)
        item = animitem.AnimItem(self.root + "/" + name, library=library)
        item.safeSave(objects=[self.node], frameRange=(1, 10),
                      fileType=fileType, comment=u"循环动作")
        data = studiolibrary.Library(self.root).read()
        self.assertEqual(data[path]["name"], os.path.basename(path))
        self.assertTrue(os.path.isfile(path + "/pose.json"))
        self.assertEqual(animitem.AnimItem(path).transferObject().description(),
                         u"循环动作")
        cmds.cutKey(self.node, clear=True)
        self.assertFalse(cmds.keyframe(self.node, q=True, kc=True))
        animitem.load(path, objects=[self.node], currentTime=False)
        self.assertEqual(cmds.keyframe(self.node, at="tx", q=True, tc=True),
                         [1, 10])
        self.assertEqual(cmds.keyframe(self.node, at="tx", q=True, vc=True),
                         [1, 10])

    def test_english(self):
        self.checkRoundTrip("library/walk", "mayaAscii")

    def test_unicode_name_maya_ascii(self):
        self.checkRoundTrip(u"library/走路", "mayaAscii")

    def test_unicode_directory_maya_binary(self):
        self.checkRoundTrip(u"动画 库/走路_02", "mayaBinary")
