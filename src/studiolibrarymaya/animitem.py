# Copyright 2020 by Kurt Rathjen. All Rights Reserved.
#
# This library is free software: you can redistribute it and/or modify it 
# under the terms of the GNU Lesser General Public License as published by 
# the Free Software Foundation, either version 3 of the License, or 
# (at your option) any later version. This library is distributed in the 
# hope that it will be useful, but WITHOUT ANY WARRANTY; without even the 
# implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. 
# See the GNU Lesser General Public License for more details.
# You should have received a copy of the GNU Lesser General Public
# License along with this library. If not, see <http://www.gnu.org/licenses/>.

import os
import logging

from studiolibrary.i18n import tr
from studiolibrarymaya import baseitem

try:
    import mutils
    import mutils.gui
    import maya.cmds
except ImportError as error:
    print(error)


logger = logging.getLogger(__name__)


def save(path, *args, **kwargs):
    """Convenience function for saving an AnimItem."""
    AnimItem(path).safeSave(*args, **kwargs)


def load(path, *args, **kwargs):
    """Convenience function for loading an AnimItem."""
    AnimItem(path).load(*args, **kwargs)


class AnimItem(baseitem.BaseItem):

    NAME = "Animation"
    EXTENSION = ".anim"
    ICON_PATH = os.path.join(os.path.dirname(__file__), "icons", "animation.png")
    TRANSFER_CLASS = mutils.Animation

    @classmethod
    def displayName(cls):
        return tr("item.animation", "Animation")

    def imageSequencePath(self):
        """
        Return the image sequence location for playing the animation preview.

        :rtype: str
        """
        return self.path() + "/sequence"

    def loadSchema(self):
        """
        Get schema used to load the animation item.

        :rtype: list[dict]
        """
        schema = super(AnimItem, self).loadSchema()

        anim = mutils.Animation.fromPath(self.path())

        startFrame = anim.startFrame() or 0
        endFrame = anim.endFrame() or 0

        value = "{0} - {1}".format(startFrame, endFrame)
        schema.insert(3, {"name": "Range", "title": tr("animation.range", "Range"), "value": value})

        schema.extend([
            {
                "name": "optionsGroup",
                "title": tr("field.options", "Options"),
                "type": "group",
                "order": 2,
            },
            {
                "name": "connect",
                "title": tr("animation.connect", "Connect"),
                "type": "bool",
                "inline": True,
                "default": False,
                "persistent": True,
                "label": {"name": ""}
            },
            {
                "name": "currentTime",
                "title": tr("animation.currentTime", "Current Time"),
                "type": "bool",
                "inline": True,
                "default": True,
                "persistent": True,
                "label": {"name": ""}
            },
            {
                "name": "sourceTime",
                "title": tr("animation.source", "source"),
                "type": "range",
                "default": [startFrame, endFrame],
            },
            {
                "name": "option",
                "title": tr("animation.loadMode", "Option"),
                "type": "enum",
                "itemLabels": {
                    "replace": tr("animation.replace", "replace"),
                    "replace all": tr("animation.replaceAll", "replace all"),
                    "insert": tr("animation.insert", "insert"),
                    "merge": tr("animation.merge", "merge"),
                },
                "default": "replace all",
                "items": ["replace", "replace all", "insert", "merge"],
                "persistent": True,
            },
        ])

        return schema

    def load(self, **kwargs):
        """
        Load the animation for the given objects and options.

        :type kwargs: dict
        """
        anim = mutils.Animation.fromPath(self.path())
        anim.load(
            objects=kwargs.get("objects"),
            namespaces=kwargs.get("namespaces"),
            attrs=kwargs.get("attrs"),
            startFrame=kwargs.get("startFrame"),
            sourceTime=kwargs.get("sourceTime"),
            option=kwargs.get("option"),
            connect=kwargs.get("connect"),
            mirrorTable=kwargs.get("mirrorTable"),
            currentTime=kwargs.get("currentTime")
        )

    def saveSchema(self):
        """
        Get the schema for saving an animation item.

        :rtype: list[dict]
        """
        start, end = (1, 100)

        try:
            start, end = mutils.currentFrameRange()
        except NameError as error:
            logger.exception(error)

        return [
            {
                "name": "folder",
                "title": tr("item.folder", "Folder"),
                "type": "path",
                "layout": "vertical",
                "visible": False,
            },
            {
                "name": "name",
                "title": tr("field.name", "Name"),
                "type": "string",
                "layout": "vertical"
            },
            {
                "name": "fileType",
                "title": tr("animation.fileType", "File Type"),
                "type": "enum",
                "itemLabels": {
                    "mayaAscii": tr("animation.ascii", "mayaAscii"),
                    "mayaBinary": tr("animation.binary", "mayaBinary"),
                },
                "layout": "vertical",
                "default": "mayaAscii",
                "items": ["mayaAscii", "mayaBinary"],
                "persistent": True
            },
            {
                "name": "frameRange",
                "title": tr("animation.frameRange", "Frame Range"),
                "type": "range",
                "layout": "vertical",
                "default": [start, end],
                "actions": [
                    {
                        "name": tr("range.timeline", "From Timeline"),
                        "callback": mutils.playbackFrameRange
                    },
                    {
                        "name": tr("range.selectedTimeline", "From Selected Timeline"),
                        "callback": mutils.selectedFrameRange
                    },
                    {
                        "name": tr("range.selectedObjects", "From Selected Objects"),
                        "callback": mutils.selectedObjectsFrameRange
                    },
                ]
            },
            {
                "name": "byFrame",
                "title": tr("animation.byFrame", "By Frame"),
                "type": "int",
                "default": 1,
                "layout": "vertical",
                "persistent": True
            },
            {
                "name": "comment",
                "title": tr("field.comment", "Comment"),
                "type": "text",
                "layout": "vertical"
            },
            {
                "name": "bakeConnected",
                "title": tr("animation.bakeConnected", "Bake Connected"),
                "type": "bool",
                "default": False,
                "persistent": True,
                "inline": True,
                "label": {"visible": False}
            },
            {
                "name": "objects",
                "title": tr("field.objects", "Objects"),
                "type": "objects",
                "label": {
                    "visible": False
                }
            },
        ]

    def saveValidator(self, **kwargs):
        """
        The save validator is called when an input field has changed.

        :type kwargs: dict
        :rtype: list[dict]
        """
        fields = super(AnimItem, self).saveValidator(**kwargs)

        # Validate the by frame field
        if kwargs.get("byFrame") == '' or kwargs.get("byFrame", 1) < 1:
            fields.extend([
                {
                    "name": "byFrame",
                    "error": tr("validation.step", "The by frame value cannot be less than 1!")
                }
            ])

        # Validate the frame range field
        start, end = kwargs.get("frameRange", (0, 1))
        if start >= end:
            fields.extend([
                {
                    "name": "frameRange",
                    "error": tr(
                        "validation.range",
                        "The start frame cannot be greater than or equal to the end frame!",
                    )
                }
            ])

        # Validate the current selection field
        objects = kwargs.get("objects")
        if objects and mutils.getDurationFromNodes(objects, time=[start, end]) <= 0:
            fields.extend([
                {
                    "name": "objects",
                    "error": tr(
                        "animation.noAnimation",
                        "No animation was found on the selected objects. Please create a pose instead.",
                    ),
                }
            ])

        return fields

    def save(self, objects, sequencePath="", **kwargs):
        """
        Save the animation from the given objects to the item path.
        
        :type objects: list[str]
        :type sequencePath: str
        :type kwargs: dict
        """
        super(AnimItem, self).save(**kwargs)

        # Save the animation to the given path location on disc
        mutils.saveAnim(
            objects,
            self.path(),
            time=kwargs.get("frameRange"),
            fileType=kwargs.get("fileType"),
            iconPath=kwargs.get("thumbnail"),
            metadata={"description": kwargs.get("comment", "")},
            sequencePath=sequencePath,
            bakeConnected=kwargs.get("bakeConnected")
        )
