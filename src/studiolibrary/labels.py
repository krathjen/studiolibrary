"""Display labels for built-in fields and item types. Leave extension data alone."""
from studiolibrary.i18n import tr


def columnTitle(name, title=False):
    if name == "Custom Order":
        return tr("column.customOrder", "Custom Order")
    if title:
        labels = {
            "icon": tr("column.iconTitle", "Icon"),
            "name": tr("field.name", "Name"),
            "path": tr("field.path", "Path"),
            "type": tr("column.type", "Type"),
            "folder": tr("item.folder", "Folder"),
            "category": tr("column.category", "Category"),
            "modified": tr("field.modified", "Modified"),
        }
        return labels.get(name, name.title())
    labels = {
        "icon": tr("column.icon", "icon"),
        "name": tr("column.name", "name"),
        "path": tr("column.path", "path"),
        "type": tr("column.typeHeader", "type"),
        "folder": tr("column.folder", "folder"),
        "category": tr("column.categoryHeader", "category"),
        "modified": tr("column.modified", "modified"),
    }
    return labels.get(name, name)


def typeTitle(name):
    labels = {
        ".anim": tr("filter.animation", "Anim"),
        ".pose": tr("item.pose", "Pose"),
        ".set": tr("filter.selectionSet", "Set"),
        ".mirror": tr("filter.mirror", "Mirror"),
        ".mayafile": tr("filter.mayaFile", "Mayafile"),
        "Maya File": tr("item.mayaFile", "Maya File"),
        "Folder": tr("item.folder", "Folder"),
    }
    return labels.get(name, name.replace(".", "").title())
