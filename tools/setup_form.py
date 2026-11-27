# setup_form.py
# Sets up the QField-friendly form for the "places" layer in weibdeh.gpkg.
# Run it in QGIS: Plugins > Python Console > Show Editor > open this file > Run.
# The layer must be loaded in the project and named "places".

from qgis.core import (
    Qgis,
    QgsProject,
    QgsEditorWidgetSetup,
    QgsDefaultValue,
    QgsEditFormConfig,
    QgsAttributeEditorContainer,
    QgsAttributeEditorField,
)

layer = QgsProject.instance().mapLayersByName("places")[0]
fields = layer.fields()
missing = []  # field names we couldn't find, reported at the end


def idx(name):
    """Return the field's position, or -1 (and note it as missing) if it doesn't exist."""
    i = fields.indexFromName(name)
    if i == -1:
        missing.append(name)
    return i


def widget(name, wtype, config=None):
    """Set the form widget (dropdown, checkbox, ...) for one field."""
    i = idx(name)
    if i != -1:
        layer.setEditorWidgetSetup(i, QgsEditorWidgetSetup(wtype, config or {}))


def value_map(name, pairs):
    """Make the field a dropdown. pairs: list of (stored value, label shown in the form)."""
    widget(name, "ValueMap", {"map": [{label: value} for value, label in pairs]})


def default(name, expression):
    """Fill the field with this QGIS expression when a new place is added."""
    i = idx(name)
    if i != -1:
        layer.setDefaultValueDefinition(i, QgsDefaultValue(expression, False))


def alias(name, text):
    """Show a friendlier name for the field in the form."""
    i = idx(name)
    if i != -1:
        layer.setFieldAlias(i, text)


# ---------- Dropdowns (value, label). Edit the labels if you like. ----------
value_map("category", [
    ("cafe", "Cafe"), ("restaurant", "Restaurant"), ("bakery", "Bakery"),
    ("bar", "Bar"), ("gallery", "Gallery"), ("landmark", "Landmark"),
    ("mural", "Mural"), ("stairway", "Stairway"), ("viewpoint", "Viewpoint"),
    ("shop", "Shop"), ("stay", "Stay"),
])
value_map("status", [("open", "Open"), ("closed", "Closed"), ("check", "Check")])
value_map("price", [("free", "Free"), ("$", "$"), ("$$", "$$"), ("$$$", "$$$")])
value_map("step_free", [("yes", "Yes"), ("partly", "Partly"), ("no", "No")])
value_map("ok_to_list", [("yes", "Yes"), ("no", "No"), ("public", "Public")])
value_map("hidden_level", [("1", "1"), ("2", "2"), ("3", "3")])
value_map("visit_minutes", [("10", "10 min"), ("20", "20 min"), ("30", "30 min"), ("60", "60 min")])

default("status", "'check'")

# ---------- 1/0 checkboxes ----------
checkboxes = {
    "int_history": "History", "int_food": "Food", "int_views": "Views",
    "int_art": "Art", "int_quiet": "Quiet", "int_shopping": "Shopping",
    "int_nightlife": "Nightlife",
    "time_morning": "Morning", "time_afternoon": "Afternoon",
    "time_sunset": "Sunset", "time_evening": "Evening",
}
for name, label in checkboxes.items():
    widget(name, "CheckBox", {"CheckedState": "1", "UncheckedState": "0"})
    default(name, "0")  # unticked by default, never empty
    alias(name, label)

# ---------- Longer text boxes ----------
for name in ["opening_hours", "what_it_is", "why_nice", "tip", "local_story", "notes"]:
    widget(name, "TextEdit", {"IsMultiline": True, "UseHtml": False})

# ---------- Photos (camera button in QField, path saved relative to project) ----------
for name in ["photo_1", "photo_2", "photo_3"]:
    widget(name, "ExternalResource", {
        "DocumentViewer": 1,       # show the image
        "RelativeStorage": 1,      # relative to the project folder
        "StorageMode": 0,          # files
        "FileWidget": True,
        "FileWidgetButton": True,
        "UseLink": False,
        "FullUrl": False,
        "DocumentViewerHeight": 0,
        "DocumentViewerWidth": 0,
    })

# ---------- Collected at: filled in automatically ----------
default("collected_at", "format_date(now(), 'yyyy-MM-dd HH:mm')")

# ---------- Tabs, so the form fits a phone screen ----------
tabs = {
    "Basics": ["name", "category", "status", "price", "opening_hours", "step_free", "ok_to_list"],
    "Interests": ["int_history", "int_food", "int_views", "int_art", "int_quiet",
                  "int_shopping", "int_nightlife", "hidden_level"],
    "Timing": ["visit_minutes", "time_morning", "time_afternoon", "time_sunset", "time_evening"],
    "Story": ["what_it_is", "why_nice", "tip", "local_story"],
    "Photos": ["photo_1", "photo_2", "photo_3"],
    "Admin": ["notes", "collected_at"],
}

cfg = layer.editFormConfig()
try:
    cfg.setLayout(Qgis.AttributeFormLayout.DragAndDrop)
except AttributeError:
    cfg.setLayout(QgsEditFormConfig.TabLayout)  # older QGIS

root = cfg.invisibleRootContainer()
root.clear()
for tab_name, names in tabs.items():
    tab = QgsAttributeEditorContainer(tab_name, root)
    for name in names:
        i = idx(name)
        if i != -1:
            tab.addChildElement(QgsAttributeEditorField(name, i, tab))
    cfg.addTab(tab)
layer.setEditFormConfig(cfg)

# ---------- Report ----------
missing = sorted(set(missing))
if missing:
    print("Fields not found (check spelling in the gpkg):", ", ".join(missing))
else:
    print("Done. All 29 fields set. Now save the project (Ctrl+S).")
