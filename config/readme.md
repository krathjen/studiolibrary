
## Config

There are two ways to create a custom config.

1. You can create a config.json file in this directory.
The config.json file will override any keys in the [default.json](../src/studiolibrary/config/default.json) file
and will be ignored by git.

2. The other way is to create an environment variable with the name
STUDIO_LIBRARY_CONFIG_PATH. The value of this variable should be the
full path to your config.json file.

The config uses the json file type with basic support for comments using "//".

##### Example:

```javascript
// config.json
{
  // The maximum walking depth from the root directory
  "recursiveSearchDepth": 4
}
```

### Interface language

Open **Settings → Language** in Studio Library. Select **English**,
**简体中文** or **Automatic (system)** and save. The new language takes effect
when Studio Library is reloaded or Maya restarts. Existing windows keep their
current language so editing is not interrupted.

The choice is saved in the local widget preferences and applies to all
Studio Library windows for that user. It overrides the studio default. Before
a user makes a choice, the default is English. To change the studio default,
add the following to the custom `config.json` described above.

```json
{
  "language": "zh_CN"
}
```

Supported settings are `en`, `zh_CN` and `auto`. Automatic mode uses the system
locale, including Simplified Chinese for China and Singapore. Unsupported
languages and missing translations use the English source.

### Contributing translations

The translator only affects Studio Library. Keep the English text next to
its stable message ID. Use named fields for user data and complete sentences
for counts. English requires no catalog. The [Simplified Chinese catalog](../src/studiolibrary/locales/zh_CN.json)
is a UTF-8 JSON dictionary.

```python
from studiolibrary.i18n import tr, trn

title = tr("settings.title", "Settings")
label = tr("libraries.default", "{name} (default)", name=libraryName)
countText = trn("info.objects", count, "{count} Object", "{count} Objects")
```

* Give different meanings distinct IDs. Use a `# Translators:` comment above
  a declaration to include extra context in the extracted inventory.
* Keep filenames, comments, namespaces and internal values unchanged. Set
  schema `title` for the visible label. For predefined choices, map the
  unchanged `items` values to translated captions with `itemLabels`.
* For a new menu command use `LibraryMenu.addCommand(id, english)`.
  Extensions can look it up by ID or the original English caption.
* For persistent dialogs pass the existing preference key as `settingsKey`.
* The current Simplified Chinese catalog uses the `.other` form for all
  counts. Adding a language also requires registering its locale aliases,
  selection label and plural rules in the runtime and checker.

From the repository root, use Python 3.8 or newer for the catalog tools.

```sh
python tools/i18n.py extract --output inventory.json
python tools/i18n.py check
python tools/i18n.py coverage
python -m unittest discover -s tests -p test_catalog.py
```

Keep the generated inventory outside version control. To review English
copy changes use `check --previous PATH` with an older inventory. The checker
reports missing or obsolete entries, conflicting defaults, duplicate keys,
format mismatches, direct UI literals and unclassified Designer strings.
It cannot infer all dynamically constructed text. Inspect the actual UI too.

Run the Qt tests with `src` on `PYTHONPATH` from a separate Maya Python process
using `mayapy -m unittest discover -s tests`. Do not run them inside a working
Maya scene.
